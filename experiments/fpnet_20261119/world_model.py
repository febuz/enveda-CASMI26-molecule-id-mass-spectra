"""JEPA-style latent world model of the physical process molecule (+ adduct, energy, precursor) -> MS/MS spectrum (owner 21-11).

Instead of generating every spectral detail (the autoregressive/LLM route), it predicts the EMBEDDING of the spectrum from the
molecule and the measurement conditions (LeCun's joint-embedding predictive architecture). Components:
  spec    online spectrum encoder (peak-set transformer trunk, high-precision m/z phases), z_s
  target  EMA copy of the spectrum encoder (stop-gradient target, JEPA)
  mol     molecule encoder on the 4096-bit Morgan fingerprint, z_m
  pred    predictor (z_m, conditions) -> predicted spectrum embedding p
Loss (pre-registered): ||norm(p) - norm(target(spec))||^2 + 0.5 * InfoNCE(p, z_s; tau 0.07) + 0.04 * variance hinge on z_s.
Score of candidate c for spectrum s: cos(pred(mol(c), cond_s), spec(s)).
World tests: (1) transformation test - for library pairs that differ by one tailoring step, does the predicted latent shift
p(product)-p(parent) point the same way as the observed shift z(product)-z(parent)? (2) adduct test - same for [M+H]+ vs
[M+Na]+ spectra of one identity, where only the conditions change.
"""
import copy
import torch
import torch.nn as nn
import torch.nn.functional as F


class WorldModel(nn.Module):
    def __init__(self, meta_dim, nbits, spec_factory, zdim=256, ema=.996):
        super().__init__()
        self.spec = spec_factory(zdim)   # PeakTransformer(meta_dim, ..., out_dim=zdim)
        self.target = copy.deepcopy(self.spec)
        for p in self.target.parameters():
            p.requires_grad_(False)
        self.mol = nn.Sequential(nn.Linear(nbits, 1024), nn.GELU(), nn.LayerNorm(1024), nn.Linear(1024, zdim))
        self.pred = nn.Sequential(nn.Linear(zdim+meta_dim, 512), nn.GELU(), nn.LayerNorm(512), nn.Linear(512, zdim))
        self.ema = ema

    def encode(self, m, v, meta, prec):
        return self.spec(m, v, meta, prec)

    def predict(self, fp_bits, meta):
        return self.pred(torch.cat([self.mol(fp_bits), meta], 1))

    @torch.no_grad()
    def ema_update(self):
        for pt, ps in zip(self.target.parameters(), self.spec.parameters()):
            pt.mul_(self.ema).add_(ps.detach(), alpha=1-self.ema)

    def loss(self, m, v, meta, prec, fp_bits):
        zs = self.spec(m, v, meta, prec); p = self.predict(fp_bits, meta)
        with torch.no_grad():
            t = self.target(m, v, meta, prec)
        pn, tn, zn = F.normalize(p.float(), dim=1), F.normalize(t.float(), dim=1), F.normalize(zs.float(), dim=1)
        jepa = ((pn-tn)**2).sum(1).mean()
        logits = pn@zn.T/.07; labels = torch.arange(len(pn), device=pn.device)
        nce = .5*(F.cross_entropy(logits, labels)+F.cross_entropy(logits.T, labels))
        var = F.relu(1-torch.sqrt(zs.float().var(0)+1e-4)).mean()
        return jepa+.5*nce+.04*var, {'jepa': float(jepa), 'nce': float(nce), 'var': float(var)}


def shift_alignment(pred_a, pred_b, obs_a, obs_b):
    """Mean cosine between predicted and observed latent shifts; plus a null with shuffled pairs."""
    dp, do = F.normalize(pred_b-pred_a, dim=1), F.normalize(obs_b-obs_a, dim=1)
    real = (dp*do).sum(1)
    null = (dp*do[torch.randperm(len(do), generator=torch.Generator().manual_seed(17))]).sum(1)
    return {'pairs': len(real), 'mean_cos': float(real.mean()), 'null_mean_cos': float(null.mean()),
            'share_positive': float((real > 0).float().mean())}
