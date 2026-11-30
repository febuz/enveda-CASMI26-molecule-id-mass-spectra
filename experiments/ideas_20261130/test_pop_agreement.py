"""Label-free test check of idea P (Claude, 30-11). For every test molecule: neutral mass (median over spectra/adducts), PubChem-layer window
(+-10 ppm and +-3 ppm), structures grouped by InChIKey14 with max pop. Locked molecules (V26e library_lock: rank 1 is a confident library
identity) act as pseudo-labels: how often is that identity the window's most popular structure, and what is its pop rank? If this matches
the Enveda-NP train proxy (pop rank 1 ~65% in the 10 ppm window), the test behaves like the Enveda domain. For non-locked molecules: is the
window's top-pop structure in our 25-list, and at which rank? Keys: our official keys are tautomer-InChIKey14; the layer has standard
InChIKey14 - both are compared (exact key match, plus our rank-1 SMILES -> standard InChIKey14). No labels. Usage (node2)."""
from __future__ import annotations
import argparse, json, sys
from pathlib import Path
import numpy as np
import polars as pl
from rdkit import Chem, RDLogger
RDLogger.DisableLog('rdApp.*')
LAYER = Path('/mnt/pmem1/casmi26/runs/r3/data/casmi26-own-pubchem/out')
DM = {'[M+H]+': 1.007276, '[M-H]-': -1.007276, '[M+Na]+': 22.989218, '[M+NH4]+': 18.033823, '[M+K]+': 38.963158, '[M+CH2O2-H]-': 44.998201,
      '[M+Cl]-': 34.969402, '[M-H2O+H]+': -17.003289, '[M]+': -0.000549}


def ik14(s):
    m = Chem.MolFromSmiles(s or '')
    return Chem.MolToInchiKey(m)[:14] if m is not None else None


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--test', type=Path, required=True); ap.add_argument('--detail', type=Path, required=True); ap.add_argument('--out', type=Path, required=True)
    a = ap.parse_args(); te = pl.read_parquet(a.test, columns=['molecule_id', 'precursor_mz', 'adduct']); det = {d['molecule_id']: d for d in (json.loads(l) for l in a.detail.open() if l.strip())}
    mass = {}
    for mid, p, ad in te.iter_rows():
        if ad in DM and p:
            mass.setdefault(str(mid), []).append(float(p)-DM[ad])
    cache = {}; recs = []
    for mid in sorted(mass, key=lambda k: np.median(mass[k])):
        m = float(np.median(mass[mid])); d = det.get(mid)
        if d is None:
            continue
        frames = []
        for lo in sorted({int((m-0.02)//50*50), int((m+0.02)//50*50)}):
            if lo not in cache:
                f = LAYER/f'pubchem_own_{lo:04d}.parquet'; cache[lo] = pl.read_parquet(f, columns=['ik14', 'mono_mass', 'pop']) if f.exists() else None
                if len(cache) > 3:
                    cache.pop(next(iter(cache)))
            if cache[lo] is not None:
                frames.append(cache[lo].filter((pl.col('mono_mass')-m).abs() <= m*10e-6))
        if not frames:
            continue
        w = pl.concat(frames).group_by('ik14').agg(pl.col('pop').max().fill_null(0.), pl.col('mono_mass').first()).sort('pop', descending=True)
        w3 = w.filter((pl.col('mono_mass')-m).abs() <= m*3e-6)
        ours = [ik14(s) for s in d['smiles']]; r1 = ours[0]
        def prank(win, k):
            if k is None or k not in set(win['ik14'].to_list()):
                return None
            p = float(win.filter(pl.col('ik14') == k)['pop'][0]); return int((win['pop'] > p).sum())+1
        top = w['ik14'][0] if w.height else None; top3 = w3['ik14'][0] if w3.height else None
        recs.append({'mid': mid, 'locked': bool(d['library_lock']), 'n_win': w.height, 'n_win3': w3.height, 'r1_in_layer': r1 in set(w['ik14'].to_list()),
                     'r1_pop_rank10': prank(w, r1), 'r1_pop_rank3': prank(w3, r1), 'r1_is_top10': r1 == top, 'r1_is_top3': r1 == top3,
                     'top10_in_list_rank': (ours.index(top)+1) if top in ours else None, 'top3_in_list_rank': (ours.index(top3)+1) if top3 in ours else None})
    R = pl.DataFrame(recs); a.out.mkdir(parents=True, exist_ok=True); R.write_parquet(a.out/'test_pop.parquet'); rep = {}
    for name, g in (('locked', R.filter(pl.col('locked'))), ('non_locked', R.filter(~pl.col('locked')))):
        L = g.filter(pl.col('r1_in_layer'))
        rep[name] = {'n': g.height, 'rank1_in_layer': round(float(g['r1_in_layer'].mean()), 3), 'window10_median': float(g['n_win'].median()), 'window3_median': float(g['n_win3'].median()),
                     'rank1_is_top_pop_10ppm': round(float(L['r1_is_top10'].mean()), 3) if L.height else None, 'rank1_is_top_pop_3ppm': round(float(L['r1_is_top3'].mean()), 3) if L.height else None,
                     'rank1_pop_mrr10_at25': round(float(L.select(pl.when(pl.col('r1_pop_rank10') <= 25).then(1/pl.col('r1_pop_rank10')).otherwise(0.)).to_series().mean()), 3) if L.height else None,
                     'top_pop10_in_our_list': round(float(g['top10_in_list_rank'].is_not_null().mean()), 3), 'top_pop10_at_our_rank1': round(float((g['top10_in_list_rank'] == 1).mean()), 3),
                     'top_pop3_in_our_list': round(float(g['top3_in_list_rank'].is_not_null().mean()), 3)}
    (a.out/'report.json').write_text(json.dumps(rep, indent=1)); print(json.dumps(rep, indent=1))


if __name__ == '__main__':
    sys.exit(main())
