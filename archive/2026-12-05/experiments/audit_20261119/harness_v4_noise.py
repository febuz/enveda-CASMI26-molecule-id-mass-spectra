"""Harness v4 NP protocol, DEV only, with noise-corrected spectral vectors (pre-registered 21-11, E1a/E1b).

The variant replaces harness_v3.spectral_matrix for library AND query vectors; numeric_contract stays frozen.
  E1a: also drop peaks above precursor + 1.5 Da.
  E1b: E1a + deisotoping (+1.00336 +- 0.01 Da of a more intense peak) + top 6 per 50 Da window.
Variant from env NOISE (E1a | E1b). HOLDOUT groups are removed before any computation.
"""
import os, sys, importlib.util
assert importlib.util.find_spec('pandas') is None
import numpy as np
from scipy import sparse
import harness_v3 as H
import harness_v4 as V4

_VF = __import__('pathlib').Path(__file__).with_name('noise_variant.txt')   # set by the Kaggle job (env may be sanitised)
VARIANT = _VF.read_text().strip() if _VF.exists() else os.environ.get('NOISE', 'E1b'); assert VARIANT in ('E1a', 'E1b'), VARIANT


def clean_peaks_noise(m, v, precursor, n=128):
    m = np.asarray(m, float); v = np.asarray(v, float)
    ok = np.isfinite(m) & np.isfinite(v) & (m > 0) & (v > 0) & (abs(m-precursor) > 1) & (m < precursor+1.5)
    m, v = m[ok], v[ok]
    if len(v):
        ok = v >= v.max()*.005; m, v = m[ok], v[ok]
    if VARIANT == 'E1b' and len(v):
        keep = np.ones(len(v), bool)
        for i in np.argsort(-v, kind='stable'):
            if keep[i]:
                keep[(np.abs(m-(m[i]+1.00336)) < .01) & (v < v[i])] = False
        m, v = m[keep], v[keep]
        w = np.floor(m/50).astype(int); keep = np.zeros(len(v), bool)
        for b in np.unique(w):
            ix = np.flatnonzero(w == b); keep[ix[np.argsort(-v[ix], kind='stable')[:6]]] = True
        m, v = m[keep], v[keep]
    if len(v) > n:
        ix = np.argpartition(v, -n)[-n:]; m, v = m[ix], v[ix]
    ix = np.argsort(m)
    return m[ix], (np.sqrt(v[ix]/max(v.max(), 1e-9)) if len(v) else v)


def spectral_matrix_noise(rows):   # identical binning to numeric_contract.spectral_matrix; only the peak cleaning differs
    ri, ci, vv, width, count = [], [], [], 16002, 0
    for i, (m, v, p) in enumerate(rows):
        m, v = clean_peaks_noise(m, v, p); count = i+1
        for ch, values, w in [(0, m, .7), (1, m+.05, .7), (2, p-m, .3)]:
            bins = np.floor(values/.1).astype(int); ok = (bins >= 0) & (bins < width)
            ri.extend([i]*int(ok.sum())); ci.extend((bins[ok]+ch*width).tolist()); vv.extend((v[ok]*np.sqrt(w)).tolist())
    mat = sparse.csr_matrix((np.asarray(vv, np.float32), (ri, ci)), shape=(count, width*3))
    norm = np.sqrt(mat.multiply(mat).sum(1)).A.ravel(); mat = sparse.diags(1/np.maximum(norm, 1e-12))@mat
    return mat.astype(np.float32).tocsr()


def build_groups_dev(a, log=lambda **k: None):
    G = V4.build_groups_np(a, log)
    G['groups'] = [g for g in G['groups'] if g['split'] == 'DEV']   # HOLDOUT is consumed: never recomputed
    log(stage='noise_variant', variant=VARIANT, dev_groups=len(G['groups']))
    return G


if __name__ == '__main__':
    H.spectral_matrix = spectral_matrix_noise
    H.PROTOCOL = build_groups_dev
    sys.exit(H.main())
