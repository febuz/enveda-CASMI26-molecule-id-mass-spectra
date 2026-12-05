"""Label-free potential check for two new ideas (Claude, 30-11). Reads only the competition test spectra metadata and our own V26e output.
I7  intra-test biosynthetic neighbours: for each non-locked molecule A, locked molecules B whose neutral-mass difference matches a common NP
    tailoring transform (|dm - t| <= max(3 mDa, 5 ppm)); plus the MS2 modified-cosine between A and B (shifted by dm) to see whether the
    pair is also spectrally related.
I1  scaffold clustering of the confident set: nearest-neighbour Morgan-2 Tanimoto among the 297 locked rank-1 structures versus a random
    COCONUT sample of the same size (is the test set structurally clustered?), and for non-locked A: max Tanimoto of A's V26e rank-1 to any
    locked rank-1 versus the same for its rank-2..25 candidates.
No labels; diagnostic only. Usage (node2): python3 test_neighbourhood_stats.py --test T --detail D --coconut C --out OUT"""
from __future__ import annotations
import argparse, json, sys
from pathlib import Path
import numpy as np
import polars as pl
from rdkit import Chem, DataStructs, RDLogger
from rdkit.Chem import rdFingerprintGenerator
RDLogger.DisableLog('rdApp.*')
DM = {'[M+H]+': 1.007276, '[M-H]-': -1.007276, '[M+Na]+': 22.989218, '[M+NH4]+': 18.033823, '[M+K]+': 38.963158, '[M+CH2O2-H]-': 44.998201,
      '[M+Cl]-': 34.969402, '[M-H2O+H]+': -17.003289, '[M]+': -0.000549}
T = {'hexose': 162.05282, 'deoxyhexose': 146.05791, 'pentose': 132.04226, 'glucuronide': 176.03209, 'methyl': 14.01565, 'hydroxyl': 15.99491,
     'acetyl': 42.01057, 'malonyl': 86.00039, 'H2': 2.01565, 'H2O': 18.01056, 'caffeoyl': 162.03169, 'coumaroyl': 146.03678, 'feruloyl': 176.04734,
     'galloyl': 152.01096, 'sulfate': 79.95682, 'prenyl': 68.06260, 'dihexose': 324.10564, 'hexose+deoxyhexose': 308.11073, 'O-methyl+hydroxyl': 30.01056}


def cos_shift(a, b, dm, tol=0.01):
    """modified cosine: peaks match directly or after shifting b by dm; greedy by product."""
    if not len(a[0]) or not len(b[0]):
        return 0.
    ma, ia = np.asarray(a[0], float), np.sqrt(np.asarray(a[1], float)); mb, ib = np.asarray(b[0], float), np.sqrt(np.asarray(b[1], float))
    ia, ib = ia/np.linalg.norm(ia), ib/np.linalg.norm(ib); pairs = []
    for s in (0., dm):
        d = np.abs(ma[:, None]-(mb[None, :]+s)); i, j = np.nonzero(d <= tol); pairs += [(ia[x]*ib[y], x, y) for x, y in zip(i, j)]
    used_a, used_b, sc = set(), set(), 0.
    for p, x, y in sorted(pairs, reverse=True):
        if x not in used_a and y not in used_b:
            used_a.add(x); used_b.add(y); sc += p
    return float(sc)


