import os, sys
import numpy as np
sys.path.insert(0, "/media/knight2/claude-data/knight1/experimenten_20261213/dj_slag_20261213/risk4codex/fast/automl")
sys.path.insert(0, "/media/knight2/claude-data/knight1/experimenten_20261213/dj_slag_20261213/v4")
import iter12 as I
from iter12 import F

d = dict(np.load("/media/knight2/claude-data/knight1/experimenten_20261213/dj_slag_20261213/risk4codex/dev.npz", allow_pickle=True))
st, libmax = d["st"], d["libmax"]
hit = np.load("/media/knight2/claude-data/knight1/experimenten_20261213/dj_slag_20261213/risk4codex/hit.npy")
ans_isdb = np.array([bool((d["isdb"][a:b][d["y"][a:b] == 1] > 0).any()) for a, b in zip(st[:-1], st[1:])])
print("ans_in_isdb:", int(ans_isdb.sum()), "ans_not_in_isdb:", int((~ans_isdb).sum()))

def rr_safe_lock1(x):
    p = F.final_order(st, x, libmax, F.SHIELD)
    return np.array([next((1.0 / (j + 1) for j, k in enumerate(a[:25]) if d["y"][k]), 0.0) for a in p])

def rr_riskon(x):
    p = I.S.R2.direct(F.final_order(st, x, libmax, F.SHIELD), st, hit, libmax)
    return np.array([next((1.0 / (j + 1) for j, k in enumerate(a[:25]) if d["y"][k]), 0.0) for a in p])

e5_rr = rr_safe_lock1(-np.log(d["rank"]))
v3_sc = np.load("/media/knight2/claude-data/knight1/experimenten_20261213/dj_slag_20261213/v4/v3_oof_scores.npy")[0]
v3_rr = rr_safe_lock1(v3_sc)
v3_r2_rr = rr_riskon(v3_sc)

h14 = np.load("/media/knight2/claude-data/knight1/experimenten_20261213/dj_slag_20261213/risk4codex/fast/automl/head14/pred.npy")[1]
xgb_pc = np.load("/media/knight2/claude-data/knight1/experimenten_20261214/finale_v5/xgb_pc_oof.npy")

def zscore_per_mol(arr):
    out = np.zeros_like(arr, dtype=np.float64)
    for a, b in zip(st[:-1], st[1:]):
        v = arr[a:b]
        s = np.std(v)
        out[a:b] = (v - np.mean(v)) / (s if s > 1e-9 else 1.0)
    return out

z_xgb = zscore_per_mol(xgb_pc)

def eval_sub(name, sc, ref_rr, ref_name, use_r2=False):
    rr = rr_riskon(sc) if use_r2 else rr_safe_lock1(sc)
    res = I.decide(d, rr, ref_rr)
    di = float((rr[ans_isdb] - ref_rr[ans_isdb]).mean())
    dn = float((rr[~ans_isdb] - ref_rr[~ans_isdb]).mean())
    print(f"[{ref_name}] {name:24s}: mrr={rr.mean():.5f} d={res['all']['delta']:+.5f} c1={res['class1']:+.5f} c2={res['class2']:+.5f} c3={res['class3']:+.5f} | ans_isdb={di:+.5f} ans_no_isdb={dn:+.5f}")

eval_sub("v3", v3_sc, e5_rr, "vsE5")
eval_sub("head14_only", h14, e5_rr, "vsE5")
eval_sub("head14+0.15*z_xgbpc", h14 + 0.15 * z_xgb, e5_rr, "vsE5")
eval_sub("head14+0.25*z_xgbpc", h14 + 0.25 * z_xgb, e5_rr, "vsE5")
print("---")
eval_sub("head14_only_R2", h14, v3_r2_rr, "vsv3R2", True)
eval_sub("head14+0.15*z_xgbpc_R2", h14 + 0.15 * z_xgb, v3_r2_rr, "vsv3R2", True)
eval_sub("head14+0.25*z_xgbpc_R2", h14 + 0.25 * z_xgb, v3_r2_rr, "vsv3R2", True)
