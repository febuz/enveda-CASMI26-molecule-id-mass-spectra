"""U-head training (Claude 06-12; experiments/ultrams_v39z_20261206/PREREGISTRATION.md). Frozen UltraMS-Unsupervised embeddings
(row-aligned table from ums_embed_all.py) + CAS9 META -> own spectrum head; CAS9 molecule tower (random init); symmetric InfoNCE
over unique in-batch identities + 0.3 x FP-r2 BCE; timsTOF rows weight 3; half of each batch from same-formula train groups
(hard isomers, as CAS9). Data/split/mol features: the CAS9 prefix itself (exec, as cas9_pool_test.py). Every epoch is kept.
Usage: CUDA_VISIBLE_DEVICES=g python ums_head_train.py OUTDIR"""
import json, math, os, sys, time
from pathlib import Path
SRC = '/mnt/pmem1/casmi26/src'
_s = Path(SRC, 'cas9_pilot.py').read_text(); _cut = _s.rfind('\n# ====', 0, _s.index('# TRAIN 1: Pad 7a'))
exec(compile(_s[:_cut], 'cas9_prefix', 'exec'))
torch.backends.cuda.matmul.allow_tf32 = True
OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
EMB = Path('/media/knight2/claude-data/knight1/casmi26_ultrams/emb'); SEED = 20261206; EPOCHS = 12; BS = 4096; W_FPU = 0.3; TIMS_WU = 3.0
torch.manual_seed(SEED); rng = np.random.default_rng(SEED)
Eall = np.concatenate([np.load(EMB / 'E_0_1480000.npy', mmap_mode='r'), np.load(EMB / 'E_1480000_2539608.npy', mmap_mode='r')])
SMOKE = int(os.environ.get('UMS_SMOKE', '0'))
if SMOKE:   # smoke test only: rows already embedded (non-zero) count as ok; 1 epoch, SMOKE steps
    OKall = np.abs(np.asarray(Eall[:, :16], np.float32)).sum(1) > 0; EPOCHS = 1
else:
    OKall = np.concatenate([np.load(EMB / 'OK_0_1480000.npy'), np.load(EMB / 'OK_1480000_2539608.npy')])
ER = torch.from_numpy(np.ascontiguousarray(Eall[rows])).to(DEV); okr = OKall[rows]; del Eall
MTG = torch.from_numpy(META).to(DEV); TG = torch.from_numpy(target).long().to(DEV); TW = torch.from_numpy(np.where(TIMS, TIMS_WU, 1.0).astype(np.float32)).to(DEV)
tr = tr_idx[okr[tr_idx]]; tr_set = set(tr.tolist())
hard = {f: [r for r in rs if r in tr_set] for f, rs in tr_by_formula.items()}; hard = {f: rs for f, rs in hard.items() if len(rs) >= 4}; hard_f = sorted(hard)
print(json.dumps({'stage': 'data', 'rows': int(len(rows)), 'ok_rows': int(okr.sum()), 'train': int(len(tr)), 'train_tims': int(TIMS[tr].sum()),
                  'dev_eids': len(dev_eids), 'hard_formulas': len(hard_f)}), flush=True)


sys.path.insert(0, str(Path(__file__).resolve().parent))
from ums_head_model import make_uhead


