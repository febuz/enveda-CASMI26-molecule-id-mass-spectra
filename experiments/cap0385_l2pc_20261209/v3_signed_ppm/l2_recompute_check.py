"""Recompute the notebook's Stage-8b l2tims_score independently (kit Scorer + deploy checkpoint) for a sample of visible molecules.
Usage: python3 l2_recompute_check.py OUTDIR N_MOL OUT_JSON"""
import json, shutil, sys, tempfile
from pathlib import Path
import numpy as np
import polars as pl
O, NM, OUT = Path(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
DS = Path('/media/knight2/claude-data/knight1/trackb_20261207/datasets/tb-scorer-l2tims')
KIT = Path('/media/knight2/claude-data/knight1/trackb_20261207/cv5/fold0/tims/bundle')
TEST = '/mnt/pmem1/casmi26/research_ext/review_v39ef_20261203/competition/test.parquet'
d = pl.read_parquet(O/'e5_dump.parquet', columns=['molecule_id', 'cand_key', 'output_smiles']).rename({'output_smiles': 'canonical_isomeric_smiles'})
l2 = pl.read_parquet(O/'l2tims_score.parquet')
res = dict(e5_rows=d.height, l2_rows=l2.height)
same = d.height == l2.height and (d['molecule_id'] == l2['molecule_id']).all() and (d['cand_key'] == l2['cand_key']).all()
res['rows_aligned_with_e5_dump'] = bool(same)
assert same, res
d = d.with_columns(l2['l2tims_score'])
tmp = Path(tempfile.mkdtemp(prefix='kitdeploy_'))
for a, b in [('tb_model.py', 'model.py'), ('tb_features.py', 'features.py'), ('tb_config.json', 'config.json'), ('tb_scorer.pt', 'final_model.pt')]:
    shutil.copy(DS/a, tmp/b)
shutil.copy(KIT/'inference.py', tmp/'inference.py')
sys.path.insert(0, str(tmp))
from inference import Scorer  # noqa: E402
sc = Scorer(str(tmp), checkpoint='final_model.pt', device='cuda')
test = pl.read_parquet(TEST)
mids = sorted(set(d['molecule_id'].to_list()))
rng = np.random.default_rng(20261209); pick = list(rng.choice(mids, size=min(NM, len(mids)), replace=False))
rows = []
for m in pick:
    g = d.filter(pl.col('molecule_id') == m); smi = g['canonical_isomeric_smiles'].to_list()
    sp = [dict(mzs=r['ms2_mzs'], intensities=r['ms2_normalized_intensities'], precursor_mz=r['precursor_mz'], adduct=r['adduct'],
               ionization_mode=r['ionization_mode'], collision_energy=r['collision_energy_ev']) for r in test.filter(pl.col('molecule_id') == m).iter_rows(named=True)]
    kit = np.asarray(sc.score_candidates(sp, smi), np.float64); nb = g['l2tims_score'].to_numpy().astype(np.float64)
    ok = np.isfinite(kit) & np.isfinite(nb)
    rows.append(dict(molecule_id=m, n=len(smi), n_spec=len(sp), finite=int(ok.sum()), max_abs_diff=float(np.max(np.abs(kit[ok] - nb[ok]))) if ok.any() else None,
                     pearson=float(np.corrcoef(kit[ok], nb[ok])[0, 1]) if ok.sum() > 2 else None,
                     argmax_same=bool(np.argmax(np.where(ok, kit, -np.inf)) == np.argmax(np.where(ok, nb, -np.inf)))))
    print(json.dumps(rows[-1]), flush=True)
res['rows'] = rows; res['all_match'] = all(r['max_abs_diff'] is not None and r['max_abs_diff'] < 1e-2 for r in rows)
Path(OUT).write_text(json.dumps(res, indent=1)); print(json.dumps({k: res[k] for k in ('e5_rows', 'l2_rows', 'rows_aligned_with_e5_dump', 'all_match')}))
