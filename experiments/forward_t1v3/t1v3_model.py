"""T1-v3 batched forward model (owner 24-11, chapter 115). Same parameters and mathematics as T1 (experiments/forward_t1/t1_model.py),
evaluated for many (molecule, spectrum) items at once: concatenated graphs, segment log-softmax per molecule and per protonation site.
Fragment atom sets are stored as 64-bit masks (T1 caps molecules at 60 heavy atoms). Instrument tokens use a fixed SHA-256 map
(T1-v2 used the per-process Python hash()). parity() checks logq_batch against T1.logq per molecule.
Attribution: Claude (Opus 5.5), 24-11. No pandas."""
from __future__ import annotations
import hashlib
import numpy as np
import torch
import torch.nn.functional as F_
from t1_model import T1, EPS, to_tensors
from t1_fragments import KS as KSHIFT, M_H, M_PROTON

KS = 5


def inst_token(inst):
    return int(hashlib.sha256(str(inst).encode()).hexdigest(), 16) % 40


def ce_token(ce):
    try:
        v = [float(y) for y in ce if y is not None] if hasattr(ce, '__len__') and not isinstance(ce, (str, bytes)) else [float(ce)]
        v = [y for y in v if np.isfinite(y)]; c = float(np.mean(v)) if v else np.nan
    except (TypeError, ValueError):
        c = np.nan
    return 40 + min(int(c // 10), 20) if np.isfinite(c) else 61


def compact(ch):
    """channels() dict -> compact numpy record (atom masks as uint64)."""
    am = ch['frag_atoms']; F, n = am.shape
    w = (np.uint64(1) << np.arange(n, dtype=np.uint64))
    masks = (am.astype(np.uint64) * w[None, :]).sum(1).astype(np.uint64)
    cf, cb = [], []
    for fi, cs in enumerate(ch['frag_cuts']):
        for b in cs:
            cf.append(fi); cb.append(b)
    S = len(ch['sites'])
    return {'n': n, 'af': ch['atom_feat'].astype(np.float32), 'bf': ch['bond_feat'].astype(np.float32), 'ei': ch['edge_index'].astype(np.int32),
            'mask': masks, 'count': am.sum(1).astype(np.int16), 'mass': ch['frag_mass'].astype(np.float64), 'ncut': np.asarray([len(c) for c in ch['frag_cuts']], np.int8),
            'cf': np.asarray(cf, np.int32), 'cb': np.asarray(cb, np.int32), 'sites': np.asarray(ch['sites'], np.int32),
            'ins': ch['site_inside'][:, :S].astype(np.bool_) if S else np.zeros((F, 0), np.bool_),
            'dist': ch['site_dist'][:, :S].astype(np.int8) if S else np.zeros((F, 0), np.int8),
            }   # channel m/z is derived from the float64 fragment mass in match_peaks (same formula as t1_fragments)


def match_peaks(rec, mzs, ints, precursor_mz, ppm=20., min_da=.003, top=50):
    """Same rule as t1_model.peak_match: y_p = sqrt(I) normalised over the top-50 peaks in m/z 40..precursor+0.5; matches within tolerance."""
    mz = np.asarray(mzs if mzs is not None else [], float); it = np.asarray(ints if ints is not None else [], float)
    ok = np.isfinite(mz) & np.isfinite(it) & (it > 0) & (mz >= 40) & (mz <= precursor_mz+.5); mz, it = mz[ok], it[ok]
    if len(mz) == 0:
        return None
    o = np.argsort(-it)[:top]; mz, it = mz[o], it[o]; y = np.sqrt(it); y = y/y.sum()
    cm = (rec['mass'][:, None] + np.asarray(KSHIFT, np.float64)[None, :]*M_H + M_PROTON).reshape(-1); order = np.argsort(cm); cs = cm[order]; pidx, cidx = [], []
    for p, m in enumerate(mz):
        tol = max(min_da, ppm*1e-6*m); lo, hi = np.searchsorted(cs, m-tol), np.searchsorted(cs, m+tol, side='right')
        for j in order[lo:hi]:
            pidx.append(p); cidx.append(int(j))
    return {'y': y.astype(np.float32), 'pidx': np.asarray(pidx, np.int32), 'cidx': np.asarray(cidx, np.int32)}


def collate(items, dev):
    """items: list of (rec, tok(2,), pk). Returns a dict of device tensors with global indices."""
    X, E, EI, tok = [], [], [], []
    f_item, f_n, f_cnt, f_mass, f_ncut, fa_f, fa_a, c_f, c_b = [], [], [], [], [], [], [], [], []
    s_node, s_item, p_f, p_s, p_ins, p_dist = [], [], [], [], [], []
    y, pk_item, pidx, cidx = [], [], [], []
    ao = eo = fo = so = po = 0
    for i, (r, t, pk) in enumerate(items):
        n = r['n']; F = len(r['mask']); S = len(r['sites'])
        X.append(r['af']); E.append(r['bf']); EI.append(r['ei'] + ao); tok.append(t)
        f_item.append(np.full(F, i, np.int64)); f_n.append(np.full(F, n, np.float32)); f_cnt.append(r['count'].astype(np.float32))
        f_mass.append(r['mass']); f_ncut.append(r['ncut'].astype(np.float32))
        bits = ((r['mask'][:, None] >> np.arange(n, dtype=np.uint64)[None, :]) & np.uint64(1)).astype(bool)
        ff, aa = np.nonzero(bits); fa_f.append(ff + fo); fa_a.append(aa + ao)
        c_f.append(r['cf'] + fo); c_b.append(r['cb'] + eo//2)
        if S:
            s_node.append(r['sites'] + ao); s_item.append(np.full(S, i, np.int64))
            gf = np.repeat(np.arange(F), S); gs = np.tile(np.arange(S), F)
            p_f.append(gf + fo); p_s.append(gs + so); p_ins.append(r['ins'][gf, gs]); p_dist.append(r['dist'][gf, gs])
        if pk is not None:
            y.append(pk['y']); pk_item.append(np.full(len(pk['y']), i, np.int64)); pidx.append(pk['pidx'] + po); cidx.append(pk['cidx'] + 5*fo)
            po += len(pk['y'])
        ao += n; eo += r['ei'].shape[1]; fo += F; so += S
    T = lambda L, dt, empty=(0,): torch.as_tensor(np.concatenate(L) if L else np.zeros(empty), dtype=dt, device=dev)
    return {'x': T(X, torch.float32, (0, X[0].shape[1] if X else 1)), 'e': T(E, torch.float32), 'ei': torch.as_tensor(np.concatenate(EI, 1), dtype=torch.long, device=dev),
            'tok': torch.as_tensor(np.asarray(tok), dtype=torch.long, device=dev), 'B': len(items),
            'f_item': T(f_item, torch.long), 'f_n': T(f_n, torch.float32), 'f_cnt': T(f_cnt, torch.float32), 'f_mass': T(f_mass, torch.float32),
            'f_ncut': T(f_ncut, torch.float32), 'fa_f': T(fa_f, torch.long), 'fa_a': T(fa_a, torch.long), 'c_f': T(c_f, torch.long), 'c_b': T(c_b, torch.long),
            's_node': T(s_node, torch.long), 's_item': T(s_item, torch.long), 'p_f': T(p_f, torch.long), 'p_s': T(p_s, torch.long),
            'p_ins': T(p_ins, torch.float32), 'p_dist': T(p_dist, torch.long),
            'y': T(y, torch.float32), 'pk_item': T(pk_item, torch.long), 'pidx': T(pidx, torch.long), 'cidx': T(cidx, torch.long)}


def seg_lse(v, idx, size):
    """log-sum-exp of v grouped by idx (size groups); empty groups -> -inf."""
    m = torch.full((size,), -torch.inf, device=v.device, dtype=v.dtype).scatter_reduce(0, idx, v.detach(), 'amax', include_self=True)
    m0 = torch.where(torch.isfinite(m), m, torch.zeros_like(m))
    s = torch.zeros(size, device=v.device, dtype=v.dtype).index_add_(0, idx, torch.exp(v - m0[idx]))
    return m0 + torch.log(s)


class T1B(T1):
    """T1 with batched evaluation. logq_batch returns log q over channels, flat [Ftot*5] (index f*5+k), for every item in the batch."""

    def logq_batch(self, b):
        dev = b['x'].device; B = b['B']; Ft = b['f_item'].shape[0]
        x, e, ei = b['x'], b['e'], b['ei']; src, dst = ei[0], ei[1]; Ne = e.shape[0]
        rev = torch.arange(Ne, device=dev) ^ 1
        h0 = torch.relu(self.Wi(torch.cat([x[src], e], 1))); h = h0
        for _ in range(self.layers):
            inc = torch.zeros(x.shape[0], h.shape[1], device=dev).index_add_(0, dst, h)
            h = torch.relu(h0 + self.Wh(inc[src] - h[rev]))
        node = torch.relu(self.Wo(torch.cat([x, torch.zeros(x.shape[0], h.shape[1], device=dev).index_add_(0, dst, h)], 1)))
        c = self.cond(b['tok'])                                                      # [B, cond]
        cf = c[b['f_item']]                                                          # [Ft, cond]
        bterm = torch.zeros(Ft, device=dev)
        if b['c_f'].numel():
            hb = h[2*b['c_b']] + h[2*b['c_b']+1]
            bterm = bterm.index_add(0, b['c_f'], self.cut(torch.cat([hb, cf[b['c_f']]], 1)).squeeze(1))
        mmax = torch.zeros(B, device=dev).scatter_reduce(0, b['f_item'], b['f_mass'], 'amax', include_self=False)
        sz = torch.stack([b['f_cnt']/b['f_n'], b['f_mass']/mmax[b['f_item']], b['f_ncut']/2., b['f_mass']/1000.], 1)
        a = self.size(torch.cat([sz, cf], 1)).squeeze(1)
        K = torch.eye(5, device=dev)
        kz = self.kterm(torch.cat([sz.repeat_interleave(5, 0), K.repeat(Ft, 1), cf.repeat_interleave(5, 0)], 1)).view(Ft, 5)
        base = (a + bterm)[:, None] + kz                                             # [Ft, 5]
        pooled = torch.zeros(Ft, node.shape[1], device=dev).index_add_(0, b['fa_f'], node[b['fa_a']]) / b['f_cnt'].clamp(min=1.)[:, None]
        chan_item = b['f_item'].repeat_interleave(5)                                 # [Ft*5]
        out = base.reshape(-1) - seg_lse(base.reshape(-1), chan_item, B)[chan_item]   # no-site molecules
        Sg = b['s_node'].shape[0]
        if Sg:
            pf, ps = b['p_f'], b['p_s']; P = pf.shape[0]
            ss = node[b['s_node']]                                                   # [Sg, h]
            dist = F_.one_hot(b['p_dist'], 8).float()
            feat = torch.cat([pooled[pf].repeat_interleave(5, 0), ss[ps].repeat_interleave(5, 0), b['p_ins'][:, None].repeat_interleave(5, 0),
                              dist.repeat_interleave(5, 0), K.repeat(P, 1), cf[pf].repeat_interleave(5, 0)], 1)
            ls = base[pf] + self.delta(feat).view(P, 5)                              # [P, 5]
            seg_s = ps.repeat_interleave(5)
            comp = ls.reshape(-1) - seg_lse(ls.reshape(-1), seg_s, Sg)[seg_s]        # log softmax per (molecule, site)
            wl = self.prior(torch.cat([ss, c[b['s_item']]], 1)).squeeze(1)         # [Sg]
            logw = wl - seg_lse(wl, b['s_item'], B)[b['s_item']]
            v = comp + logw[ps].repeat_interleave(5)
            chan = (pf*5)[:, None] + torch.arange(5, device=dev)[None, :]
            mix = seg_lse(v, chan.reshape(-1), Ft*5)                                 # -inf for fragments of no-site molecules
            has = torch.zeros(B, dtype=torch.bool, device=dev); has[b['s_item']] = True
            out = torch.where(has[chan_item], mix, out)
        return out

    def score_batch(self, b):
        """S per item = sum_p y_p log(q~_p + eps)."""
        lq = self.logq_batch(b); q = lq.exp(); B = b['B']; P = b['y'].shape[0]
        qt = torch.zeros(P, device=q.device).index_add_(0, b['pidx'], q[b['cidx']]) if b['pidx'].numel() else torch.zeros(P, device=q.device)
        return torch.zeros(B, device=q.device).index_add_(0, b['pk_item'], b['y']*torch.log(qt + EPS))


def parity(model, chs, dev='cpu', tol=1e-4):
    """Max abs difference between logq_batch and the reference per-molecule T1.logq on the given channels() dicts."""
    recs = [compact(c) for c in chs]; toks = [np.asarray([3, 45]) for _ in chs]
    b = collate([(r, t, None) for r, t in zip(recs, toks)], dev)
    with torch.no_grad():
        lb = model.logq_batch(b); worst, off = 0., 0
        for c, r, t in zip(chs, recs, toks):
            ref = model.logq(to_tensors(c, dev), torch.as_tensor(t, device=dev)).reshape(-1); n = ref.shape[0]
            worst = max(worst, float((lb[off:off+n]-ref).abs().max())); off += n
    return worst
