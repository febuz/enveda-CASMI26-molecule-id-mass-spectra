"""External spectra channel of dj_slag v2: the same module builds the asset, the training features and the notebook values.
ext_analog: cosine^3-weighted Tanimoto of a candidate to its best external neighbours (same polarity); spectra of the candidate itself never count.
ext_direct: best cosine with an external spectrum of the same molecule at the same precursor mass (a fixed rule uses it, no model)."""
import json
from pathlib import Path
import numpy as np, polars as pl
from scipy import sparse
NB, KK, PPM = 16, 256, 10.


def fps(smiles):
    """Morgan r2 2048 without chirality, packed; unreadable SMILES give zeros."""
    from rdkit import Chem, RDLogger
    from rdkit.Chem import rdFingerprintGenerator as G
    RDLogger.DisableLog('rdApp.*'); g = G.GetMorganGenerator(radius=2, fpSize=2048, includeChirality=False); out = np.zeros((len(smiles), 256), np.uint8)
    for i, s in enumerate(smiles):
        m = Chem.MolFromSmiles(s) if s else None
        if m is not None: out[i] = np.packbits(g.GetFingerprintAsNumPy(m))
    return out


POP = np.array([bin(i).count('1') for i in range(256)], np.uint16)


def tanimoto(a, b):
    """a: n x 256, b: m x 256 packed -> n x m."""
    inter = POP[a[:, None, :] & b[None, :, :]].sum(2).astype(np.float32); na, nb = POP[a].sum(1)[:, None], POP[b].sum(1)[None, :]
    return inter / np.maximum(na + nb - inter, 1)


def build(parquet, out, spectral_matrix):
    d = pl.read_parquet(parquet).sort('metric_key', 'adduct', 'spectrum_id'); out = Path(out); out.mkdir(parents=True, exist_ok=True); blocks = []
    for i in range(0, d.height, 8192): b = d[i:i+8192]; blocks.append(spectral_matrix(zip(b['mzs'].to_list(), b['ints'].to_list(), b['precursor_mz'].to_list())))
    LT = sparse.vstack(blocks, format='csr').T.tocsr(); sparse.save_npz(out/'ext_LT.npz', LT, compressed=True)
    u = d.unique('metric_key', keep='first', maintain_order=True); ix = {k: i for i, k in enumerate(u['metric_key'].to_list())}
    np.savez_compressed(out/'ext_refs.npz', mol=np.array([ix[k] for k in d['metric_key'].to_list()], np.int32), pos=(d['ion_mode'].str.to_uppercase().str.starts_with('P')).to_numpy(), prec=d['precursor_mz'].to_numpy().astype(np.float64), key=np.array(u['metric_key'].to_list(), 'U14'), fp=fps(u['smiles'].to_list()))
    return d.height, u.height, int(LT.nnz)


class Ext:
    def __init__(self, folder, spectral_matrix):
        f = Path(folder); self.LT = sparse.load_npz(f/'ext_LT.npz').tocsr(); z = np.load(f/'ext_refs.npz'); self.mol, self.pos, self.prec, self.key, self.fp = (z[k] for k in ('mol', 'pos', 'prec', 'key', 'fp')); self.sm = spectral_matrix; self.ix = {k: i for i, k in enumerate(self.key.tolist())}

    def score(self, spectra, keys, cfp):
        """spectra: list of (mz, intensity, precursor, is_positive) of one molecule. Returns ext_analog, ext_direct, best cosine of a molecule outside the list at the same precursor."""
        n = len(keys); an, di, outside = np.zeros(n), np.zeros(n), 0.
        own = np.array([self.ix.get(k, -1) for k in keys]); Q = self.sm((m, v, p) for m, v, p, _ in spectra); used = 0
        for i, (_, _, p, positive) in enumerate(spectra):
            r = (Q[i] @ self.LT).tocoo(); k = self.pos[r.col] == positive; col, val = r.col[k], r.data[k]
            if not len(col): continue
            near = np.abs(self.prec[col] - p) <= PPM*1e-6*p
            for c, v in zip(self.mol[col[near]].tolist(), val[near].tolist()):
                hit = np.flatnonzero(own == c)
                if len(hit): di[hit] = np.maximum(di[hit], v)
                else: outside = max(outside, float(v))
            o = np.argsort(-val, kind='stable')[:KK]; seen, mols, w = set(), [], []
            for j in o.tolist():
                c = int(self.mol[col[j]])
                if c not in seen: seen.add(c); mols.append(c); w.append(float(val[j])**3)
                if len(mols) == NB: break
            T = tanimoto(cfp, self.fp[mols]); W = np.where(own[:, None] == np.array(mols)[None, :], 0., np.array(w)[None, :]); an += (W*T).sum(1)/np.maximum(W.sum(1), 1e-12); used += 1
        return an/max(used, 1), di, outside


    def direct(self, spectra, keys):
        """Only the direct hit: the same numbers as score() without the neighbour part."""
        own = np.array([self.ix.get(k, -1) for k in keys]); di, outside = np.zeros(len(keys)), 0.; Q = self.sm((m, v, p) for m, v, p, _ in spectra)
        for i, (_, _, p, positive) in enumerate(spectra):
            near = np.flatnonzero((self.pos == positive) & (np.abs(self.prec - p) <= PPM*1e-6*p))
            if not len(near): continue
            r = (Q[i] @ self.LT).tocsr(); r.sort_indices(); j = np.searchsorted(r.indices, near); ok = (j < len(r.indices)); ok[ok] = r.indices[j[ok]] == near[ok]
            for c, v in zip(self.mol[near[ok]].tolist(), r.data[j[ok]].tolist()):
                hit = np.flatnonzero(own == c)
                if len(hit): di[hit] = np.maximum(di[hit], v)
                else: outside = max(outside, float(v))
        return di, outside
