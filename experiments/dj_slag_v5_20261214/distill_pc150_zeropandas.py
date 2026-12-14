import sys, time
from pathlib import Path
import numpy as np
import polars as pl
import xgboost as xgb

sys.path.insert(0, "/media/knight2/claude-data/knight1/experimenten_20261213/dj_slag_20261213/risk4codex/fast/automl")
sys.path.insert(0, "/media/knight2/claude-data/knight1/experimenten_20261213/dj_slag_20261213/v4")
import iter12 as I
from iter12 import F

AUTOML = Path("/media/knight2/claude-data/knight1/experimenten_20261213/dj_slag_20261213/risk4codex/fast/automl")
OUT = Path("/media/knight2/claude-data/knight1/experimenten_20261214/finale_v5/v5_models")
d = dict(np.load("/media/knight2/claude-data/knight1/experimenten_20261213/dj_slag_20261213/risk4codex/dev.npz", allow_pickle=True))
st, libmax, y, gk = d["st"], d["libmax"], d["y"], d["gk"]
fold = I.S.folds(gk, 5, 0)
row_fold = np.repeat(fold, np.diff(st))
X90 = pl.read_csv(AUTOML / "all.csv").drop("fold", "y").to_numpy().astype("f")
pc = np.load(AUTOML / "pc150/pred.npy")
h14 = np.load(AUTOML / "head14/pred.npy")[1]
v3_sc = np.load("/media/knight2/claude-data/knight1/experimenten_20261213/dj_slag_20261213/v4/v3_oof_scores.npy")[0]
hit = np.load("/media/knight2/claude-data/knight1/experimenten_20261213/dj_slag_20261213/risk4codex/hit.npy")

# Distill pc150 per fold using zero-pandas XGBRegressor (only using fold != k training rows!)
oof_dist = np.zeros(len(y), dtype=np.float64)
t0 = time.monotonic()
for k in range(5):
    tr = row_fold != k
    va = row_fold == k
    m = xgb.XGBRegressor(
        n_estimators=500, learning_rate=0.05, max_depth=5,
        min_child_weight=10, subsample=0.85, colsample_bytree=0.8,
        reg_lambda=5.0, tree_method="hist", n_jobs=16, random_state=100 + k
    )
    m.fit(X90[tr], pc[tr], verbose=False)
    oof_dist[va] = m.predict(X90[va])
    m.save_model(str(OUT / f"pc_distill_fold{k}.json"))
print(f"Distilled pc150 in {time.monotonic()-t0:.1f}s")

def zscore(arr):
    out = np.zeros_like(arr, dtype=np.float64)
    for a, b in zip(st[:-1], st[1:]):
        v = arr[a:b]
        s = np.std(v)
        out[a:b] = (v - np.mean(v)) / (s if s > 1e-9 else 1.0)
    return out

z_dist = zscore(oof_dist)
z_xgbpc = zscore(np.load("/media/knight2/claude-data/knight1/experimenten_20261214/finale_v5/xgb_pc_oof.npy"))

def rr_lock1(x):
    p = F.final_order(st, x, libmax, F.SHIELD)
    return np.array([next((1.0 / (j + 1) for j, k in enumerate(a[:25]) if y[k]), 0.0) for a in p])

def rr_r2(x):
    p = I.S.R2.direct(F.final_order(st, x, libmax, F.SHIELD), st, hit, libmax)
    return np.array([next((1.0 / (j + 1) for j, k in enumerate(a[:25]) if y[k]), 0.0) for a in p])

e5_rr = rr_lock1(-np.log(d["rank"]))
v3_rr = rr_r2(v3_sc)

for w_d, w_x in [(0.25, 0.0), (0.15, 0.15), (0.20, 0.10), (0.0, 0.25)]:
    sc = h14 + w_d * z_dist + w_x * z_xgbpc
    r1 = rr_lock1(sc)
    r2 = rr_r2(sc)
    res1 = I.decide(d, r1, e5_rr)
    res2 = I.decide(d, r2, v3_rr)
    print(f"SAFE  wd={w_d:.2f} wx={w_x:.2f}: mrr={r1.mean():.5f} vsE5={res1['all']['delta']:+.5f} c1={res1['class1']:+.5f} c2={res1['class2']:+.5f} c3={res1['class3']:+.5f} keep={res1['keep']}")
    print(f"RiskO wd={w_d:.2f} wx={w_x:.2f}: mrr={r2.mean():.5f} vsv3={res2['all']['delta']:+.5f} c1={res2['class1']:+.5f} c2={res2['class2']:+.5f} c3={res2['class3']:+.5f} keep={res2['keep']}")
