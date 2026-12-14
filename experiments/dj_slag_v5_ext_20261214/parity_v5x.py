#!/usr/bin/env python3
"""Offline score of the v5-ext package on the U0 molecules of the cell test, from the training features, against the score and order the notebook cell gave."""
import json, sys
from pathlib import Path
C = Path(__file__).resolve().parent; slots = sys.argv[1:]; sys.argv = ['fit.py', 'ep23']; sys.path[:0] = [str(C)]
import fit as B, numpy as np, polars as pl, lightgbm as lgb
sys.path.insert(0, str(C/'pkg_v5x')); import v5mod as V5, wisselmod as WM
from joblib import Parallel
b = B.base('U0'); st, names = b['st'], b['names']; X = B.wide(b, Parallel(n_jobs=24, max_nbytes='1M'))[1][:, :90]; isdb = X[:, 64].astype(float); keys = b['df']['cand_key'].to_list(); pos = {m: i for i, m in enumerate(b['mids'])}; per = [lgb.Booster(model_file=str(C/f'pkg_v5x/dj_slag_seed{s}.txt')).predict(X[:, :62].astype(np.float64)) for s in json.loads((C/'pkg_v5x/dj_slag_meta.json').read_text())['seeds']]
score, _ = V5.score_v5(C/'pkg_v5x', X, st, b['rank'], isdb, per)
for slot in slots:
    p = pl.read_parquet(C/f'cell_{slot}.parquet'); top = json.loads((C/f'cell_{slot}_top25.json').read_text()); d, same, ends = [], 0, 0
    for m, t in p.partition_by('molecule_id', as_dict=True, maintain_order=True).items():
        i = pos[m[0]]; q = dict(zip(keys[st[i]:st[i+1]], score[st[i]:st[i+1]])); x = np.array([q[k] for k in t['cand_key']]); y = t['dj_slag_score'].to_numpy(); d.append(np.abs(x-y).max()); same += np.array_equal(np.argsort(-x, kind='stable')[:25], np.argsort(-y, kind='stable')[:25])
    print(slot, 'molecules', len(d), 'score max diff', float(max(d)), 'median of max', float(np.median(d)), 'same top 25 by score', same, flush=True)
