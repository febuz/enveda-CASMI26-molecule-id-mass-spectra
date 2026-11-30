"""Candidate-conditioned repetition evidence from observed MS/MS peaks.

This is a narrow, non-physical ablation: count distinct eligible single-bond
cuts of a candidate that imply the same fragment neutral mass, then ask whether
the query contains that mass.  It does not simulate a collision cascade or use
Mandelbrot/fractal claims.  Scores are normalized within each spectrum.
"""
from functools import lru_cache
import numpy as np
from rdkit import Chem
from numeric_contract import adduct, ELECTRON

NAMES_V3 = ["rep_weighted_evidence", "rep_hit_fraction", "rep_support_mean",
            "rep_unique_coverage", "rep_supported_molecule_fraction"]
PT = Chem.GetPeriodicTable()
H = PT.GetMostCommonIsotopeMass("H")


@lru_cache(maxsize=40000)
def repeated_cut_masses(smiles):
    """Return (unique neutral fragment masses, number of distinct cuts per mass, ncuts)."""
    mol = Chem.MolFromSmiles(smiles)
    empty = (np.zeros(0, np.float64), np.zeros(0, np.int32), 0)
    if mol is None or mol.GetNumAtoms() < 2 or len(Chem.GetMolFrags(mol)) != 1:
        return empty
    n = mol.GetNumAtoms(); adj = [[] for _ in range(n)]; atom_mass = []
    for atom in mol.GetAtoms():
        isotope = atom.GetIsotope()
        mass = PT.GetMassForIsotope(atom.GetAtomicNum(), isotope) if isotope else PT.GetMostCommonIsotopeMass(atom.GetAtomicNum())
        atom_mass.append(mass + atom.GetTotalNumHs() * H)
    for bond in mol.GetBonds():
        i, j = bond.GetBeginAtomIdx(), bond.GetEndAtomIdx()
        adj[i].append((j, bond.GetIdx())); adj[j].append((i, bond.GetIdx()))
    contributions = {}
    ncuts = 0
    for bond in mol.GetBonds():
        if bond.IsInRing() or bond.GetBondType() != Chem.BondType.SINGLE:
            continue
        ncuts += 1
        left = bond.GetBeginAtomIdx(); blocked = bond.GetIdx(); seen = {left}; todo = [left]
        while todo:
            i = todo.pop()
            for j, bi in adj[i]:
                if bi == blocked or j in seen:
                    continue
                seen.add(j); todo.append(j)
        if len(seen) == n:
            continue
        for side in (seen, set(range(n)) - seen):
            mass = sum(atom_mass[i] for i in side)
            if mass > 12.0:
                key = round(mass, 6)
                contributions[key] = contributions.get(key, 0) + 1
    if not contributions:
        return empty
    masses = np.asarray(sorted(contributions), np.float64)
    counts = np.asarray([contributions[x] for x in masses], np.int32)
    return masses, counts, ncuts


def _peak_support(peaks, predicted_masses, multiplicity):
    if not len(peaks) or not len(predicted_masses):
        return np.zeros(len(peaks), np.int32)
    order = np.argsort(predicted_masses, kind="stable")
    pm = predicted_masses[order]; mult = multiplicity[order]
    ix = np.searchsorted(pm, peaks)
    lo = np.clip(ix - 1, 0, len(pm) - 1); hi = np.clip(ix, 0, len(pm) - 1)
    elo = np.abs(peaks - pm[lo]); ehi = np.abs(peaks - pm[hi])
    tol = np.maximum(0.005, np.abs(peaks) * 10e-6)
    a = np.where(elo <= tol, mult[lo], 0); b = np.where(ehi <= tol, mult[hi], 0)
    return np.maximum(a, b).astype(np.int32)


def score_v3(smiles, spectra):
    masses, mult, ncuts = repeated_cut_masses(smiles)
    if not len(masses):
        return np.zeros(len(NAMES_V3), np.float32)
    rows = []
    for q in spectra:
        mz = np.asarray(q.get("ms2_mzs") or [], np.float64)
        inten = np.asarray(q.get("ms2_normalized_intensities") or [], np.float64)
        p = float(q.get("precursor_mz") or 0.0)
        ok = np.isfinite(mz) & np.isfinite(inten) & (mz > 0) & (inten > 0) & (mz < p - 1.0)
        mz, inten = mz[ok], inten[ok]
        if not len(mz):
            continue
        top = float(inten.max()); keep = inten >= top * 0.005
        mz, inten = mz[keep], inten[keep]
        if len(inten) > 128:
            ix = np.argpartition(inten, -128)[-128:]; mz, inten = mz[ix], inten[ix]
        parsed = adduct(q.get("adduct", ""))
        if not parsed or abs(parsed[2]) != 1:
            continue
        _, delta, z = parsed
        # Alternate hydrogen transfer is included as a compatibility hypothesis;
        # the maximum support across shifts prevents counting one cut three times.
        variants = [masses - z * ELECTRON, masses + z * (H - ELECTRON), masses + delta - z * ELECTRON]
        supports = np.stack([_peak_support(mz, x, mult) for x in variants]).max(axis=0)
        weights = inten / max(float(inten.sum()), 1e-12)
        hit = supports > 0
        repeated = supports >= 2
        weighted = np.log1p(supports.astype(np.float64)) / np.log1p(max(ncuts, 1))
        rows.append([float(np.dot(weights, weighted)),
                     float(np.dot(weights, repeated.astype(np.float64))),
                     float(np.dot(weights, supports.astype(np.float64))),
                     float(np.dot(weights, hit.astype(np.float64))),
                     float(repeated.mean()) if len(repeated) else 0.0])
    if not rows:
        return np.zeros(len(NAMES_V3), np.float32)
    return np.mean(rows, axis=0).astype(np.float32)


def fragment_chunk_v3(payload):
    strings, spectra = payload
    return np.stack([score_v3(s, spectra) for s in strings]).astype(np.float32)


def sample_checks():
    masses, counts, ncuts = repeated_cut_masses("CCOCC")
    assert ncuts == 4 and len(masses) > 0 and len(counts) == len(masses)
    # Symmetry creates multiple distinct cuts with the same neutral composition.
    masses2, counts2, _ = repeated_cut_masses("CC(C)C")
    assert counts2.max() >= 2
    q = {"ms2_mzs": [31.01839], "ms2_normalized_intensities": [1.0],
         "precursor_mz": 75.0804, "adduct": "[M+H]+"}
    x = score_v3("CCOCC", [q]); y = score_v3("CCOCC", [q])
    assert x.shape == (len(NAMES_V3),) and np.isfinite(x).all() and np.array_equal(x, y)
    assert np.all(score_v3("invalid", [q]) == 0)
    assert np.all(score_v3("CCOCC", []) == 0)
    return {"symmetric_cut_multiplicity": int(counts2.max()), "repeat_feature_count": len(NAMES_V3),
            "deterministic_and_invalid_guards": True}
