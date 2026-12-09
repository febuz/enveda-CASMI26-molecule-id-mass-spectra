"""Parity test for the cap-0385 L2 PubChem prefilter (Claude, 09-12-2026), node2.

Executes the patched helper text of l2pc_patch (l2pc_setup / l2pc_scores and the fast-fingerprint loop body) on a fold-0
kit bundle and compares its window scores with the kit inference.Scorer on the same fast fingerprints (the E1b path).
Pass: per query max |diff| <= 1e-3 and identical top-25 order. Usage: python3 test_l2pc_parity.py OUT_JSON [N_QUERIES]
"""
import json, sys, time, types
from pathlib import Path
import numpy as np
import polars as pl
from rdkit import Chem
from rdkit.Chem import rdFingerprintGenerator
import l2pc_patch as P

OUT, NQ = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 8
TB = '/media/knight2/claude-data/knight1/trackb_20261207'; BUNDLE = f'{TB}/cv5/fold0/tims/bundle'
E1 = '/media/knight2/claude-data/knight1/cap0385_20261209/e1b_fold0_n150_fast.parquet'
TRAIN = '/home/knight2/casmi26/data/train.parquet'; PPM = 10.0
t0 = time.monotonic()
keys = pl.read_parquet(E1)['key'].to_list()
spec = (pl.scan_parquet(TRAIN).filter((pl.col('instrument_type') == 'timsTOF') & pl.col('inchikey14').is_in(keys))
        .select('inchikey14', 'ms2_mzs', 'ms2_normalized_intensities', 'precursor_mz', 'adduct', 'ionization_mode', 'collision_energy_ev').collect())
pick, seen = [], set()   # spread over adducts, aliases first
for k in sorted(set(spec['inchikey14'].to_list()), key=lambda k: (not spec.filter(pl.col('inchikey14') == k)['adduct'].is_in(['[M+CH2O2-H]-', '[M-H2O+H]+']).any(), k)):
    ad = tuple(sorted(set(spec.filter(pl.col('inchikey14') == k)['adduct'].to_list())))
    if ad not in seen or len(pick) < NQ // 2:
        pick.append(k); seen.add(ad)
    if len(pick) >= NQ:
        break
test = spec.filter(pl.col('inchikey14').is_in(pick)).rename({'inchikey14': 'molecule_id'})
tp = Path(OUT).with_suffix('.test.parquet'); test.write_parquet(tp)
mols = pl.read_parquet(f'{TB}/cv5/fold0/work/molecules.parquet', columns=['key', 'mass'])
logs = []
def log(**kw):
    logs.append(kw); print(json.dumps(kw), flush=True)
a = types.SimpleNamespace(pubchem_l2_bundle=Path(BUNDLE), test=tp, pubchem_layer=Path('x'), pubchem_k=150, pubchem_k2=300)
code = 'def _mk(a, log):\n' + P.HELPERS_NEW + '    def _set(v):\n        nonlocal L2PC\n        L2PC = v\n    return l2pc_setup, l2pc_scores, _set\n'
g = dict(Path=Path, json=json, sys=sys, np=np, pl=pl, time=time); exec(compile(code, 'l2pc_helpers', 'exec'), g)
setup, scores, setv = g['_mk'](a, log); L2PC = setup(); setv(L2PC)
gen = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=4096, includeChirality=False)
sys.path.insert(0, BUNDLE)
from inference import Scorer  # noqa: E402
ks = Scorer(BUNDLE, checkpoint='final_model.pt', device=L2PC['dev'])
rows = []
for k in pick:
    m = float(mols.filter(pl.col('key') == k)['mass'][0]); tol = max(0.003, m * PPM * 1e-6); b = int(m // 50) * 50
    d = pl.read_parquet(f'/mnt/pmem1/casmi26/data/pubchem_own/out/pubchem_own_{b:04d}.parquet', columns=['smiles', 'mono_mass']).sort('mono_mass')
    mm_ = d['mono_mass'].to_numpy(); w = d.slice(int(np.searchsorted(mm_, m - tol)), int(np.searchsorted(mm_, m + tol, side='right') - np.searchsorted(mm_, m - tol))).head(4000)
    smi = w['smiles'].to_list(); l2fp = np.zeros((len(smi), L2PC['B']), np.uint8); bad = []
    for i, s in enumerate(smi):   # loop body as patched (PCGEN bits first, then stereo removed, then the L2 fingerprint)
        mm = Chem.MolFromSmiles(s)
        if mm is not None:
            _ = list(gen.GetFingerprint(mm).GetOnBits()); Chem.RemoveStereochemistry(mm); l2fp[i] = L2PC['gen'].GetFingerprintAsNumPy(mm)
        else:
            bad.append(i)
    ours = scores(k, l2fp); ours[bad] = -1e30
    for i, s in enumerate(smi):
        ks.cache[s] = None if i in bad else l2fp[i].astype(np.float32)
    sp = [dict(mzs=r['ms2_mzs'], intensities=r['ms2_normalized_intensities'], precursor_mz=r['precursor_mz'], adduct=r['adduct'],
               ionization_mode=r['ionization_mode'], collision_energy=r['collision_energy_ev']) for r in test.filter(pl.col('molecule_id') == k).iter_rows(named=True)]
    kit = np.asarray(ks.score_candidates(sp, smi), np.float64); ok = np.isfinite(kit) & (ours > -1e29)
    diff = float(np.max(np.abs(ours[ok] - kit[ok]))) if ok.any() else None
    o1, o2 = np.argsort(-np.where(ok, ours, -np.inf))[:25], np.argsort(-np.where(ok, kit, -np.inf))[:25]
    rows.append(dict(key=k, adducts=sorted(set(r['adduct'] for r in sp)), n=len(smi), unparsable=len(bad), max_abs_diff=diff,
                     top25_identical=bool((o1 == o2).all()), top300_overlap=len(set(np.argsort(-ours)[:300]) & set(np.argsort(-np.where(ok, kit, -np.inf))[:300]))))
    print(json.dumps(rows[-1]), flush=True)
res = dict(bundle=BUNDLE, queries=len(rows), passed=all(r['max_abs_diff'] is not None and r['max_abs_diff'] <= 1e-3 and r['top25_identical'] for r in rows),
           rows=rows, setup=[x for x in logs if x.get('stage') == 'pubchem_l2_setup'], seconds=round(time.monotonic() - t0, 1))
Path(OUT).write_text(json.dumps(res, indent=1)); print(json.dumps({k: res[k] for k in ('queries', 'passed', 'seconds')}))
