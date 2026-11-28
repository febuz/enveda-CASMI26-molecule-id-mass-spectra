"""DreaMS-B core: pure-torch re-implementation of the DreaMS spectrum encoder, with no pandas, Lightning or DreaMS
package import (Claude, 28-11).

Source: DreaMS (pluskal-lab/DreaMS, commit dbec3a0b, MIT License, (c) 2024 Roman Bushuiev). The layer maths follows
dreams/models/layers/{feed_forward,fourier_features}.py and dreams/models/dreams/{dreams,layers}.py. Weights:
ssl_model.ckpt, Zenodo 10997887 (CC BY 4.0), sha256 4b73da58...; the backbone state was extracted without the SSL heads.

Hyperparameters, read from the checkpoint:
  d_fourier 980 + d_peak 44 = d_model 1024; 7 layers; 8 heads; pre-norm LayerNorm; no transformer bias; dot-product
  attention; graphormer_mz_diffs=True, non-parametrised; Fourier 'lin_float_int' (x_min 1e-4, x_max 1000, frozen);
  ff_fourier 5 layers of 512; ff_peak depth 1; max_mz 1000; precursor token first with intensity 1.1; top 60 peaks.

Exact speed-ups (identical maths, tested in dreams_b_bench.py):
  - Graphormer bias: the original sums over the 980-d difference tensor (B,N,N,980), i.e. sum_k(f_ik - f_jk) = s_i - s_j
    with s = f.sum(-1). We compute s_i - s_j (B,N,N) directly, with no 4-D tensor.
  - Attention via F.scaled_dot_product_attention with the bias as an additive float mask. The original masks the query
    rows of padded positions (uniform attention); we replicate that by setting those rows to mean(V).
  - Frozen lower part (Fourier, ff_fourier, ff_peak, layers < n_frozen) under torch.no_grad.
"""
from __future__ import annotations
import math
import torch
from torch import nn
import torch.nn.functional as F

MAX_MZ = 1000.; PREC_INTENS = 1.1; N_PEAKS = 60


class FF(nn.Module):   # dreams.models.layers.feed_forward.FeedForward (ReLU, dropout between, act_last=True)
    def __init__(self, in_dim, out_dim, hidden, depth, dropout=.1, bias=True):
        super().__init__(); layers = []
        for l in range(depth):
            d1 = hidden if l else in_dim; d2 = hidden if l != depth-1 else out_dim
            layers.append(nn.Linear(d1, d2, bias=bias))
            if l != depth-1:
                layers.append(nn.Dropout(dropout))
            layers.append(nn.ReLU())
        self.ff = nn.Sequential(*layers)

    def forward(self, x):
        return self.ff(x)


class Fourier(nn.Module):
    def __init__(self, n_freq):
        super().__init__(); self.b = nn.Parameter(torch.zeros(1, n_freq), requires_grad=False)

    def forward(self, x):   # x (B,N,1) raw m/z
        x = 2*math.pi*x @ self.b
        return torch.cat((torch.cos(x), torch.sin(x)), dim=-1)


class MHA(nn.Module):
    def __init__(self, d=1024, h=8, att_dropout=.1):
        super().__init__(); self.d, self.h, self.p = d, h, att_dropout; self.weights = nn.Parameter(torch.empty(4*d, d))

    def forward(self, x, attn_bias, pad):   # attn_bias (B,1,N,N) graphormer bias; pad (B,N) padded positions
        B, N, _ = x.shape; hd = self.d//self.h
        q, k, v = F.linear(x, self.weights[:3*self.d]).chunk(3, dim=-1)
        q, k, v = (t.reshape(B, N, self.h, hd).transpose(1, 2) for t in (q, k, v))
        o = F.scaled_dot_product_attention(q, k, v, attn_mask=attn_bias.to(q.dtype), dropout_p=self.p if self.training else 0.)
        # Original DreaMS: masked_fill(mask.unsqueeze(1).unsqueeze(-1), -1e9) masks the *query rows* of padded positions,
        # so those rows attend uniformly (mean of V) and real queries also see padded keys. Replicated exactly:
        o = torch.where(pad[:, None, :, None], v.mean(dim=2, keepdim=True).expand_as(o), o)
        return F.linear(o.transpose(1, 2).reshape(B, N, self.d), self.weights[3*self.d:])


class TFF(nn.Module):
    def __init__(self, d=1024, dropout=.1):
        super().__init__(); self.p = dropout; self.in_proj = nn.Linear(d, 4*d, bias=False); self.out_proj = nn.Linear(4*d, d, bias=False)

    def forward(self, x):
        return self.out_proj(F.dropout(F.relu(self.in_proj(x)), p=self.p, training=self.training))


