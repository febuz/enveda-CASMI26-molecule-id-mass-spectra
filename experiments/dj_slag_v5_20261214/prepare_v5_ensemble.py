#!/usr/bin/env python3
"""Combine PyCaret (pc150 / zero-pandas XGB refit), head14 (extra prediction head), and H2O (when ready)
against dj_slag-v3 (RiskOn) and E5_lock1 (SAFE) on out-of-fold U0 + R3DEV (n=1,873).
Zero pandas imported in inference models!
"""
import json, sys, time
from collections import defaultdict
from pathlib import Path
import numpy as np

# Enforce zero-pandas guard during model loading/training check
import polars as pl
assert "pandas" not in sys.modules, "polars imported pandas!"

class BlockPandas:
    def find_spec(self, fullname, path=None, target=None):
        if fullname == "pandas" or fullname.startswith("pandas."):
            raise ImportError(f"Blocked {fullname}")
sys.meta_path.insert(0, BlockPandas())

import xgboost as xgb
import lightgbm as lgb

AUTOML = Path('/media/knight2/claude-data/knight1/experimenten_20261213/dj_slag_20261213/risk4codex/fast/automl')
OUT = Path('/media/knight2/claude-data/knight1/experimenten_20261214/finale_v5')
sys.path.insert(0, str(AUTOML))
sys.path.insert(0, '/media/knight2/claude-data/knight1/experimenten_20261213/dj_slag_20261213/v4')
import iter12 as I
from iter12 import F

d = dict(np.load('/media/knight2/claude-data/knight1/experimenten_20261213/dj_slag_20261213/risk4codex/dev.npz', allow_pickle=True))
st = d['st']
hit = np.load('/media/knight2/claude-data/knight1/experimenten_20261213/dj_slag_20261213/risk4codex/hit.npy')
scores = np.load('/media/knight2/claude-data/knight1/experimenten_20261213/dj_slag_20261213/v4/v3_oof_scores.npy')
fold = I.S.folds(d['gk'], 5, 0)
rows_fold = np.repeat(fold, np.diff(st))
prior = -np.log(d['rank'])

# Load all.csv without pandas using polars
import polars as pl
df_all = pl.read_csv(AUTOML / 'all.csv')
X_all = df_all.drop('fold', 'y').to_numpy().astype(np.float32)
y_all = df_all['y'].to_numpy().astype(np.int32)
assert np.array_equal(y_all, d['y']) and X_all.shape == (461893, 90)

# 1. Refit zero-pandas XGBoost per fold using exact best XGB hyperparameters from pc150/trials.jsonl
by_fold_xgb = defaultdict(list)
for line in (AUTOML / 'pc150/trials.jsonl').read_text().splitlines():
    if not line.strip():
        continue
    k, ts, val, fam, kw = json.loads(line)
    if fam == 'xgb':
        by_fold_xgb[k].append((val, kw))

xgb_pc_pred = np.full(len(X_all), np.nan, dtype=np.float64)
xgb_pc_dir = OUT / 'xgb_pc_models'
xgb_pc_dir.mkdir(exist_ok=True)
t0 = time.monotonic()
for k in range(5):
    best_val, best_kw = max(by_fold_xgb[k])
    tr_mask = rows_fold != k
    te_mask = rows_fold == k
    m = xgb.XGBClassifier(tree_method='hist', device='cuda:0', n_jobs=4, **best_kw)
    m.fit(X_all[tr_mask], y_all[tr_mask])
    probs = np.clip(m.predict_proba(X_all[te_mask])[:, 1].astype(np.float64), 1e-8, 1.0 - 1e-8)
    xgb_pc_pred[te_mask] = np.log(probs / (1.0 - probs))
    m.save_model(str(xgb_pc_dir / f'xgb_pc_fold{k}.json'))
    print(f'Refit zero-pandas XGB-PC fold {k} (inner={best_val:.5f}) in {time.monotonic()-t0:.1f}s', flush=True)
assert np.isfinite(xgb_pc_pred).all()
np.save(OUT / 'xgb_pc_oof.npy', xgb_pc_pred)

