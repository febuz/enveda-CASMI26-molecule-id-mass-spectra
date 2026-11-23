"""T1 forward model (pre-registered 23-11; chapter 88 T1 / chapter 89 §2): directed-edge MPNN over the candidate graph;
channel logit l_s(f,k) = a(f) + b(f) + c_k(f) + delta_s(f,k); mixture over latent protonation sites s with weights
w = softmax(prior(site state, cond)); q(f,k) = sum_s w_s softmax_s(l_s)(f,k). Generative score
S(G|x) = sum_p y_p log(q~_p + eps), q~_p = predicted mass within tol of peak p. Own clean-room code.
Attribution: Claude (Opus 5.5), 23-11.
"""
from __future__ import annotations
import numpy as np
import torch
import torch.nn as nn

EPS = 1e-3


def mlp(i, h, o):
    return nn.Sequential(nn.Linear(i, h), nn.ReLU(), nn.Linear(h, h), nn.ReLU(), nn.Linear(h, o))


class T1(nn.Module):
    def __init__(self, af=18, bf=6, h=64, layers=4, n_cond=64, cond=16):
        super().__init__()
        self.Wi = nn.Linear(af+bf, h); self.Wh = nn.Linear(h, h); self.Wo = nn.Linear(af+h, h); self.layers = layers
        self.cond = nn.EmbeddingBag(n_cond, cond, mode='sum')
        self.cut = mlp(h+cond, h, 1); self.size = mlp(4+cond, 32, 1); self.kterm = mlp(4+5+cond, 32, 1)
        self.delta = mlp(2*h+1+8+5+cond, 64, 1); self.prior = mlp(h+cond, 32, 1); self.noprot = nn.Parameter(torch.zeros(h))

    def encode(self, g):
        x, e, ei = g['atom_feat'], g['bond_feat'], g['edge_index']; src, dst = ei[0], ei[1]; E = e.shape[0]
        rev = torch.arange(E, device=x.device) ^ 1   # edges come in pairs (2i: u->v, 2i+1: v->u)
        h0 = torch.relu(self.Wi(torch.cat([x[src], e], 1))); h = h0
        for _ in range(self.layers):
            inc = torch.zeros(x.shape[0], h.shape[1], device=x.device).index_add_(0, dst, h)   # sum of messages entering each atom
            h = torch.relu(h0 + self.Wh(inc[src] - h[rev]))                                    # D-MPNN: exclude the reverse edge
        node = torch.relu(self.Wo(torch.cat([x, torch.zeros(x.shape[0], h.shape[1], device=x.device).index_add_(0, dst, h)], 1)))
        return h, node

    def logq(self, g, cond_tokens):
        """log q over channels [F, 5] for one molecule g (tensors on device)."""
        dev = g['atom_feat'].device; h, node = self.encode(g); c = self.cond(cond_tokens.view(1, -1)).squeeze(0)
        A = g['frag_atoms'].float(); F, n = A.shape; cuts = g['cut_bond']; cutf = g['cut_frag']   # flat (fragment, bond) pairs
        # b(f): sum over severed bonds of MLP(h(in->out) + h(out->in) + cond); symmetric in the two sides (shared by complementary ions)
        hb = h[2*cuts] + h[2*cuts+1]
        b = torch.zeros(F, device=dev).index_add_(0, cutf, self.cut(torch.cat([hb, c.expand(len(cuts), -1)], 1)).squeeze(1)) if len(cuts) else torch.zeros(F, device=dev)
        frac = A.sum(1)/n; mfrac = g['frag_mass']/g['frag_mass'].max(); ncut = g['n_cuts'].float()
        sz = torch.stack([frac, mfrac, ncut/2., g['frag_mass']/1000.], 1)
        a = self.size(torch.cat([sz, c.expand(F, -1)], 1)).squeeze(1)
        K = torch.eye(5, device=dev); kz = self.kterm(torch.cat([sz.repeat_interleave(5, 0), K.repeat(F, 1), c.expand(5*F, -1)], 1)).view(F, 5)
        base = (a+b)[:, None] + kz                                                   # [F, 5]
        pooled = (A @ node)/A.sum(1, keepdim=True).clamp(min=1.)                       # fragment state
        S = g['sites']
        if len(S) == 0:
            return torch.log_softmax(base.view(-1), 0).view(F, 5)
        comps, wl = [], []
        for si in range(len(S)):
            ss = node[S[si]]; ins = g['site_inside'][:, si].float()[:, None]; dist = torch.nn.functional.one_hot(g['site_dist'][:, si], 8).float()
            feat = torch.cat([pooled.repeat_interleave(5, 0), ss.expand(5*F, -1), ins.repeat_interleave(5, 0), dist.repeat_interleave(5, 0), K.repeat(F, 1), c.expand(5*F, -1)], 1)
            ls = base + self.delta(feat).view(F, 5)
            comps.append(torch.log_softmax(ls.view(-1), 0)); wl.append(self.prior(torch.cat([ss, c])).squeeze())
        logw = torch.log_softmax(torch.stack(wl), 0)
        return torch.logsumexp(torch.stack(comps, 0) + logw[:, None], 0).view(F, 5)

    def score(self, g, cond_tokens, peaks):
        """S(G|x) = sum_p y_p log(q~_p + eps); peaks: dict with 'y' [P] and 'match' (peak index, channel flat index) pairs."""
        lq = self.logq(g, cond_tokens).view(-1); q = lq.exp(); P = peaks['y'].shape[0]
        qt = torch.zeros(P, device=q.device).index_add_(0, peaks['pidx'], q[peaks['cidx']]) if len(peaks['pidx']) else torch.zeros(P, device=q.device)
        return (peaks['y'] * torch.log(qt + EPS)).sum()