class Encoder(nn.Module):
    def __init__(self, n_layers=7, d=1024, h=8, residual_dropout=.1):
        super().__init__(); self.rd = residual_dropout; self.n = n_layers
        self.atts = nn.ModuleList([MHA(d, h) for _ in range(n_layers)]); self.ffs = nn.ModuleList([TFF(d) for _ in range(n_layers)])
        self.scales = nn.ModuleList([nn.LayerNorm(d) for _ in range(2*n_layers+1)])

    def layer(self, i, x, bias, pad):
        r = x; x = self.atts[i](self.scales[2*i](x), bias, pad); x = r+F.dropout(x, p=self.rd, training=self.training)
        r = x; x = self.ffs[i](self.scales[2*i+1](x)); return r+F.dropout(x, p=self.rd, training=self.training)


class DreaMSBackbone(nn.Module):
    """Input spec (B,N,2): [m/z, rel. intensity], with the precursor token at index 0 and zero padding. Output (B,1024)."""
    def __init__(self, n_freq=5997, n_frozen=4):
        super().__init__(); self.n_frozen = n_frozen
        self.fourier_enc = Fourier(n_freq); self.ff_fourier = FF(2*n_freq, 980, 512, 5); self.ff_peak = FF(2, 44, 44, 1)
        self.transformer_encoder = Encoder()

    def load_backbone(self, state):
        own = self.state_dict(); missing = [k for k in own if k not in state]; assert not missing, missing[:5]
        for k in own:
            assert tuple(own[k].shape) == tuple(state[k].shape), (k, own[k].shape, state[k].shape)
        self.load_state_dict({k: state[k] for k in own}, strict=True)
        for name, p in self.named_parameters():   # freeze: Fourier/ff_fourier/ff_peak + layers < n_frozen (+ their scales)
            p.requires_grad = self._trainable(name)

    def _trainable(self, name):
        if not name.startswith('transformer_encoder.'):
            return False
        part, idx = name.split('.')[1], int(name.split('.')[2])
        layer = idx//2 if part == 'scales' else idx
        return layer >= self.n_frozen   # the final scale (index 2n) belongs to the top and is trainable

    def stem(self, spec):
        pad = spec[:, :, 0] == 0
        f = self.ff_fourier(self.fourier_enc(spec[..., [0]]))
        x = torch.cat([self.ff_peak(spec/torch.tensor([MAX_MZ, 1.], device=spec.device, dtype=spec.dtype)), f], dim=-1)
        s = f.float().sum(-1); bias = (s.unsqueeze(2)-s.unsqueeze(1)).unsqueeze(1)   # == graphormer_dists.sum(-1), no key masking (as original)
        return F.dropout(x, p=self.transformer_encoder.rd, training=self.training), bias, pad

    def forward(self, spec, return_tokens=False):
        enc = self.transformer_encoder
        with torch.no_grad():   # frozen part: no activations kept for the backward pass
            x, bias, pad = self.stem(spec)
            for i in range(self.n_frozen):
                x = enc.layer(i, x, bias, pad)
        x = x.detach()
        for i in range(self.n_frozen, enc.n):
            x = enc.layer(i, x, bias, pad)
        x = enc.scales[-1](x)
        return x if return_tokens else x[:, 0]


def reference_layer_original(enc, i, x, pad, f):
    """The original DreaMS maths for one layer: explicit 4-D Graphormer tensor, einsum attention, masked_fill. Used only in the parity test."""
    att = enc.atts[i]; B, N, d = x.shape; hd = d//att.h
    r = x; y = enc.scales[2*i](x); q, k, v = F.linear(y, att.weights[:3*d]).chunk(3, dim=-1)
    q, k, v = (t.reshape(B, N, att.h, hd).transpose(1, 2) for t in (q, k, v))
    w = torch.einsum('bhnd,bhdm->bhnm', q, k.transpose(-2, -1))*hd**-.5
    g = (f.unsqueeze(2)-f.unsqueeze(1)).sum(-1).unsqueeze(1); w = w+g
    w = w.masked_fill(pad.unsqueeze(1).unsqueeze(-1), -1e9)
    w = F.softmax(w, dim=-1); o = torch.bmm(w.reshape(-1, N, N), v.reshape(B*att.h, -1, hd)).reshape(B, att.h, N, hd).transpose(1, 2).reshape(B, N, -1)
    x = r+F.linear(o, att.weights[3*d:]); r = x; return r+enc.ffs[i](enc.scales[2*i+1](x))
