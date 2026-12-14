#!/usr/bin/env python3
"""dj_slag v4: the extra feature blocks of one set -> blocks_<set>.npz. build4.py U0 R3DEV   (V only for the single final reading)"""
import json, sys, time, multiprocessing as mp
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np, polars as pl
H = Path(__file__).resolve().parent; sys.path[:0] = [str(H), str(H.parent/'v3'), str(H.parent)]
import feat4 as N, isdbmod as X, ums250 as M, step1 as S
E = X.Isdb(H.parent/'v3/isdb_store')
def job(a): sp, keys, smi, z = a; I = N.isdb_all(E, sp, keys); return N.columns(I, N.tanimoto(smi), z), I


if __name__ == '__main__':
    for s in sys.argv[1:]:
        t = time.time(); d = S.base(s); st, df = d['st'], d['df']; by = {}
        for m, a, b, p, io in pl.read_parquet(M.TEST[s], columns=['molecule_id', 'ms2_mzs', 'ms2_normalized_intensities', 'precursor_mz', 'ionization_mode']).filter(pl.col('molecule_id').is_in(list(d['mids']))).iter_rows(): by.setdefault(m, []).append((a or [], b or [], float(p), str(io).lower().startswith('pos')))
        k, smi = df['cand_key'].to_list(), df['cand_smiles'].to_list(); Z = {c: d['X'][:, d['names'].index('z_'+c)].astype(float) for c in N.CH if c != 'isdb'}; Z['isdb'] = np.zeros(len(k)); J = [(by[m], k[a:b], smi[a:b], {c: v[a:b] for c, v in Z.items()}) for m, a, b in zip(d['mids'], st[:-1], st[1:])]
        with ProcessPoolExecutor(48, mp_context=mp.get_context('fork')) as ex: R = list(ex.map(job, J, chunksize=4))
        B = {a: np.concatenate([r[0][a] for r in R]) for a in N.NEW}; I = np.concatenate([r[1] for r in R]); same = np.nanmax(np.abs(I[:, 0]-d['isdb'])); assert same < 1e-6 and (np.isfinite(I[:, 0]) == np.isfinite(d['isdb'])).all(); assert all(v.shape[1] == len(N.NEW[a][0]) for a, v in B.items())
        np.savez(H/f'blocks_{s}.npz', **B); print(s, len(J), 'lists', len(k), 'rows; cosine equal to v3 within', same, round(time.time()-t), 's', flush=True)
