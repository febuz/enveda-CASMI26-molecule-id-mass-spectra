#!/usr/bin/env python3
"""dj_slag v2 step 2: the external spectra channel for the E5 top 250 (U0, V 00-08, R3DEV) with the MEASURE version of the joint set. Writes ext_<set>.parquet and ext_report.json. CPU."""
import json, sys, time
from concurrent.futures import ProcessPoolExecutor
import multiprocessing as mp
from pathlib import Path
import numpy as np, polars as pl
OUT = Path(__file__).resolve().parent; sys.path[:0] = [str(OUT), str(OUT/'nbmods')]
import extmod as X; from numeric_contract import spectral_matrix; import ums250 as M
T0 = time.time(); RAW = OUT.parent/'extlib/extlib_v3_meet.parquet'; SRC = OUT/'extlib_open_meet.parquet'; E = None   # SRC: only records with a checked licence, as published
def log(*a): print(f'[{time.time()-T0:5.0f}s]', *a, flush=True)
def job(x): return E.score(*x)
if __name__ == '__main__':
    pl.read_parquet(RAW).filter(pl.col('bron') != 'GNPS').write_parquet(SRC); rep = {}; src = pl.read_parquet(SRC, columns=['metric_key', 'inchikey14', 'bron', 'multiplex']); lk = set(src['metric_key'].to_list()) | set(src['inchikey14'].to_list())
    for s in M.TEST: t = pl.read_parquet(OUT/f'frame250_{s}.parquet', columns=['molecule_id', 'cand_key', 'label']); rep[s] = {'answers_in_library': sum(k in lk for k in t.filter(pl.col('label') == 1)['cand_key'].to_list()), 'candidates_in_library': int(t['cand_key'].is_in(list(lk)).sum()), 'rows': t.height}
    log('overlap', rep)
    for tag, d in (('all', None), ('no_multiplex', ~pl.col('multiplex'))):
        f = SRC
        if d is not None: f = OUT/'_ext_nomx.parquet'; pl.read_parquet(SRC).filter(d).write_parquet(f)
        log(tag, 'asset: spectra, molecules, nonzeros', X.build(f, OUT/f'ext_{tag}', spectral_matrix)); E = X.Ext(OUT/f'ext_{tag}', spectral_matrix)
        for s in M.TEST:
            fr = pl.read_parquet(OUT/f'frame250_{s}.parquet', columns=['molecule_id', 'cand_key', 'cand_smiles', 'label']); ids = fr['molecule_id'].to_numpy(); st = np.r_[0, np.flatnonzero(ids[1:] != ids[:-1])+1, len(ids)]
            q = pl.read_parquet(M.TEST[s], columns=['molecule_id', 'ms2_mzs', 'ms2_normalized_intensities', 'precursor_mz', 'ionization_mode']).filter(pl.col('molecule_id').is_in(fr['molecule_id'].unique().to_list())); by = {}
            for m, a, b, p, io in q.iter_rows(): by.setdefault(m, []).append((a or [], b or [], float(p), str(io).lower().startswith('pos')))
            sm = fr['cand_smiles'].to_list(); keys = fr['cand_key'].to_list()
            with ProcessPoolExecutor(32, mp_context=mp.get_context('fork')) as ex:
                fp = np.concatenate(list(ex.map(X.fps, [sm[i:i+1000] for i in range(0, len(sm), 1000)]))); r = list(ex.map(job, [(by[ids[a]], keys[a:b], fp[a:b]) for a, b in zip(st[:-1], st[1:])], chunksize=4))
            an, di = np.concatenate([x[0] for x in r]), np.concatenate([x[1] for x in r]); n = '' if tag == 'all' else '_nomx'
            fr.select('molecule_id', 'cand_key').with_columns(pl.Series('ext_analog', an), pl.Series('ext_direct', di)).write_parquet(OUT/f'ext{n}_{s}.parquet'); y = fr['label'].to_numpy() == 1
            rep.setdefault(tag, {})[s] = {'molecules_with_hit_0.80': int(sum((di[a:b] >= .8).any() for a, b in zip(st[:-1], st[1:]))), 'hits_on_the_answer': int((di[y] >= .8).sum()), 'outside_list_0.80': int(sum(x[2] >= .8 for x in r))}; log(tag, s, rep[tag][s])
    (OUT/'ext_report.json').write_text(json.dumps(rep, indent=1)); log('klaar')