def batches():
    perm = rng.permutation(tr); half = BS // 2; nb = len(tr) // half
    for k in range(nb):
        fs = rng.choice(len(hard_f), half // 4, replace=False); hb = []
        for fi in fs:
            rs = hard[hard_f[fi]]; hb.extend(rng.choice(rs, 4, replace=False).tolist())
        yield np.concatenate([perm[k * half:(k + 1) * half], np.asarray(hb, np.int64)])


def loss_fn(model, b):
    bi = torch.from_numpy(b).to(DEV); z, fpl = model.encode_uspec(ER[bi], MTG[bi], with_fp=True)
    t = TG[bi]; uniq, inv = torch.unique(t, return_inverse=True); zm = model.encode_mol(mol_vec_gpu(uniq))
    lg = model.logit_scale.exp().clamp(max=100) * z @ zm.T; w = TW[bi]
    l_s2m = (F.cross_entropy(lg, inv, reduction='none') * w).sum() / w.sum()
    lsm = torch.log_softmax(lg.T, dim=1); pos = torch.zeros_like(lsm); pos[inv, torch.arange(len(b), device=DEV)] = w
    l_m2s = -((lsm * pos).sum(1) / pos.sum(1)).mean()
    fpt = unpack_gpu(FP_R2_G[t], NBITS_R2); l_fp = (F.binary_cross_entropy_with_logits(fpl.float(), fpt, reduction='none').mean(1) * w).sum() / w.sum()
    return 0.5 * (l_s2m + l_m2s) + W_FPU * l_fp, float(l_s2m)


@torch.no_grad()
def dev_mrr(model, eids, specs):
    model.eval(); allc = sorted({c for tid in eids for c in groups[formula[tid]]}); pos_ = {c: i for i, c in enumerate(allc)}
    ZM = torch.cat([model.encode_mol(mol_vec_gpu(torch.tensor(allc[i:i + 8192], device=DEV))) for i in range(0, len(allc), 8192)])
    rr = []
    for tid in eids:
        rs = [r for r in specs[tid] if okr[r]]
        if not rs:
            rr.append(0.); continue
        ri = torch.tensor(rs, device=DEV); zq = F.normalize(model.encode_uspec(ER[ri], MTG[ri]).mean(0, keepdim=True), dim=-1)
        cand = groups[formula[tid]]; s = (zq @ ZM[[pos_[c] for c in cand]].T)[0]
        rank = int((s > s[cand.index(tid)]).sum()) + 1; rr.append(1. / rank)
    model.train(); return float(np.mean(rr))


_trs = rng.choice(tr, min(60000, len(tr)), replace=False); _te, _ts = build_k3_eval(_trs, seed=20261206)
tr_eids = sorted(rng.choice(_te, min(len(dev_eids), len(_te)), replace=False).tolist()); tr_specs = {t: _ts[t] for t in tr_eids}


@torch.no_grad()
def eval_loss(model, idx, n=20000):
    model.eval(); idx = idx[okr[idx]]; sel = rng.choice(idx, min(n, len(idx)), replace=False); out = []
    for k in range(0, len(sel) - BS + 1, BS):
        out.append(loss_fn(model, sel[k:k + BS])[1])
    model.train(); return float(np.mean(out)) if out else float('nan')


model = make_uhead(META_DIM, MOL_DIM, NBITS_R2, ResBlock).to(DEV); opt = torch.optim.AdamW(model.parameters(), lr=1e-3, weight_decay=0.01)
steps_ep = len(tr) // (BS // 2); total = EPOCHS * steps_ep; warm = steps_ep
sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: (s + 1) / warm if s < warm else 0.5 * (1 + math.cos(math.pi * (s - warm) / max(1, total - warm))))
hist = []; t0 = time.time(); step = 0
for ep in range(1, EPOCHS + 1):
    model.train(); tl = []
    for kb, b in enumerate(batches()):
        if SMOKE and kb >= SMOKE:
            break
        loss, _ = loss_fn(model, b); opt.zero_grad(set_to_none=True); loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 2.0); opt.step(); sched.step(); step += 1; tl.append(float(loss))
    tr_l = eval_loss(model, tr); dv_l = eval_loss(model, dev_idx); d_mrr = dev_mrr(model, dev_eids, dev_specs); t_mrr = dev_mrr(model, tr_eids, tr_specs)
    rec = {'epoch': ep, 'train_loss': float(np.mean(tl)), 'train_s2m_eval': tr_l, 'dev_s2m_eval': dv_l,
           'train_formula_mrr': t_mrr, 'dev_sel_formula_mrr': d_mrr, 'gap_pct_mrr': round(100 * (t_mrr - d_mrr) / max(t_mrr, 1e-9), 2),
           'loss_gap_note': 's2m eval losses differ in batch identity mix (dev has ~10 spectra per identity); use gap_pct_mrr', 'scale': float(model.logit_scale.exp()), 's': round(time.time() - t0)}
    hist.append(rec); print(json.dumps(rec), flush=True)
    torch.save({k: v.detach().cpu() for k, v in model.state_dict().items()}, OUT / f'uhead_ep{ep:02d}.pt')
    json.dump({'history': hist, 'config': {'epochs': EPOCHS, 'bs': BS, 'lr': 1e-3, 'wd': 0.01, 'w_fp': W_FPU, 'tims_w': TIMS_WU, 'seed': SEED,
               'meta_dim': int(META_DIM), 'mol_dim': int(MOL_DIM), 'train_sha256_prefix': '9423f90e', 'exclusions_sha256_prefix': '0c1b5b28',
               'ultrams_sha256': '33fee6cde5e9847b011cb0ff1ca7c3c621db95990c0b2730597f6f434e795d36'}}, open(OUT / 'epochs.json', 'w'), indent=1)
best = max(hist, key=lambda r: (r['dev_sel_formula_mrr'], -r['epoch'])); json.dump(best, open(OUT / 'selected.json', 'w'))
print(json.dumps({'stage': 'selected', **best}), flush=True)