def main():
    ap = argparse.ArgumentParser()
    for n in ('test', 'detail', 'coconut', 'out'):
        ap.add_argument('--'+n, type=Path, required=True)
    a = ap.parse_args(); rng = np.random.default_rng(20261130)
    te = pl.read_parquet(a.test); det = [json.loads(l) for l in a.detail.open() if l.strip()]
    gen = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=2048)
    fp = lambda s: (lambda m: gen.GetFingerprint(m) if m is not None else None)(Chem.MolFromSmiles(s))
    mass, spec = {}, {}
    for mid, g in te.group_by('molecule_id'):
        mid = str(mid[0]); ms = [float(p)-DM[ad] for p, ad in zip(g['precursor_mz'], g['adduct']) if ad in DM and p]
        if ms:
            mass[mid] = float(np.median(ms))
        r = g.sort('precursor_mz').row(0, named=True); spec[mid] = (r['ms2_mzs'] or [], r['ms2_normalized_intensities'] or [])
    locked = [d for d in det if d['library_lock'] and d['molecule_id'] in mass]; free = [d for d in det if not d['library_lock'] and d['molecule_id'] in mass]
    rep = {'locked': len(locked), 'non_locked': len(free)}
    # I7
    pairs = []
    for A in free:
        ma = mass[A['molecule_id']]
        for B in locked:
            dm = ma-mass[B['molecule_id']]
            for name, t in T.items():
                for sgn in (1, -1):
                    if abs(dm-sgn*t) <= max(0.003, 5e-6*max(ma, mass[B['molecule_id']])):
                        pairs.append({'A': A['molecule_id'], 'B': B['molecule_id'], 'transform': name, 'dir': sgn, 'dm': round(dm, 5),
                                      'cos': round(cos_shift(spec[A['molecule_id']], spec[B['molecule_id']], dm), 3)})
    P = pl.DataFrame(pairs) if pairs else pl.DataFrame({'A': [], 'cos': []})
    rep['I7'] = {'non_locked_with_transform_neighbour': int(P['A'].n_unique()) if P.height else 0,
                 'with_neighbour_cos_ge_0_5': int(P.filter(pl.col('cos') >= .5)['A'].n_unique()) if P.height else 0,
                 'with_neighbour_cos_ge_0_7': int(P.filter(pl.col('cos') >= .7)['A'].n_unique()) if P.height else 0,
                 'by_transform': P.group_by('transform').agg(pl.col('A').n_unique().alias('A'), pl.col('cos').median().alias('cos_med')).sort('A', descending=True).to_dicts() if P.height else []}
    # random-pair baseline for cos: same number of random (A, B) pairs with random dm sign
    base = [cos_shift(spec[x['molecule_id']], spec[y['molecule_id']], mass[x['molecule_id']]-mass[y['molecule_id']])
            for x, y in zip(rng.choice(free, 300), rng.choice(locked, 300))]
    rep['I7']['random_pair_cos_median'] = round(float(np.median(base)), 3); rep['I7']['random_pair_cos_ge_0_5_share'] = round(float(np.mean(np.asarray(base) >= .5)), 3)
    # I1
    lf = [f for f in (fp(d['smiles'][0]) for d in locked) if f is not None]
    nn = [max(DataStructs.BulkTanimotoSimilarity(f, lf[:i]+lf[i+1:])) for i, f in enumerate(lf)]
    coco = pl.read_parquet(a.coconut, columns=['smiles'] if 'smiles' in pl.read_parquet_schema(a.coconut) else None)
    col = 'smiles' if 'smiles' in coco.columns else next(c for c in coco.columns if 'smiles' in c)
    cs = [f for f in (fp(s) for s in rng.choice(coco[col].drop_nulls().to_list(), len(lf)*2)) if f is not None][:len(lf)]
    nn_c = [max(DataStructs.BulkTanimotoSimilarity(f, cs[:i]+cs[i+1:])) for i, f in enumerate(cs)]
    r1, rest = [], []
    for A in free:
        fs = [fp(s) for s in A['smiles']]
        if fs[0] is None:
            continue
        r1.append(max(DataStructs.BulkTanimotoSimilarity(fs[0], lf)))
        rest += [max(DataStructs.BulkTanimotoSimilarity(f, lf)) for f in fs[1:] if f is not None]
    rep['I1'] = {'locked_nn_tanimoto_median': round(float(np.median(nn)), 3), 'coconut_random_nn_tanimoto_median': round(float(np.median(nn_c)), 3),
                 'locked_nn_ge_0_7_share': round(float(np.mean(np.asarray(nn) >= .7)), 3), 'coconut_nn_ge_0_7_share': round(float(np.mean(np.asarray(nn_c) >= .7)), 3),
                 'free_rank1_to_locked_max_tanimoto_median': round(float(np.median(r1)), 3), 'free_rank2_25_to_locked_max_tanimoto_median': round(float(np.median(rest)), 3)}
    a.out.mkdir(parents=True, exist_ok=True); (a.out/'report.json').write_text(json.dumps(rep, indent=1)); P.write_parquet(a.out/'pairs.parquet') if P.height else None
    print(json.dumps(rep, indent=1))


if __name__ == '__main__':
    sys.exit(main())
