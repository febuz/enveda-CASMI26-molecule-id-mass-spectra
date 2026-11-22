"""Weighted spectral entropy similarity (Li et al., Nat. Methods 2021), numpy only.

sim = sum over matched peak pairs of [(a+b)log2(a+b) - a log2 a - b log2 b] / 2,
with each spectrum normalized to sum 1 and entropy-weighted when S < 3.
Peaks: below precursor-1.6, >= 1% of max, top 64, match tol max(0.01 Da, 10 ppm).
"""
import numpy as np


def prepare(m, v, precursor, top=64):
    m = np.asarray(m, float); v = np.asarray(v, float)
    ok = np.isfinite(m) & np.isfinite(v) & (m > 0) & (v > 0) & (m < float(precursor)-1.6)
    m, v = m[ok], v[ok]
    if len(v):
        ok = v >= .01*v.max(); m, v = m[ok], v[ok]
    if len(v) > top:
        ix = np.argpartition(v, -top)[-top:]; m, v = m[ix], v[ix]
    if not len(v):
        return np.zeros(0, np.float32), np.zeros(0, np.float32)
    o = np.argsort(m); m, v = m[o], v[o]/v.sum()
    s = float(-(v*np.log(v)).sum())
    if s < 3:
        v = v**(.25+.25*s); v = v/v.sum()
    return m.astype(np.float32), v.astype(np.float32)


def similarity(ma, va, mb, vb):
    if not len(ma) or not len(mb):
        return 0.
    ma = ma.astype(np.float64); mb = mb.astype(np.float64)
    j = np.searchsorted(mb, ma); lo = np.clip(j-1, 0, len(mb)-1); hi = np.clip(j, 0, len(mb)-1)
    dlo = np.abs(ma-mb[lo]); dhi = np.abs(ma-mb[hi])
    nn = np.where(dlo <= dhi, lo, hi); d = np.minimum(dlo, dhi)
    ok = d <= np.maximum(.01, ma*10e-6)
    if not ok.any():
        return 0.
    ia = np.flatnonzero(ok); ib = nn[ok]; dd = d[ok]
    order = np.argsort(dd, kind='stable'); ia, ib = ia[order], ib[order]
    _, first = np.unique(ib, return_index=True); ia, ib = ia[first], ib[first]   # one partner per b peak, closest first
    a = va[ia].astype(np.float64); b = vb[ib].astype(np.float64); s = a+b
    return float(np.clip(((s*np.log2(s)) - a*np.log2(a) - b*np.log2(b)).sum()/2, 0., 1.))
