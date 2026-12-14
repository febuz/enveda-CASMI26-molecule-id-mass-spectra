#!/usr/bin/env python3
"""Run the dj_slag stage cell on real candidate dumps (set U0 shards) and compare every value with the offline frame. No labels.
   test_stage_dj.py PKG STAGE_CELL CPUS DUMP.parquet ..."""
import hashlib, json, os, shutil, sys, time
from pathlib import Path
import numpy as np, polars as pl
H = Path('/media/knight2/claude-data/knight1/experimenten_20261213/dj_slag_20261213'); K1 = Path('/media/knight2/claude-data/knight1')


def main():
    pkg, cell, ncpu, dumps = Path(sys.argv[1]), Path(sys.argv[2]), int(sys.argv[3]), [x for x in sys.argv[4:] if not x.startswith('--')]
    cand = pl.concat([pl.read_parquet(p) for p in dumps], how='diagonal_relaxed')
    if 'e5_unbiased' not in cand.columns: cand = cand.with_columns(((pl.col('_e5') - pl.col('_e5').mean().over('molecule_id')) / pl.col('_e5').std().over('molecule_id')).fill_nan(0).fill_null(0).alias('e5_unbiased'))
    u0 = pl.read_parquet(H / 'frame250_U0.parquet', columns=['molecule_id'])['molecule_id'].unique().to_list(); cand = cand.filter(pl.col('molecule_id').is_in(u0))   # open molecules only
    ids = cand['molecule_id'].unique().to_list(); test = pl.read_parquet(K1 / 'testcases15k_20261212/U/U_test.parquet').filter(pl.col('molecule_id').is_in(ids))
    class Ctx: candidates = cand; stage_timings, diagnostics = {}, {}
    work, inp = H / 'v4w/stagetest4w/work', H / 'v4w/stagetest4w/input'; shutil.rmtree(H / 'v4w/stagetest4w', ignore_errors=True); work.mkdir(parents=True); inp.mkdir()
    shutil.copytree(pkg, inp / 'casmi26-dj-slag'); shutil.copytree('/mnt/pmem1/casmi26/sim_1907/_extra/casmi26-stage10d-20261212', inp / 'casmi26-stage10d-20261212')
    for d, f in (('ultrams', K1/'casmi26_ultrams/kaggle_ultrams'), ('uhead', K1/'kaggle_input_stage_20261211/casmi26-ultrams-head-20261206'), ('extlib', H/'pub'), ('isdb', H/'v3/isdb_pub')): shutil.copytree(f, inp/d)
    sys.path.insert(0, str(H/'nbmods'))
    os.sched_setaffinity(0, set(range(96 - ncpu, 96))); os.cpu_count = lambda: ncpu
    cfg = {'stage10d_receipt_sha256': 'b9166e306f9a83dd7887d514e66d227d029a3afd607205a71dc0efa7c08824da', 'dj_slag_receipt_sha256': hashlib.sha256((pkg / 'dj_slag_receipt.json').read_bytes()).hexdigest(), 'budget_s': 3600.0, 'budget_s_per_molecule': 6.0, 'ums_budget_s': 3000.0, 'ums_budget_s_per_molecule': 5.0, 'ext_budget_s': 1200.0, 'extlib_sha256': {f: hashlib.sha256((H/'pub'/f).read_bytes()).hexdigest() for f in ('ext_LT.npz', 'ext_refs.npz')}}
    if '--noums' in sys.argv: cfg.update(ums_budget_s=0., ums_budget_s_per_molecule=0.)
    if '--isdb' in sys.argv: cfg.update(isdb_budget_s=900., isdb_sha256=json.loads((H/'v3/isdb_sha.json').read_text()))
    if '--noisdb-file' in sys.argv: cfg['isdb_budget_s'] = -1.
    if '--noext' in sys.argv: cfg['ext_budget_s'] = -1.
    g = {'__name__': 'stage', 'np': np, 'pl': pl, 'json': json, 'hashlib': hashlib, 'os': os, 'sys': sys, 'time': time, 'Path': Path, 'INPUT': inp, 'WORK': work, '_test_df': test, 'CTX': Ctx(), 'IS_RERUN': '--rerun' in sys.argv, 'CFG': {'dj_slag': cfg}}
    sys.path.insert(0, str(H/'smr')); import shared_matrix_runtime as smr; assert 'pandas' not in sys.modules; smr.install_zero_pandas_guard()   # as in cell 7 of the notebook
    exec(compile(cell.read_text(), 'stage_cell', 'exec'), g); r = g['DJ_SLAG']; assert 'pandas' not in sys.modules or '--pandas-ok' in sys.argv, 'pandas left in sys.modules: the last notebook cell would stop'; print('seconds per molecule', round(r['seconds'] / r['molecules'], 2), '-> 400:', round(r['seconds'] / r['molecules'] * 400), 's, 1000:', round(r['seconds'] / r['molecules'] * 1000), 's'); import resource; print('peak memory GB', round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6, 1))
    f = H / 'frame250j_U0.parquet'; f = f if f.exists() else H / 'frame250_U0.parquet'; p = pl.read_parquet(work / 'dj_slag_predictions.parquet'); fr = pl.read_parquet(f).filter(pl.col('molecule_id').is_in(ids)); j = p.join(fr, on=['molecule_id', 'cand_key'], how='inner', suffix='_f'); print('rows', p.height, 'frame', fr.height, 'joined', j.height)
    for x, f2 in (('ums', 'ums_U0'), ('ext_direct', 'ext_U0'), ('isdb', 'v3/isdb_U0')):
        if x in p.columns: q = p.select('molecule_id', 'cand_key', x).join(pl.read_parquet(H / f'{f2}.parquet').select('molecule_id', 'cand_key', pl.col(x).alias('off')), on=['molecule_id', 'cand_key']); print('  ', x, 'grootste verschil met de simulatie', float((q[x]-q['off']).abs().max()))
    print(json.dumps(r))
    for c in fr.columns:
        if c + '_f' in j.columns and c not in ('cand_smiles',) and fr[c].dtype.is_numeric():
            d = float((j[c].cast(pl.Float64) - j[c + '_f'].cast(pl.Float64)).abs().max() or 0); print('  differs', c, d) if d > 1e-5 else None


if __name__ == '__main__': main()
