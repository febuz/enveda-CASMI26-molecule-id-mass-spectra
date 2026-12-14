import sys, time
import numpy as np
import xgboost as xgb
sys.path.insert(0, "/media/knight2/claude-data/knight1/experimenten_20261213/dj_slag_20261213/risk4codex/fast/automl")
sys.path.insert(0, "/media/knight2/claude-data/knight1/experimenten_20261213/dj_slag_20261213/v4")
import iter12 as I
from iter12 import F

d = dict(np.load("/media/knight2/claude-data/knight1/experimenten_20261213/dj_slag_20261213/risk4codex/dev.npz", allow_pickle=True))
st, libmax, y, gk, names = d["st"], d["libmax"], d["y"], d["gk"], list(d["names"])
keep_idx = [i for i, n in enumerate(names) if n not in ("z_isdb", "gap_isdb")]
print("60-feat count:", len(keep_idx))
X60 = d["X"][:, keep_idx]
fold = I.S.folds(gk, 5, 0)
row_fold = np.repeat(fold, np.diff(st))
base_off = np.load("/media/knight2/claude-data/knight1/experimenten_20261213/dj_slag_20261213/risk4codex/fast/automl/head14/pred.npy")[0]

# Train 5-fold XGB rank:ndcg on X60 with same base_margin
oof_h60 = np.zeros(len(y), dtype=np.float64)
t0 = time.monotonic()
for f in range(5):
    tr = row_fold != f
    va = row_fold == f
    gtr = np.diff(st)[fold != f]
    gva = np.diff(st)[fold == f]
    m = xgb.XGBRanker(
        objective="rank:ndcg",
        eval_metric="ndcg@25",
        n_estimators=400,
        learning_rate=0.04,
        max_depth=5,
        min_child_weight=20,
        subsample=0.8,
        colsample_bytree=0.8,
        reg_lambda=5.0,
        tree_method="hist",
        n_jobs=16,
        random_state=42 + f,
    )
    m.fit(X60[tr], y[tr], qid=np.repeat(np.arange(len(gtr)), gtr), base_margin=base_off[tr], verbose=False)
    oof_h60[va] = base_off[va] + m.predict(X60[va])
print(f"Trained 5-fold head60 in {time.monotonic()-t0:.1f}s")

def rr_safe_lock1(x):
    p = F.final_order(st, x, libmax, F.SHIELD)
    return np.array([next((1.0 / (j + 1) for j, k in enumerate(a[:25]) if y[k]), 0.0) for a in p])

e5_rr = rr_safe_lock1(-np.log(d["rank"]))
h14_rr = rr_safe_lock1(np.load("/media/knight2/claude-data/knight1/experimenten_20261213/dj_slag_20261213/risk4codex/fast/automl/head14/pred.npy")[1])
h60_rr = rr_safe_lock1(oof_h60)
ans_isdb = np.array([bool((d["isdb"][a:b][y[a:b] == 1] > 0).any()) for a, b in zip(st[:-1], st[1:])])

for name, rr in [("head14_62feat", h14_rr), ("head60_noisdb", h60_rr)]:
    res = I.decide(d, rr, e5_rr)
    di = float((rr[ans_isdb] - e5_rr[ans_isdb]).mean())
    dn = float((rr[~ans_isdb] - e5_rr[~ans_isdb]).mean())
    print(f"{name:16s}: mrr={rr.mean():.5f} d={res['all']['delta']:+.5f} c1={res['class1']:+.5f} c2={res['class2']:+.5f} c3={res['class3']:+.5f} | ans_isdb={di:+.5f} ans_no_isdb={dn:+.5f}")
