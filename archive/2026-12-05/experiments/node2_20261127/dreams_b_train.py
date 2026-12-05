"""DreaMS-B training: DDP over the A6000 + A5000 with uneven per-GPU batches, plus the pre-registered blind gate against
FPNet-v7 (Claude, 28-11). No pandas.
Run: torchrun --nproc_per_node=2 dreams_b_train.py --bs 544,480 --epochs 12 --max-minutes 150 --tag b1
Model:
  - DreaMS backbone (dreams_b_core, pretrained ssl_model.ckpt): Fourier/ff layers + transformer layers 0..n_frozen-1
    frozen, top layers trainable with layer-wise LR decay;
  - FiLM conditioning of the precursor embedding on instrument family, polarity, adduct and CE bin
    (at the gate the true family is used, and a forced-timsTOF arm as well);
  - head LayerNorm -> 2048 -> GELU -> 4096 (Morgan r2, BCE); timsTOF spectra weight 2.
Batching:
  - length buckets (17/33/61 tokens) per rank, the same number of steps per rank;
  - loss scaled to sum/global batch, so the DDP average is exact with uneven batches;
  - GPU-side timsTOF noise augmentation for non-timsTOF spectra (p=0.5): weak peaks in free slots and a ppm shift;
  - an intensity floor at train and eval time (--floor, default 0.001 = 0.1%).
Selection: dev_sel isomer MRR@25 (K<=3) after every epoch, best epoch kept. Gate: blind identities, paired against v7
(TF+MLP ensemble, its own 64-peak input), 2000 bootstrap, all and timsTOF strata. Writes runs/dreams_b/<tag>/."""
from __future__ import annotations
import argparse, json, math, os, sys, time
from pathlib import Path
import numpy as np
import polars as pl
import torch
import torch.distributed as dist
import torch.nn as nn
import torch.nn.functional as F
sys.path.insert(0, str(Path(__file__).resolve().parent))
import dreams_b_core as C
assert 'pandas' not in sys.modules
D = Path(os.environ.get('DREAMS_B_DATA', '/mnt/pmem0/casmi26/runs/dreams_b/data'));   # b1x research: DREAMS_B_DATA=/mnt/pmem0/casmi26/research_ext/dreams_b_data_x
STATE = Path('/mnt/pmem0/casmi26/data/dreams/dreams_backbone_state.pt'); V7 = Path('/home/knight2/casmi26/runs/fpnet_v7/out')
BUCKETS = (17, 33, 61)


class DreaMSB(nn.Module):
    def __init__(self, n_frozen=4, n_ad=9):
        super().__init__(); self.backbone = C.DreaMSBackbone(n_frozen=n_frozen)
        self.e_fam = nn.Embedding(4, 64); self.e_pol = nn.Embedding(2, 64); self.e_ad = nn.Embedding(n_ad, 64); self.e_ce = nn.Embedding(4, 64)
        self.film = nn.Linear(64, 2048); nn.init.zeros_(self.film.weight); nn.init.zeros_(self.film.bias)
        self.head = nn.Sequential(nn.LayerNorm(1024), nn.Linear(1024, 2048), nn.GELU(), nn.Dropout(.1), nn.Linear(2048, 4096))

    def forward(self, spec, fam, pol, ad, ce):
        h = self.backbone(spec); c = self.e_fam(fam)+self.e_pol(pol)+self.e_ad(ad)+self.e_ce(ce)
        g, b = self.film(c).chunk(2, -1); return self.head(h*(1+g)+b)


def floor_(x, floor):
    if floor > 0:
        low = (x[..., 1] < floor); low[:, 0] = False; x = x.masked_fill(low.unsqueeze(-1), 0.)
    return x


def augment(x, fam, prec):   # non-timsTOF -> timsTOF-like: weak peaks in free slots and a ppm shift (p=0.5 each)
    B, N, _ = x.shape; dev = x.device; non = (fam != 0)
    sel = non & (torch.rand(B, device=dev) < .5); free = (x[..., 0] == 0); free[:, 0] = False
    fill = free & sel[:, None] & (torch.rand(B, N, device=dev) < .5)
    mz = 50.+torch.rand(B, N, device=dev)*(prec[:, None]-51.).clamp(min=1.); it = 10**(-3.0+1.3*torch.rand(B, N, device=dev))   # 0.1%-2% of the base peak
    x = x.clone(); x[..., 0] = torch.where(fill, mz, x[..., 0]); x[..., 1] = torch.where(fill, it, x[..., 1])
    shift = (non & (torch.rand(B, device=dev) < .5)).float()[:, None]*(1.5e-6+1e-6*torch.randn(B, 1, device=dev))
    real = (x[..., 0] > 0); real[:, 0] = False; x[..., 0] = torch.where(real & ~fill, x[..., 0]*(1+shift), x[..., 0]); return x