def to_tensors(ch, dev='cpu'):
    """channels() dict -> tensors for T1.logq."""
    cut_frag, cut_bond = [], []
    for fi, cs in enumerate(ch['frag_cuts']):
        for b in cs:
            cut_frag.append(fi); cut_bond.append(b)
    t = lambda x, dt: torch.as_tensor(np.asarray(x), dtype=dt, device=dev)
    return {'atom_feat': t(ch['atom_feat'], torch.float32), 'bond_feat': t(ch['bond_feat'], torch.float32), 'edge_index': t(ch['edge_index'], torch.long),
            'frag_atoms': t(ch['frag_atoms'], torch.bool), 'frag_mass': t(ch['frag_mass'], torch.float32), 'n_cuts': t([len(c) for c in ch['frag_cuts']], torch.long),
            'cut_frag': t(cut_frag, torch.long), 'cut_bond': t(cut_bond, torch.long), 'sites': list(ch['sites']),
            'site_inside': t(ch['site_inside'], torch.bool), 'site_dist': t(ch['site_dist'], torch.long)}


def peak_match(ch, mzs, ints, precursor_mz, ppm=20., min_da=.003, top=50):
    """Peak weights y_p = sqrt(I) normalised over the top-50 peaks in m/z 40 .. precursor+0.5; (peak, channel) matches within tolerance."""
    mz = np.asarray(mzs, float); it = np.asarray(ints, float); ok = np.isfinite(mz) & np.isfinite(it) & (it > 0) & (mz >= 40) & (mz <= precursor_mz+.5)
    mz, it = mz[ok], it[ok]
    if len(mz) == 0:
        return None
    o = np.argsort(-it)[:top]; mz, it = mz[o], it[o]; y = np.sqrt(it); y = y/y.sum()
    cm = ch['channel_mz'].reshape(-1); order = np.argsort(cm); cs = cm[order]; pidx, cidx = [], []
    for p, m in enumerate(mz):
        tol = max(min_da, ppm*1e-6*m); lo, hi = np.searchsorted(cs, m-tol), np.searchsorted(cs, m+tol, side='right')
        for j in order[lo:hi]:
            pidx.append(p); cidx.append(int(j))
    return {'y': torch.as_tensor(y, dtype=torch.float32), 'pidx': torch.as_tensor(pidx, dtype=torch.long), 'cidx': torch.as_tensor(cidx, dtype=torch.long)}
