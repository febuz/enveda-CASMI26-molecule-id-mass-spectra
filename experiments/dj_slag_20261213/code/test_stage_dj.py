#!/usr/bin/env python3
"""Run the dj_slag stage cell on real candidate dumps (set U0 shards) and compare every value with the offline frame. No labels.
   test_stage_dj.py PKG STAGE_CELL CPUS DUMP.parquet ..."""
import hashlib, json, os, shutil, sys, time
from pathlib import Path
import numpy as np, polars as pl
H = Path(__file__).resolve().parent; K1 = Path('/media/knight2/claude-data/knight1')


def main():
    pkg, cell, ncpu, dumps = Path(sys.argv[1]), Path(sys.argv[2]), int(sys.argv[3]), sys.argv[4:]
    cand = pl.concat([pl.read_parquet(p) for p in dumps], how='diagonal_relaxed')
    if 'e5_unbiased' not in cand.columns: cand = cand.with_columns(((pl.col('_e5') - pl.col('_e5').mean().over('molecule_id')) / pl.col('_e5').std().over('molecule_id')).fill_nan(0).fill_null(0).alias('e5_unbiased'))
    u0 = pl.read_parquet(H / 'frame250_U0.parquet', columns=['molecule_id'])['molecule_id'].unique().to_list(); cand = cand.filter(pl.col('molecule_id').is_in(u0))   # open molecules only
    ids = cand['molecule_id'].unique().to_list(); test = pl.read_parquet(K1 / 'testcases15k_20261212/U/U_test.parquet').filter(pl.col('molecule_id').is_in(ids))
    class Ctx: candidates = cand; stage_timings, diagnostics = {}, {}
    work, inp = H / 'stagetest/work', H / 'stagetest/input'; shutil.rmtree(H / 'stagetest', ignore_errors=True); work.mkdir(parents=True); inp.mkdir()
    shutil.copytree(pkg, inp / 'casmi26-dj-slag'); shutil.copytree('/mnt/pmem1/casmi26/sim_1907/_extra/casmi26-stage10d-20261212', inp / 'casmi26-stage10d-20261212')
    os.sched_setaffinity(0, set(range(96 - ncpu, 96))); os.cpu_count = lambda: ncpu
    cfg = {'stage10d_receipt_sha256': 'b9166e306f9a83dd7887d514e66d227d029a3afd607205a71dc0efa7c08824da', 'dj_slag_receipt_sha256': hashlib.sha256((pkg / 'dj_slag_receipt.json').read_bytes()).hexdigest(), 'budget_s': 3600.0, 'budget_s_per_molecule': 6.0}
    g = {'__name__': 'stage', 'np': np, 'pl': pl, 'json': json, 'hashlib': hashlib, 'os': os, 'sys': sys, 'time': time, 'Path': Path, 'INPUT': inp, 'WORK': work, '_test_df': test, 'CTX': Ctx(), 'IS_RERUN': False, 'CFG': {'dj_slag': cfg}}
    exec(compile(cell.read_text(), 'stage_cell', 'exec'), g); r = g['DJ_SLAG']; print('seconds per molecule', round(r['seconds'] / r['molecules'], 2), '-> 400:', round(r['seconds'] / r['molecules'] * 400), 's, 1000:', round(r['seconds'] / r['molecules'] * 1000), 's'); import resource; print('peak memory GB', round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6, 1))
    f = H / 'frame250j_U0.parquet'; f = f if f.exists() else H / 'frame250_U0.parquet'; p = pl.read_parquet(work / 'dj_slag_predictions.parquet'); fr = pl.read_parquet(f).filter(pl.col('molecule_id').is_in(ids)); j = p.join(fr, on=['molecule_id', 'cand_key'], how='inner', suffix='_f'); print('rows', p.height, 'frame', fr.height, 'joined', j.height)
    for c in fr.columns:
        if c + '_f' in j.columns and c not in ('cand_smiles',) and fr[c].dtype.is_numeric():
            d = float((j[c].cast(pl.Float64) - j[c + '_f'].cast(pl.Float64)).abs().max() or 0); print('  differs', c, d) if d > 1e-5 else None


if __name__ == '__main__': main()