# 2. Evaluate head14 + xgb_pc (zero-pandas!) vs pc150 (if complete) for both SAFE (lock1, no R2) and RiskOn (R2)
hd = np.load(AUTOML / 'head14/pred.npy')
h_delta = hd[1] - hd[0]
pc_path = AUTOML / 'pc150/pred.npy'
pc_full = np.load(pc_path) if pc_path.exists() else None
pc_complete = pc_full is not None and np.isfinite(pc_full).all()

def rr_riskon(x):
    p = I.S.R2.direct(F.final_order(st, x, d['libmax'], F.SHIELD), st, hit, d['libmax'])
    return np.array([next((1.0 / (j + 1) for j, k in enumerate(a[:25]) if d['y'][k]), 0.0) for a in p])

def rr_safe(x):
    p = F.final_order(st, x, d['libmax'], F.SHIELD)
    return np.array([next((1.0 / (j + 1) for j, k in enumerate(a[:25]) if d['y'][k]), 0.0) for a in p])

ref_e5 = rr_safe(prior)
ref_v3 = rr_riskon(scores[0])

def z_per_mol(arr):
    out = np.zeros_like(arr, dtype=np.float64)
    for a, b in zip(st[:-1], st[1:]):
        s = arr[a:b].std()
        out[a:b] = (arr[a:b] - arr[a:b].mean()) / s if s > 1e-12 else 0.0
    return out

z_xgb_pc = z_per_mol(xgb_pc_pred)

print(f'\n=== SAFE (vs E5_lock1={ref_e5.mean():.5f}, strictly rank-1 locked, zero-pandas) ===')
for name, sc in [
    ('head14_w1.0_lock1', hd[0] + 1.0 * h_delta),
    ('head14+0.15*z_xgbpc_lock1', hd[0] + 1.0 * h_delta + 0.15 * z_xgb_pc),
    ('head14+0.25*z_xgbpc_lock1', hd[0] + 1.0 * h_delta + 0.25 * z_xgb_pc),
    ('head14+0.20*raw_xgbpc_lock1', 0.80 * (hd[0] + h_delta) + 0.20 * (prior + xgb_pc_pred)),
    ('v3+0.20*z_xgbpc_lock1', scores[0] + 0.20 * z_xgb_pc),
]:
    r = rr_safe(sc)
    dec = I.decide(d, r, ref_e5)
    print(f'  {name:30s}: mrr={r.mean():.5f} d={dec["all"]["delta"]:+.5f} ci={dec["all"]["ci95"]} U0={dec["U0"]["delta"]:+.5f} R3={dec["R3DEV"]["delta"]:+.5f} c1={dec["class1"]:+.5f} c2={dec["class2"]:+.5f} c3={dec["class3"]:+.5f} keep={dec["keep"]}')

print(f'\n=== RiskOn (vs v3_riskon={ref_v3.mean():.5f}, R2 enabled) ===')
for name, sc in [
    ('head14_w1.0_R2', hd[0] + 1.0 * h_delta),
    ('head14+0.15*z_xgbpc_R2', hd[0] + 1.0 * h_delta + 0.15 * z_xgb_pc),
    ('head14+0.25*z_xgbpc_R2', hd[0] + 1.0 * h_delta + 0.25 * z_xgb_pc),
    ('head14+0.20*raw_xgbpc_R2', 0.80 * (hd[0] + h_delta) + 0.20 * (prior + xgb_pc_pred)),
    ('head14+0.35*z_xgbpc_R2', hd[0] + 1.0 * h_delta + 0.35 * z_xgb_pc),
]:
    r = rr_riskon(sc)
    dec = I.decide(d, r, ref_v3)
    print(f'  {name:30s}: mrr={r.mean():.5f} d={dec["all"]["delta"]:+.5f} ci={dec["all"]["ci95"]} U0={dec["U0"]["delta"]:+.5f} R3={dec["R3DEV"]["delta"]:+.5f} c1={dec["class1"]:+.5f} c2={dec["class2"]:+.5f} c3={dec["class3"]:+.5f} keep={dec["keep"]}')
