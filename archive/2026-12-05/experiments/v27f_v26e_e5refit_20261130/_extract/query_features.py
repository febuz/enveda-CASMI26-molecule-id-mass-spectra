"""Per-query candidate features on the multi library, shared by the final notebook and the harness parity test.

Verbatim port of the harness_v3 inner loop for lib='multi' with a caller-supplied keep mask (all True at
test time = the class-1 panel situation). `raws` may be supplied (e.g. computed in batches on the GPU in
block 5); otherwise they are computed here on the CPU exactly as in harness_v3.
"""
import numpy as np
from rdkit import Chem, DataStructs
from numeric_contract import FEATURES, fp, spectral_matrix, pair_features, rrf
from fragment_contract import NAMES
from fragment_contract_v2 import NAMES_V2
import entropy_similarity as es

ENT_ROWS = 32
TAU = 0.7
EXTRA = ['dmax', 'dmargin', 'n_hit05', 'n_hit07', 'top1cnt', 'emax', 'emargin', 'n_ehit05']
PANEL_COLUMNS = FEATURES+NAMES+NAMES_V2+EXTRA+['rk', 'fusion']


def margins(x):
    n = len(x)
    if n == 0:
        return x
    o = np.argsort(-x, kind='stable'); other = np.full(n, x[o[0]])
    other[o[0]] = x[o[1]] if n > 1 else 0.
    return x-other


class LibraryContext:
    """Multi library: LT = transposed CSR spectral matrix, per-row smiles/polarity, entropy peak store."""

    def __init__(self, LT, ref_smiles, ref_pol, ent_m, ent_v, ent_off, identity_fn):
        self.LT, self.ref_smiles, self.ent_m, self.ent_v, self.ent_off = LT, ref_smiles, ent_m, ent_v, ent_off
        self.polmask = {p: ref_pol == p for p in set(ref_pol.tolist())}
        self.identity, self.keycache = identity_fn, {}

    def ref_key(self, j):
        if j not in self.keycache:
            self.keycache[j] = self.identity(self.ref_smiles[j])
        return self.keycache[j]

    def raw_scores(self, spectra):
        Q = spectral_matrix((s['ms2_mzs'], s['ms2_normalized_intensities'], s['precursor_mz']) for s in spectra)
        return [(Q[i]@self.LT).toarray().ravel() for i in range(len(spectra))]


def candidate_panel(ctx, ranker, records, cfp, spectra, mass, v1, v2, keep=None, raws=None, v3=None):
    """Returns (panel: dict[str, np.ndarray[float32]], fusion, dmax). Mutates records' analog/library like harness_v3."""
    keys = [r['key'] for r in records]; keypos = {k: i for i, k in enumerate(keys)}; nc = len(records)
    raws = ctx.raw_scores(spectra) if raws is None else raws
    keepbase = np.ones(len(ctx.ref_smiles), bool) if keep is None else keep
    qprep = [es.prepare(s['ms2_mzs'], s['ms2_normalized_intensities'], s['precursor_mz']) for s in spectra]
    analog = np.zeros(nc); library = np.zeros(nc); dmax = np.zeros(nc); n05 = np.zeros(nc); n07 = np.zeros(nc)
    top1 = np.zeros(nc); emax = np.zeros(nc); ne05 = np.zeros(nc)
    for raw, s, (qm, qv) in zip(raws, spectra, qprep):
        pm_ = ctx.polmask.get(s['ionization_mode'])
        sc = np.where(keepbase & pm_, raw, 0.) if pm_ is not None else np.zeros_like(raw); kk = min(256, len(sc))
        idx = np.argpartition(sc, -kk)[-kk:]; idx = idx[np.argsort(-sc[idx], kind='stable')]
        nb, direct, ent, seen, first, erows = [], {}, {}, set(), None, 0
        for j in idx:
            if sc[j] <= 0:
                break
            ident = ctx.ref_key(int(j))
            if not ident:
                continue
            if erows < ENT_ROWS:
                e = es.similarity(qm, qv, ctx.ent_m[ctx.ent_off[j]:ctx.ent_off[j+1]], ctx.ent_v[ctx.ent_off[j]:ctx.ent_off[j+1]]); erows += 1
                if e > ent.get(ident[0], 0.):
                    ent[ident[0]] = e
            if ident[0] in seen:
                continue
            seen.add(ident[0]); direct[ident[0]] = float(sc[j]); first = first or ident[0]
            if len(nb) < 8:
                rep = ident[1] if Chem.MolFromSmiles(ident[1]) is not None else ctx.ref_smiles[j]
                nb.append((rep, float(sc[j])**3))
        tot = sum(w for _, w in nb)
        if tot:
            for smi, w in nb:
                analog += w/tot*np.asarray(DataStructs.BulkTanimotoSimilarity(fp(smi), cfp))
        d = np.asarray([direct.get(k, 0.) for k in keys]); library += d; dmax = np.maximum(dmax, d)
        n05 += d >= .5; n07 += d >= .7
        if first in keypos:
            top1[keypos[first]] += 1
        e = np.asarray([ent.get(k, 0.) for k in keys]); emax = np.maximum(emax, e); ne05 += e >= .5
    for r, x, y in zip(records, analog/len(spectra), library/len(spectra)):
        r['analog'] = float(x); r['library'] = float(y)
    basef = pair_features(records, mass); rk = ranker.predict(np.c_[basef, v1].astype(np.float32), num_threads=2)
    fusion = .25*rrf(basef[:, 0])+.75*rrf(rk)
    panel = {c: np.asarray(basef[:, i], np.float32) for i, c in enumerate(FEATURES)}
    panel.update({c: np.asarray(v1[:, i], np.float32) for i, c in enumerate(NAMES)})
    panel.update({c: np.asarray(v2[:, i], np.float32) for i, c in enumerate(NAMES_V2)})
    if v3 is not None:   # Codex's repetition evidence (fragment_contract_v3), only when the selected ranker uses it
        from fragment_contract_v3 import NAMES_V3
        panel.update({c: np.asarray(v3[:, i], np.float32) for i, c in enumerate(NAMES_V3)})
    panel.update(dmax=dmax.astype(np.float32), dmargin=margins(dmax).astype(np.float32), n_hit05=n05.astype(np.float32),
                 n_hit07=n07.astype(np.float32), top1cnt=top1.astype(np.float32), emax=emax.astype(np.float32),
                 emargin=margins(emax).astype(np.float32), n_ehit05=ne05.astype(np.float32),
                 rk=np.asarray(rk, np.float32), fusion=np.asarray(fusion, np.float32))
    return panel, fusion, dmax
