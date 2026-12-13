"""ISDB channel for dj_slag v3: cosine between the measured spectra and the predicted spectrum of each candidate (ISDB v5, CC BY 4.0, CFM-ID 4.4.7). Store: isdb_build.py."""
from pathlib import Path
import numpy as np
TOL = 0.02


class Isdb:
    def __init__(self, folder, keep=None):
        self.s = {}
        for mode in ('pos', 'neg'):
            with np.load(Path(folder)/f'isdb_{mode}.npz') as z: self.s[mode] = {k: z[k] for k in ('key', 'start', 'mz', 'v')}

    def score(self, spectra, keys):
        """spectra: (mzs, intensities, precursor m/z, positive). Returns per key the cosine, weighted over the spectra with log1p(peaks); nan without a predicted spectrum."""
        K = np.array([str(k)[:14].encode() for k in keys], 'S14'); num, den = np.zeros(len(K)), np.zeros(len(K)); at = {}
        for mode, s in self.s.items():
            i = np.minimum(np.searchsorted(s['key'], K), len(s['key'])-1); c = np.flatnonzero(s['key'][i] == K); a, b = s['start'][i[c]], s['start'][i[c]+1]; n = b-a
            ix = np.repeat(a-np.r_[0, np.cumsum(n)[:-1]], n)+np.arange(int(n.sum())) if len(c) else np.zeros(0, int); who = np.repeat(np.arange(len(c)), n); v = s['v'][ix].astype(float)
            at[mode == 'pos'] = (c, who, s['mz'][ix].astype(float), v, np.sqrt(np.bincount(who, v*v, len(c))) if len(c) else np.zeros(0))
        for m, t, p, positive in spectra:
            m, t = np.asarray(m, float), np.asarray(t, float); k = np.isfinite(m) & np.isfinite(t) & (t > 0) & (m < p-1.5); m, t = m[k], t[k]; c, who, rm, rv, norm = at[bool(positive)]
            if not len(m) or not len(c): continue
            o = np.argsort(m); m, q = m[o], np.sqrt(t[o]); q = q/np.linalg.norm(q); w = np.log1p(len(m)); j = np.searchsorted(m, rm); l, r = np.maximum(j-1, 0), np.minimum(j, len(m)-1)
            near = np.where(np.abs(m[l]-rm) <= np.abs(m[r]-rm), l, r); ok = np.abs(m[near]-rm) <= TOL; cell = who[ok]*len(m)+near[ok]; best = np.zeros(len(c)*len(m)); np.maximum.at(best, cell, rv[ok])
            num[c] += w*(best.reshape(len(c), len(m))@q)/norm; den[c] += w
        return np.divide(num, den, out=np.full(len(K), np.nan), where=den > 0)


def columns(st, x):
    """z and gap inside the list, over the covered candidates; a candidate without a predicted spectrum gets the mean. Same as step1.isdb_cols(neutral=True)."""
    z, gap = np.full(len(x), np.nan), np.full(len(x), np.nan)
    for a, b in zip(st[:-1], st[1:]):
        v = x[a:b]; k = np.isfinite(v)
        if not k.any(): continue
        sd = v[k].std(); z[a:b][k] = (v[k]-v[k].mean())/sd if sd > 1e-9 else 0.; gap[a:b][k] = v[k].max()-v[k]; z[a:b][~k] = 0.; gap[a:b][~k] = v[k].max()-v[k].mean()
    return np.c_[z, gap]
