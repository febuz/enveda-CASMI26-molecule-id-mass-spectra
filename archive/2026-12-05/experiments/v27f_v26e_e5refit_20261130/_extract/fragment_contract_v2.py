"""Fragment evidence v2: 1- and 2-bond cuts (incl. ring bonds), linear intensity,
0.005 Da tolerance, H shifts -2..+3. Recipe from forum topic 743254 (isomer panel
+0.065 MRR). The frozen v1 contract (fragment_contract.py) is left untouched.
"""
from functools import lru_cache
from itertools import combinations
import numpy as np
from rdkit import Chem
from numeric_contract import adduct, ELECTRON

NAMES_V2 = ['v2_int1', 'v2_int12w', 'v2_peak12w', 'v2_top10w', 'v2_loghyp', 'v2_precision', 'v2_loss', 'v2_parsimony']
PT = Chem.GetPeriodicTable(); H = PT.GetMostCommonIsotopeMass('H')
LOSSES = [{'H': 2, 'O': 1}, {'C': 1, 'O': 1}, {'C': 1, 'O': 2}, {'N': 1, 'H': 3}, {'C': 1, 'H': 2, 'O': 1},
          {'C': 1, 'H': 4, 'O': 1}, {'C': 6, 'H': 10, 'O': 5}, {'S': 1, 'O': 3}, {'H': 3, 'P': 1, 'O': 4}]
TWO_CUT_WEIGHT = .6
MAX_PAIRS = 400


def _components(n, adj, removed):
    seen = {0}; todo = [0]
    while todo:
        i = todo.pop()
        for j, b in adj[i]:
            if b in removed or j in seen:
                continue
            seen.add(j); todo.append(j)
    return seen


@lru_cache(maxsize=40000)
def hypotheses_v2(smiles):
    empty = (np.array([]), np.array([]), np.array([]))
    m = Chem.MolFromSmiles(smiles)
    if m is None or m.GetNumAtoms() < 2 or len(Chem.GetMolFrags(m)) != 1:
        return empty
    n = m.GetNumAtoms(); adj = [[] for _ in range(n)]; counts = {}; atom_mass = []
    for a in m.GetAtoms():
        s = a.GetSymbol(); counts[s] = counts.get(s, 0)+1; counts['H'] = counts.get('H', 0)+a.GetTotalNumHs()
        iso = a.GetIsotope()
        am = PT.GetMassForIsotope(a.GetAtomicNum(), iso) if iso else PT.GetMostCommonIsotopeMass(a.GetAtomicNum())
        atom_mass.append(am+a.GetTotalNumHs()*H)
    for b in m.GetBonds():
        i, j = b.GetBeginAtomIdx(), b.GetEndAtomIdx(); adj[i].append((j, b.GetIdx())); adj[j].append((i, b.GetIdx()))
    total = sum(atom_mass)

    def split(removed):
        side = _components(n, adj, removed)
        if len(side) == n:
            return []
        a = sum(atom_mass[i] for i in side)
        return [x for x in (a, total-a) if x > 12]

    one = []
    for b in m.GetBonds():
        if not b.IsInRing() and b.GetBondType() == Chem.BondType.SINGLE:
            one += split({b.GetIdx()})
    pairs = set()
    for ring in m.GetRingInfo().BondRings():
        for x, y in combinations(ring, 2):
            pairs.add((min(x, y), max(x, y)))
            if len(pairs) >= MAX_PAIRS:
                break
    two = []
    for x, y in sorted(pairs)[:MAX_PAIRS]:
        two += split({x, y})
    loss = [sum(PT.GetMostCommonIsotopeMass(e)*c for e, c in comp.items()) for comp in LOSSES
            if all(counts.get(e, 0) >= c for e, c in comp.items())]
    return np.unique(np.round(one, 6)), np.unique(np.round(two, 6)), np.asarray(loss)


def _matches(observed, predicted):
    if not len(observed) or not len(predicted):
        return np.zeros(len(observed), bool)
    p = np.sort(predicted); j = np.searchsorted(p, observed)
    lo = np.clip(j-1, 0, len(p)-1); hi = np.clip(j, 0, len(p)-1)
    err = np.minimum(np.abs(observed-p[lo]), np.abs(observed-p[hi]))
    return err <= np.maximum(.005, np.abs(observed)*10e-6)


def _clean_linear(m, v, precursor, n=128):
    m = np.asarray(m, float); v = np.asarray(v, float)
    ok = np.isfinite(m) & np.isfinite(v) & (m > 0) & (v > 0) & (m < precursor-1)
    m, v = m[ok], v[ok]
    if len(v):
        ok = v >= v.max()*.005; m, v = m[ok], v[ok]
    if len(v) > n:
        ix = np.argpartition(v, -n)[-n:]; m, v = m[ix], v[ix]
    o = np.argsort(m); return m[o], v[o]


def _ions(frags, delta, z):
    if not len(frags):
        return np.array([])
    ks = np.arange(-2, 4) if z > 0 else np.arange(-3, 3)
    ions = (frags[:, None]+ks[None, :]*H-z*ELECTRON).ravel()
    return np.unique(np.r_[ions, frags+delta-z*ELECTRON])


def score_v2(smiles, spectra):
    one, two, losses = hypotheses_v2(smiles); rows = []
    for q in spectra:
        p = float(q['precursor_mz']); peaks, inten = _clean_linear(q['ms2_mzs'], q['ms2_normalized_intensities'], p)
        parsed = adduct(q['adduct'])
        if not parsed or abs(parsed[2]) != 1 or not len(peaks):
            continue
        _, delta, z = parsed
        i1 = _ions(one, delta, z); i2 = _ions(two, delta, z)
        i1 = i1[(i1 > 0) & (i1 < p-1)]; i2 = i2[(i2 > 0) & (i2 < p-1)]
        h1 = _matches(peaks, i1); h2 = _matches(peaks, i2) & ~h1
        tot = max(float(inten.sum()), 1e-12); w = h1+TWO_CUT_WEIGHT*h2
        top = np.argsort(-inten, kind='stable')[:10]
        lh = _matches(p-peaks, losses) if len(losses) else np.zeros(len(peaks), bool)
        explained = h1 | h2
        rows.append([float(inten[h1].sum())/tot, float((inten*w).sum())/tot, float(w.mean()), float(w[top].mean()),
                     np.log1p(len(i1)+len(i2)), float(explained.sum())/max(len(i1)+len(i2), 1),
                     float(inten[lh].sum())/tot, float(inten[h1].sum())/max(float(inten[explained].sum()), 1e-12)])
    if not rows:
        return np.zeros(len(NAMES_V2), np.float32)
    return np.mean(rows, axis=0).astype(np.float32)


def fragment_chunk_v2(payload):
    strings, spectra = payload
    return np.stack([score_v2(s, spectra) for s in strings]).astype(np.float32)
