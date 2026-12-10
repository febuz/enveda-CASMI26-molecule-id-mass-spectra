#!/usr/bin/env python3
"""Does catalog-fp-20261207 (9.02M vt0-derived single-step derivatives) bring the truth into the pool? (Claude, 10-12)

For each old case (casusbewijs schema): truth metric key (selection.key), truth neutral exact mass; catalogue rows within
±10 ppm (the PubChem/catalogue window); their metric keys (RDKit 2026.03.3: RemoveStereochemistry -> canonical tautomer ->
InChIKey[:14], the metric's order). Reports coverage split by pool presence (reference_in_e0) and class, and the number of
extra candidates per window (dilution). Labels are used only to locate the truth. No pandas.

Usage: catalog_coverage.py --catalog catalog_subset.parquet --evidence A.json.gz [--evidence B.json.gz] --out result.json [--workers 32]
"""
import argparse, gzip, json
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import polars as pl


def _mk(smiles):
    from rdkit import Chem, RDLogger
    from rdkit.Chem.MolStandardize import rdMolStandardize
    RDLogger.DisableLog('rdApp.*'); te = rdMolStandardize.TautomerEnumerator(); out = []
    for s in smiles:
        try:
            m = Chem.MolFromSmiles(s)
            if m is None:
                out.append(None); continue
            Chem.RemoveStereochemistry(m); m = te.Canonicalize(m); out.append(Chem.MolToInchiKey(m)[:14] or None)
        except Exception:
            out.append(None)
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--catalog', type=Path, required=True); ap.add_argument('--evidence', type=Path, action='append', required=True)
    ap.add_argument('--out', type=Path, required=True); ap.add_argument('--workers', type=int, default=32); ap.add_argument('--ppm', type=float, default=10.0); a = ap.parse_args()
    recs = []
    for p in a.evidence:
        recs += json.load(gzip.open(p))['records']
    cat = pl.read_parquet(a.catalog, columns=['smiles', 'exact_mass', 'pc_flag']).sort('exact_mass'); mass = cat['exact_mass'].to_numpy()
    jobs, meta = [], []
    for r in recs:
        ref = r.get('reference') or {}; M = ref.get('neutral_exact_mass')
        if not M:
            continue
        tol = M * a.ppm * 1e-6; lo, hi = np.searchsorted(mass, M - tol), np.searchsorted(mass, M + tol, side='right')
        jobs.append(cat['smiles'][int(lo):int(hi)].to_list())
        meta.append({'case': r['selection'].get('case'), 'key': r['selection']['key'], 'cls': r['selection']['cls'], 'cohort': r['selection']['cohort'],
                     'in_e0': bool((r.get('counts') or {}).get('reference_in_e0')), 'in_raw': bool((r.get('counts') or {}).get('reference_in_raw')),
                     'prepared': (r.get('counts') or {}).get('prepared'), 'e0_rank': ((r.get('stages') or {}).get('E0') or {}).get('truth_rank'), 'n_window': int(hi - lo)})
    with Pool(a.workers) as pool:
        keys = pool.map(_mk, jobs, chunksize=4)
    for m, ks in zip(meta, keys):
        m['truth_in_catalog'] = m['key'] in set(k for k in ks if k); m['n_unique_keys'] = len(set(k for k in ks if k))
    def summ(rows):
        n = len(rows); hit = sum(r['truth_in_catalog'] for r in rows); w = [r['n_window'] for r in rows]
        return {'cases': n, 'truth_in_catalog': hit, 'share': round(hit / n, 4) if n else None,
                'window_rows_median': float(np.median(w)) if w else None, 'window_rows_p90': float(np.percentile(w, 90)) if w else None,
                'extra_vs_prepared_median': float(np.median([r['n_window'] / max(r['prepared'] or 1, 1) for r in rows])) if rows else None}
    res = {'catalog_rows': cat.height, 'ppm': a.ppm, 'all': summ(meta),
           'not_in_e0_pool': summ([m for m in meta if not m['in_e0']]), 'in_e0_pool': summ([m for m in meta if m['in_e0']]),
           'by_class_not_in_pool': {c: summ([m for m in meta if not m['in_e0'] and m['cls'] == c]) for c in ('class1', 'class2', 'class3')},
           'by_class_all': {c: summ([m for m in meta if m['cls'] == c]) for c in ('class1', 'class2', 'class3')},
           'cases_newly_reachable': [m['case'] for m in meta if not m['in_e0'] and m['truth_in_catalog']]}
    a.out.write_text(json.dumps({'result': res, 'per_case': meta}, indent=1)); print(json.dumps(res, indent=1))


if __name__ == '__main__':
    main()
