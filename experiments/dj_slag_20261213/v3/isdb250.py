#!/usr/bin/env python3
"""dj_slag v3 step 1a: the ISDB cosine for the E5 top 250 of U0, V 00-08 and R3DEV -> isdb_<set>.parquet; coverage only, no score of the test sets."""
import json, sys, time, multiprocessing as mp
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np, polars as pl
H = Path(__file__).resolve().parent; OUT = H.parent; sys.path[:0] = [str(H), str(OUT)]
import isdbmod as X, ums250 as M
def job(x): return E.score(*x)
E = X.Isdb(H/'isdb_store')
if __name__ == '__main__':
    J, T = {}, time.time()
    for s in M.TEST:   # all polars work before the fork
        fr = pl.read_parquet(OUT/f'frame250_{s}.parquet', columns=['molecule_id', 'cand_key', 'label']); ids = fr['molecule_id'].to_numpy(); st = np.r_[0, np.flatnonzero(ids[1:] != ids[:-1])+1, len(ids)]; by = {}
        for m, a, b, p, io in pl.read_parquet(M.TEST[s], columns=['molecule_id', 'ms2_mzs', 'ms2_normalized_intensities', 'precursor_mz', 'ionization_mode']).filter(pl.col('molecule_id').is_in(fr['molecule_id'].unique().to_list())).iter_rows(): by.setdefault(m, []).append((a or [], b or [], float(p), str(io).lower().startswith('pos')))
        k = fr['cand_key'].to_list(); J[s] = (fr, [(by[ids[a]], k[a:b]) for a, b in zip(st[:-1], st[1:])])
    R = {}
    with ProcessPoolExecutor(24, mp_context=mp.get_context('fork')) as ex:
        for s, (_, j) in J.items(): R[s] = np.concatenate(list(ex.map(job, j, chunksize=8)))
    rep = {}
    for s, (fr, _) in J.items():
        x = R[s]; y = fr['label'].to_numpy() == 1; fr.select('molecule_id', 'cand_key').with_columns(pl.Series('isdb', x)).write_parquet(H/f'isdb_{s}.parquet'); rep[s] = {'rows': len(x), 'covered': round(float(np.isfinite(x).mean()), 4), 'answers': int(y.sum()), 'answers_covered': round(float(np.isfinite(x[y]).mean()), 4)}
    print(json.dumps(rep, indent=1), round(time.time()-T), 's'); (H/'isdb_coverage.json').write_text(json.dumps(rep, indent=1))
