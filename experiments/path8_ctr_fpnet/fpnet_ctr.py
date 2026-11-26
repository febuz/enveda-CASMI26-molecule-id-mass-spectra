"""Path 8 trainer: spectrum -> fingerprint with BCE + hard-negative contrastive ranking loss (Claude, 26-11). RUN ON GPU (Colab/server).
Adapted from cubres/enveda-casmi-2026 legacy-v2 fpmodel.py + train_fp4.py (Apache-2.0, see NOTICE). Our changes: npz inputs from ctr_prep.py,
seed before model init, fixed seeded validation subset with fixed negatives (top-1 and MRR over K+1), bf16 autocast, resumable checkpoints.
Usage: python fpnet_ctr.py --data PREP_DIR --out ctr_m1.pt --merge_p 0.6 --steps 24000 --seed 404  (M1; S2: --merge_p 0 --steps 20000 --seed 202)"""
from __future__ import annotations
import argparse, json, math, os, time
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

MAX_PEAKS = 128; N_ADDUCT = 26; N_INSTR = 5


class SinEmb(nn.Module):
    def __init__(self, dim, lo=-2.0, hi=3.2):
        super().__init__(); n = dim // 2
        self.register_buffer('inv', (2 * math.pi) / torch.pow(10.0, (hi - lo) * torch.linspace(0, 1, n) + lo))

    def forward(self, x):
        a = x.unsqueeze(-1) * self.inv
        return torch.cat([torch.sin(a), torch.cos(a)], -1)