def ptan(P, C_):   # P (B,4096) probs, C_ (M,4096) bits -> (B,M)
    inter = P @ C_.T; return inter/(P.sum(1, keepdim=True)+C_.sum(1)[None, :]-inter+1e-6)


def isomer_eval(prob_by_id, eval_ids, groups, formula, FPg):
    rr = []
    for tid in eval_ids:
        g = groups[formula[tid]]; Cm = FPg[g]; s = ptan(prob_by_id[tid][None, :], Cm)[0]; pos = g.index(tid)
        rk = int((s > s[pos]).sum())+1; rr.append(1./rk if rk <= 25 else 0.)
    return np.array(rr)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--bs', default='544,480'); ap.add_argument('--epochs', type=int, default=12)
    ap.add_argument('--max-minutes', type=float, default=150); ap.add_argument('--n-frozen', type=int, default=4); ap.add_argument('--floor', type=float, default=1e-3)
    ap.add_argument('--lr-top', type=float, default=3e-5); ap.add_argument('--lr-head', type=float, default=1e-3); ap.add_argument('--tag', default='b1')
    ap.add_argument('--dev-ids', type=int, default=2500); a = ap.parse_args()
    import datetime; dist.init_process_group('nccl', timeout=datetime.timedelta(minutes=90)); r = dist.get_rank(); W = dist.get_world_size(); dev = torch.device(f'cuda:{r}'); torch.cuda.set_device(dev)
    OUT = Path(os.environ.get('DREAMS_B_OUT', '/mnt/pmem0/casmi26/runs/dreams_b'))/a.tag; OUT.mkdir(parents=True, exist_ok=True); T0 = time.monotonic()
    def log(**k):
        if r == 0:
            line = json.dumps({'t': round(time.monotonic()-T0), **k}, default=float); print(line, flush=True); open(OUT/'train.log', 'a').write(line+'\n')
    bss = [int(x) for x in a.bs.split(',')]; assert len(bss) == W; B_glob = sum(bss); bs = bss[r]
    S = np.load(D/'spec.npy', mmap_mode='r'); MT = np.load(D/'meta.npy'); FP = np.load(D/'fp_packed.npy'); ids = pl.read_parquet(D/'ids.parquet')
    FPt = torch.from_numpy(np.unpackbits(FP, axis=1)).to(dev, torch.float32) if r == 0 else None
    tr = np.flatnonzero(MT[:, 1] == 2); rng = np.random.default_rng(20261128)
    model = DreaMSB(n_frozen=a.n_frozen); model.backbone.load_backbone(torch.load(STATE, map_location='cpu', weights_only=True)); model.to(dev)
    enc = model.backbone.transformer_encoder; groups_p = []
    for i in range(enc.n-1, a.n_frozen-1, -1):   # layer-wise decay from the top layer down
        ps = list(enc.atts[i].parameters())+list(enc.ffs[i].parameters())+list(enc.scales[2*i].parameters())+list(enc.scales[2*i+1].parameters())
        if i == enc.n-1:
            ps += list(enc.scales[-1].parameters())
        groups_p.append({'params': ps, 'lr': a.lr_top*(0.75**(enc.n-1-i))})
    head_ps = [p for n_, p in model.named_parameters() if not n_.startswith('backbone.')]; groups_p.append({'params': head_ps, 'lr': a.lr_head})
    for g in groups_p:
        g['base_lr'] = g['lr']
    opt = torch.optim.AdamW(groups_p, weight_decay=.01)
    ddp = torch.nn.parallel.DistributedDataParallel(model, device_ids=[r])
    # per-rank share of the train indices (proportional to bs), length-bucketed batches, the same number of steps on all ranks
    def epoch_batches(ep):
        perm = np.random.default_rng(1000+ep).permutation(tr); cut = int(len(perm)*bss[0]/B_glob); mine = perm[:cut] if r == 0 else perm[cut:]
        nt = MT[mine, 6]; out = []
        for lo, hi in zip((0,)+BUCKETS[:-1], BUCKETS):
            sel = mine[(nt > lo) & (nt <= hi)]
            out += [(sel[i:i+bs], hi) for i in range(0, len(sel)-bs+1, bs)]
        np.random.default_rng(2000+ep+r).shuffle(out); n_steps = torch.tensor(len(out), device=dev); dist.all_reduce(n_steps, op=dist.ReduceOp.MIN)
        return out[:int(n_steps)]
    steps_per_ep = len(epoch_batches(0)); total = steps_per_ep*a.epochs; warm = min(1000, total//20); step = 0
    log(stage='start', world=W, bs=bss, train_spectra=len(tr), steps_per_epoch=steps_per_ep, trainable=sum(p.numel() for p in model.parameters() if p.requires_grad))
    # dev_sel identities (K<=3 spectra, peak-weighted aggregation) on rank 0
    ids_f = ids['formula'].to_list(); okv = ids['ok'].to_numpy(); groups = {}
    for i, f in enumerate(ids_f):
        if okv[i]:
            groups.setdefault(f, []).append(i)
    def eval_set(split_id, n_max, seed, tims_only=False):
        rows = np.flatnonzero((MT[:, 1] == split_id) & ((MT[:, 2] == 0) if tims_only else True)); by = {}
        for rw in rows:
            by.setdefault(int(MT[rw, 0]), []).append(int(rw))
        eid = sorted(t for t in by if len(groups.get(ids_f[t], [])) >= 2); rr = np.random.default_rng(seed)
        if n_max and len(eid) > n_max:
            eid = sorted(rr.choice(eid, n_max, replace=False).tolist())
        spec = {t: (rr.choice(by[t], 3, replace=False).tolist() if len(by[t]) > 3 else by[t]) for t in eid}; return eid, spec
    @torch.no_grad()
    def predict_db(rows, force_tims=False):
        model.eval(); out = []
        for i in range(0, len(rows), 1024):
            ix = np.asarray(rows[i:i+1024]); x = floor_(torch.from_numpy(np.ascontiguousarray(S[ix])).to(dev), a.floor); m = torch.from_numpy(MT[ix].astype(np.int64)).to(dev)
            fam = torch.zeros_like(m[:, 2]) if force_tims else m[:, 2]
            with torch.autocast('cuda', dtype=torch.bfloat16):
                out.append(torch.sigmoid(model(x, fam, m[:, 3], m[:, 4], m[:, 5]).float()))
        model.train(); return torch.cat(out)
    def agg(P, rows_by_id, eid):
        res = {}; pos = {rw: k for k, rw in enumerate(sorted({rw for t in eid for rw in rows_by_id[t]}))}
        for t in eid:
            rs = rows_by_id[t]; w = torch.tensor(np.log1p(np.maximum(MT[rs, 6]-1, 1)), device=dev, dtype=torch.float32); w = w/w.sum()
            res[t] = (P[[pos[x] for x in rs]]*w[:, None]).sum(0)
        return res
    if r == 0:
        dev_ids, dev_spec = eval_set(0, a.dev_ids, 7)
    best = -1.; hist = []
    for ep in range(1, a.epochs+1):
        t_ep = time.monotonic(); seen = 0; lsum = 0.
        for ix, ntok in epoch_batches(ep):
            ix = np.sort(ix); x = torch.from_numpy(np.ascontiguousarray(S[ix, :ntok])).to(dev, non_blocking=True); m = torch.from_numpy(MT[ix].astype(np.int64)).to(dev)
            y = torch.from_numpy(np.unpackbits(FP[MT[ix, 0]], axis=1)).to(dev, torch.float32)
            x = floor_(augment(x, m[:, 2], x[:, 0, 0]), a.floor)   # augment, then the same floor as at eval time
            lr_f = (step+1)/warm if step < warm else 0.05+0.95*0.5*(1+math.cos(math.pi*(step-warm)/max(1, total-warm)))
            for g in opt.param_groups:
                g['lr'] = g['base_lr']*lr_f
            with torch.autocast('cuda', dtype=torch.bfloat16):
                logit = ddp(x, m[:, 2], m[:, 3], m[:, 4], m[:, 5])
            wgt = torch.where(m[:, 7] == 1, 2., 1.); loss = (F.binary_cross_entropy_with_logits(logit.float(), y, reduction='none').mean(1)*wgt).sum()/B_glob*W
            opt.zero_grad(set_to_none=True); loss.backward(); opt.step(); step += 1; seen += len(ix); lsum += float(loss)
            if r == 0 and step % 500 == 0:
                log(stage='step', ep=ep, step=step, of=total, loss=round(lsum/max(1, seen/bs), 5), sps_rank0=round(seen/(time.monotonic()-t_ep), 1))
            if (time.monotonic()-T0)/60 > a.max_minutes:
                break
        if r == 0:
            rows = sorted({rw for t in dev_ids for rw in dev_spec[t]}); P = predict_db(rows); pb = agg(P, dev_spec, dev_ids)
            mrr = float(isomer_eval(pb, dev_ids, groups, ids_f, FPt).mean()); rec = {'ep': ep, 'dev_mrr25': round(mrr, 5), 'epoch_min': round((time.monotonic()-t_ep)/60, 2), 'loss': round(lsum/max(1, seen/bs), 5)}
            hist.append(rec); log(stage='epoch', **rec)
            if mrr > best:
                best = mrr; torch.save({k: v.detach().cpu() for k, v in model.state_dict().items() if not k.startswith('backbone.') or 'transformer_encoder' in k}, OUT/'dreams_b_trainable.pt')
        stop = torch.tensor(int((time.monotonic()-T0)/60 > a.max_minutes), device=dev); dist.broadcast(stop, 0)
        if int(stop):
            break
    dist.barrier()
    if r == 0:   # blind gate against v7
        sd = torch.load(OUT/'dreams_b_trainable.pt', map_location='cpu'); model.load_state_dict({**model.state_dict(), **{k: v for k, v in sd.items()}})
        import fpnet_train as FT
        cfg7 = json.loads((V7/'fpnet_config.json').read_text()); v7m = {}
        for fam_, cls in (('mlp', FT.MLP), ('tf', FT.PeakTransformer)):
            mm = cls(cfg7['meta_dim'], **cfg7['arch'][fam_]); mm.load_state_dict(torch.load(V7/f'fpnet_{fam_}.pt', map_location='cpu', weights_only=True)); v7m[fam_] = mm.to(dev).eval()
        M7 = np.load(D/'v7_M.npy', mmap_mode='r'); V7a = np.load(D/'v7_V.npy', mmap_mode='r'); P7 = np.load(D/'v7_P.npy'); X7 = np.load(D/'v7_X.npy', mmap_mode='r')
        @torch.no_grad()
        def predict_v7(rows):
            outs = []
            for i in range(0, len(rows), 1024):
                ix = np.asarray(rows[i:i+1024]); t = [torch.from_numpy(np.ascontiguousarray(z[ix])).to(dev) for z in (M7, V7a, X7)]+[torch.from_numpy(P7[ix]).to(dev)]
                outs.append(0.5*(torch.sigmoid(v7m['tf'](t[0], t[1], t[2], t[3]).float())+torch.sigmoid(v7m['mlp'](t[0], t[1], t[2], t[3]).float())))
            return torch.cat(outs)
        gate = {}
        for stratum, tims in (('all', False), ('timsTOF', True)):
            eid, spec = eval_set(1, 0, 20261126, tims_only=tims); rows = sorted({rw for t in eid for rw in spec[t]})
            pdb = agg(predict_db(rows), spec, eid); pdbt = agg(predict_db(rows, force_tims=True), spec, eid); p7 = agg(predict_v7(rows), spec, eid)
            pens = {t: 0.5*(pdb[t]+p7[t]) for t in eid}
            rr = {k: isomer_eval(v, eid, groups, ids_f, FPt) for k, v in (('V7', p7), ('DB', pdb), ('DB_forced_timsTOF', pdbt), ('DB_V7_ens', pens))}
            def boot(d):
                b = d[np.random.default_rng(20261126).integers(0, len(d), (2000, len(d)))].mean(1); return {'delta': round(float(d.mean()), 5), 'lo90': round(float(np.quantile(b, .05)), 5), 'hi90': round(float(np.quantile(b, .95)), 5), 'wins': int((d > 0).sum()), 'losses': int((d < 0).sum())}
            gate[stratum] = {'n': len(eid), 'mrr25': {k: round(float(v.mean()), 5) for k, v in rr.items()},
                             'DB_minus_V7': boot(rr['DB']-rr['V7']), 'DBforced_minus_V7': boot(rr['DB_forced_timsTOF']-rr['V7']), 'ENS_minus_V7': boot(rr['DB_V7_ens']-rr['V7'])}
        g1 = gate['all']['DB_minus_V7']; verdict = {'tag': a.tag, 'args': vars(a), 'history': hist, 'best_dev_mrr25': best, 'gate': gate,
                   'gate1_pass': bool(g1['delta'] >= 0.01 and g1['lo90'] > 0), 'ens_secondary_pass': bool(gate['all']['ENS_minus_V7']['lo90'] > 0),
                   'caveat': 'isomer ranking within train formula groups; blind identities unseen by both models; not a leaderboard estimate', 'seconds': round(time.monotonic()-T0)}
        (OUT/'verdict.json').write_text(json.dumps(verdict, indent=1)); log(stage='gate', **{k: verdict[k] for k in ('gate1_pass', 'ens_secondary_pass', 'best_dev_mrr25')}, gate=gate)
    dist.barrier(); dist.destroy_process_group()


if __name__ == '__main__':
    main()