class Block(nn.Module):
    def __init__(self, d, h, drop):
        super().__init__(); self.h = h
        self.n1 = nn.LayerNorm(d); self.qkv = nn.Linear(d, 3 * d); self.o = nn.Linear(d, d); self.n2 = nn.LayerNorm(d)
        self.ff = nn.Sequential(nn.Linear(d, 4 * d), nn.GELU(), nn.Dropout(drop), nn.Linear(4 * d, d)); self.drop = nn.Dropout(drop)

    def forward(self, x, pad):
        B, N, D = x.shape; y = self.n1(x)
        q, k, v = self.qkv(y).view(B, N, 3, self.h, D // self.h).permute(2, 0, 3, 1, 4)
        a = F.scaled_dot_product_attention(q, k, v, attn_mask=(~pad)[:, None, None, :])
        x = x + self.drop(self.o(a.transpose(1, 2).reshape(B, N, D)))
        return x + self.drop(self.ff(self.n2(x)))


class FPNet(nn.Module):
    def __init__(self, nbits, d=512, layers=6, heads=8, drop=0.1):
        super().__init__()
        self.mz_emb = SinEmb(d); self.nl_emb = SinEmb(d); self.prec_emb = SinEmb(d); self.pk = nn.Linear(2 * d + 1, d)
        self.ad = nn.Embedding(N_ADDUCT, d); self.ins = nn.Embedding(N_INSTR, d); self.gl = nn.Linear(d + 3, d)
        self.blocks = nn.ModuleList([Block(d, heads, drop) for _ in range(layers)]); self.norm = nn.LayerNorm(d)
        self.head = nn.Sequential(nn.Linear(2 * d, 2048), nn.GELU(), nn.Dropout(drop), nn.Linear(2048, nbits))

    def forward(self, mz, it, pad, prec, ad, ins, ce, mode):
        B, N = mz.shape; nl = (prec[:, None] - mz).clamp(min=0)
        p = self.pk(torch.cat([self.mz_emb(mz), self.nl_emb(nl), it.unsqueeze(-1)], -1))
        g = self.gl(torch.cat([self.prec_emb(prec), (ce / 100.0).unsqueeze(-1), mode.unsqueeze(-1), torch.log1p(prec).unsqueeze(-1) / 10.0], -1)) + self.ad(ad) + self.ins(ins)
        x = torch.cat([g.unsqueeze(1), p], 1); pad = torch.cat([torch.zeros(B, 1, dtype=torch.bool, device=pad.device), pad], 1)
        for b in self.blocks:
            x = b(x, pad)
        x = self.norm(x); msk = (~pad[:, 1:]).float().unsqueeze(-1)
        return self.head(torch.cat([x[:, 0], (x[:, 1:] * msk).sum(1) / msk.sum(1).clamp(min=1)], -1))


class Data:
    def __init__(self, d, device):
        z = np.load(os.path.join(d, 'spec.npz')); s = np.load(os.path.join(d, 'structs.npz')); p = np.load(os.path.join(d, 'pool.npz'))
        self.off, self.mz, self.it, self.prec = z['off'], z['mz'], z['it'], z['prec']
        self.ad, self.ins = z['ad'].astype(np.int64), z['ins'].astype(np.int64); self.ce, self.mode, self.six, self.is_val = z['ce'], z['mode'], z['six'], z['is_val']
        self.nbits = int(s['nbits']); skeys = s['keys']; self.pmass = p['mass']; pkeys = p['keys']
        k2p = {k: i for i, k in enumerate(pkeys.tolist())}; self.s2p = np.asarray([k2p.get(k, -1) for k in skeys.tolist()], dtype=np.int64)
        self.PFP = torch.from_numpy(np.ascontiguousarray(np.unpackbits(p['fp'], axis=1)[:, :self.nbits])).to(device); self.device = device
        order = np.argsort(self.six, kind='mergesort'); self._go = order; self._gb = np.searchsorted(self.six[order], np.arange(self.six.max() + 2))
        has = self.s2p[self.six] >= 0
        self.tr = np.where(~self.is_val & has)[0]; self.va = np.where(self.is_val & has)[0]
        print(json.dumps({'nbits': self.nbits, 'pool': len(self.pmass), 'train': len(self.tr), 'val': len(self.va)}), flush=True)

    def sample_negs(self, pos, K, rng, ppm=10.0):
        m = self.pmass[pos]; tol = m * ppm / 1e6; lo = np.searchsorted(self.pmass, m - tol, 'left'); hi = np.searchsorted(self.pmass, m + tol, 'right')
        out = np.empty((len(pos), K), dtype=np.int64)
        for r, (a, b, q) in enumerate(zip(lo, hi, pos)):
            if b - a <= 1:
                out[r] = rng.integers(0, len(self.pmass), K)
            else:
                c = rng.integers(a, b, K); bad = c == q
                if bad.any():
                    c[bad] = np.where(c[bad] + 1 < b, c[bad] + 1, a)
                out[r] = c
        return out

    def peers(self, i, rng, kmax=4):
        s = self.six[i]; a, b = self._gb[s], self._gb[s + 1]
        if b - a <= 1:
            return [i]
        cand = self._go[a:b]; k = int(rng.integers(2, min(kmax, b - a) + 1)); pick = rng.choice(cand, size=min(k, len(cand)), replace=False)
        return list(pick) if i in pick else [i] + list(pick[:-1])

    def merged(self, idxs, maxlen):
        mz = np.concatenate([self.mz[self.off[j]:min(self.off[j] + maxlen, self.off[j + 1])] for j in idxs])
        it = np.concatenate([self.it[self.off[j]:min(self.off[j] + maxlen, self.off[j + 1])] for j in idxs])
        o = np.argsort(mz, kind='stable'); mz, it = mz[o], it[o]; keep = np.ones(len(mz), bool)
        for j in range(1, len(mz)):
            if mz[j] - mz[j - 1] < 0.005:
                if it[j] >= it[j - 1]: keep[j - 1] = False
                else: keep[j] = False
        mz, it = mz[keep], it[keep]
        if len(mz) > maxlen:
            top = np.sort(np.argsort(-it, kind='stable')[:maxlen]); mz, it = mz[top], it[top]
        return mz, it

    def batch(self, ids, K, rng, aug=False, merge_p=0.0):
        B = len(ids); lens = np.minimum(self.off[ids + 1] - self.off[ids], MAX_PEAKS); N = max(int(lens.max()), 1)
        mz = np.zeros((B, N), np.float32); it = np.zeros((B, N), np.float32); pad = np.ones((B, N), bool)
        for r, (i, l) in enumerate(zip(ids, lens)):
            a = self.off[i]; mz[r, :l] = self.mz[a:a + l]; it[r, :l] = self.it[a:a + l]; pad[r, :l] = False
        if merge_p > 0:
            for r, i in enumerate(ids):
                if rng.random() >= merge_p:
                    continue
                pk = self.peers(i, rng)
                if len(pk) < 2:
                    continue
                m2, i2 = self.merged(pk, N); n2 = len(m2); mz[r] = 0; it[r] = 0; pad[r] = True; mz[r, :n2] = m2; it[r, :n2] = i2; pad[r, :n2] = False
        if aug:
            keep = rng.random((B, N)) > rng.uniform(0.0, 0.30, size=(B, 1)); pad = pad | ~keep
            it = it * np.exp(rng.normal(0.0, 0.25, size=(B, N))).astype(np.float32); mz = mz * (1.0 + rng.normal(0.0, 5e-6, size=(B, N))).astype(np.float32)
            allpad = pad.all(1)
            if allpad.any():
                pad[allpad, 0] = False
        T = lambda x: torch.as_tensor(x, device=self.device); ce = np.where(self.ce[ids] < 0, 25.0, self.ce[ids]).astype(np.float32)
        inp = (T(mz), T(it), T(pad), T(self.prec[ids]), T(self.ad[ids]), T(self.ins[ids]), T(ce), T(self.mode[ids]))
        pos = self.s2p[self.six[ids]]; cand = torch.as_tensor(np.concatenate([pos[:, None], self.sample_negs(pos, K, rng)], 1), device=self.device)
        return inp, self.PFP[torch.as_tensor(pos, device=self.device)].float(), cand


def scores(D, z, cand):
    raw = torch.bmm(D.PFP[cand].float(), z.unsqueeze(-1)).squeeze(-1)
    return (raw - raw.mean(1, keepdim=True)) / math.sqrt(D.nbits)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--data', required=True); ap.add_argument('--out', required=True)
    ap.add_argument('--steps', type=int, default=24000); ap.add_argument('--bs', type=int, default=256); ap.add_argument('--lr', type=float, default=2e-4)
    ap.add_argument('--d', type=int, default=512); ap.add_argument('--layers', type=int, default=6); ap.add_argument('--K', type=int, default=63)
    ap.add_argument('--lam', type=float, default=1.0); ap.add_argument('--warm', type=int, default=2000); ap.add_argument('--seed', type=int, default=404)
    ap.add_argument('--merge_p', type=float, default=0.6); ap.add_argument('--val_every', type=int, default=2000); ap.add_argument('--n_val', type=int, default=4096)
    ap.add_argument('--max_minutes', type=float, default=1e9)
    a = ap.parse_args(); dev = 'cuda' if torch.cuda.is_available() else 'cpu'
    torch.manual_seed(a.seed); np.random.seed(a.seed)   # seed BEFORE model init (upstream seeded after)
    D = Data(a.data, dev); model = FPNet(D.nbits, d=a.d, layers=a.layers).to(dev)
    opt = torch.optim.AdamW(model.parameters(), lr=a.lr, weight_decay=0.01, betas=(0.9, 0.98))
    bf16 = dev == 'cuda' and torch.cuda.is_bf16_supported(); start = 0; best = -1.0; last = a.out + '.last'
    if os.path.exists(last):
        ck = torch.load(last, map_location=dev, weights_only=False); model.load_state_dict(ck['model']); opt.load_state_dict(ck['opt']); start = ck['step']; best = ck.get('best', -1.0)
    vr = np.random.default_rng(a.seed + 1); VIDS = np.sort(vr.choice(D.va, size=min(a.n_val, len(D.va)), replace=False))
    TIDS = np.sort(vr.choice(D.tr, size=min(a.n_val, len(D.tr)), replace=False))   # fixed train subset for the train/val gap
    print(json.dumps({'device': dev, 'gpu': torch.cuda.get_device_name(0) if dev == 'cuda' else None, 'bf16': bf16, 'params_M': round(sum(p.numel() for p in model.parameters()) / 1e6, 1),
                      'start': start, 'args': vars(a)}), flush=True)
    lr_at = lambda s: a.lr * s / max(1, a.warm) if s < a.warm else a.lr * (0.02 + 0.98 * 0.5 * (1 + math.cos(math.pi * min((s - a.warm) / max(1, a.steps - a.warm), 1.0))))
    rng = np.random.default_rng(a.seed * 1000 + start); t0 = time.time(); acc = [0.0, 0.0, 0.0, 0]

    def save(path, step):
        torch.save({'model': model.state_dict(), 'opt': opt.state_dict(), 'step': step, 'best': best, 'nbits': D.nbits, 'd': a.d, 'layers': a.layers,
                    'merge_p': a.merge_p, 'seed': a.seed}, path + '.tmp'); os.replace(path + '.tmp', path)

    def validate(ids):
        model.eval(); r = np.random.default_rng(a.seed + 7); top1 = []; rr = []; bce = []
        with torch.no_grad():
            for s in range(0, len(ids), 128):
                inp, y, cand = D.batch(ids[s:s + 128], a.K, r, aug=False, merge_p=a.merge_p)
                with torch.autocast('cuda', dtype=torch.bfloat16, enabled=bf16):
                    z = model(*inp)
                z = z.float(); bce.append(F.binary_cross_entropy_with_logits(z, y).item()); sc = scores(D, z, cand)
                rank = (sc > sc[:, :1]).sum(1) + 1; top1.append((rank == 1).float().mean().item()); rr.append((1.0 / rank.float()).mean().item())
        model.train(); return float(np.mean(bce)), float(np.mean(top1)), float(np.mean(rr))

    for step in range(start, a.steps):
        for g in opt.param_groups:
            g['lr'] = lr_at(step)
        ids = rng.choice(D.tr, size=a.bs, replace=False); inp, y, cand = D.batch(ids, a.K, rng, aug=True, merge_p=a.merge_p)
        opt.zero_grad(set_to_none=True)
        with torch.autocast('cuda', dtype=torch.bfloat16, enabled=bf16):
            z = model(*inp)
        z = z.float(); lb = F.binary_cross_entropy_with_logits(z, y); sc = scores(D, z, cand)
        lc = F.cross_entropy(sc, torch.zeros(len(ids), dtype=torch.long, device=z.device)); loss = lb + a.lam * lc
        if not torch.isfinite(loss):
            continue
        loss.backward(); torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0); opt.step()
        acc[0] += lb.item(); acc[1] += lc.item(); acc[2] += (sc.argmax(1) == 0).float().mean().item(); acc[3] += 1
        if step % 200 == 0:
            el = time.time() - t0
            print(json.dumps({'step': step, 'bce': round(acc[0] / acc[3], 4), 'ctr': round(acc[1] / acc[3], 4), 'top1': round(acc[2] / acc[3], 3), 'lr': lr_at(step),
                              's': round(el), 'spec_s': round((step - start + 1) * a.bs / max(el, 1))}), flush=True); acc = [0.0, 0.0, 0.0, 0]
        if (step + 1) % a.val_every == 0 or step + 1 == a.steps:
            vb, vt, vm = validate(VIDS); tb, tt, tm = validate(TIDS); tag = vm > best
            if tag:
                best = vm; save(a.out, step + 1)
            save(last, step + 1)
            print(json.dumps({'VAL': step + 1, 'bce': round(vb, 4), 'hardneg_top1': round(vt, 4), 'mrr': round(vm, 4), 'train_mrr': round(tm, 4),
                              'gap_pct': round(100 * (tm - vm) / max(tm, 1e-9), 1), 'best': tag}), flush=True)
        if (time.time() - t0) / 60 > a.max_minutes:
            print(json.dumps({'stage': 'time_budget', 'step': step + 1}), flush=True); save(last, step + 1); break
    print(json.dumps({'stage': 'done', 'best_val_mrr': best}), flush=True)


if __name__ == '__main__':
    main()
