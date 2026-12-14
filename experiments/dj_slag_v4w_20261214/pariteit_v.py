"""Parity: wisselmod (notebook module) against wissel_v.py (the evaluated code) on set V: features, probabilities and swap choices must be identical."""
import sys, json
from pathlib import Path
import numpy as np, lightgbm as lgb
sys.path[:0] = [str(Path(__file__).resolve().parent), "/media/knight2/claude-data/knight1/casusindex_nbextra_20261214"]
import wissel_v as WV, wisselmod as WM
S, F, Q, H = WV.S, WV.F, WV.Q, WV.H
bv = S.base("V"); v = S.arm(bv, "N"); ms = [lgb.Booster(model_file=str(H/f"v3/dj_slag_v3i_seed{x}.txt")) for x in Q.SEEDS]
s = F.prior(v["rank"], 1.)+np.mean([m.predict(v["X"], num_threads=16) for m in ms], 0); smi = np.array(bv["df"]["cand_smiles"].to_list(), dtype=object)
sp = WV.spectra("/media/knight2/claude-data/knight1/testcases15k_20261212/V/V_test.parquet", v["mids"])
E1 = WV.evidence(v, s, smi, sp); R1, M1 = WV.build(v, s, E1)
E2 = WM.evidence(v["st"], s, smi, [sp.get(m, []) for m in v["mids"]]); R2, M2 = WM.build(v["st"], v["X"], v["names"], s, v["libmax"], E2)
assert set(E1) == set(E2) and all(np.array_equal(E1[k], E2[k]) for k in E1), "evidence differs"
print("NaN in R:", int(np.isnan(R1).sum())); assert np.array_equal(R1, R2, equal_nan=True) and np.array_equal(M1, M2), "features differ"
bs = [lgb.Booster(model_file=f"wissel_final_seed{x}.txt") for x in (7, 8, 9)]; P = np.mean([b.predict(R2) for b in bs], 0)
sh = v["libmax"][v["st"][:-1]] >= F.SHIELD; ch = WM.choose(v["st"], P, M2, sh)
base, A = WV.decide(v, s, P, M1, False); y = v["y"] == 1; rr = lambda o: next((1./(k+1) for k, q in enumerate(o[:25]) if y[q]), 0.)
A2 = np.zeros(len(ch))
for m, (a, b) in enumerate(zip(v["st"][:-1], v["st"][1:])):
    o = list(range(a, b)) if sh[m] else list(np.r_[a, a+1+np.argsort(-s[a+1:b], kind="stable")])
    if ch[m] >= 0: o = [ch[m]] + [x for x in o if x != ch[m]]
    A2[m] = rr(o)
assert np.allclose(A, A2), "decisions differ"
print(json.dumps({"rijen": int(len(R2)), "kenmerken": int(R2.shape[1]), "gewisseld": int((ch >= 0).sum()), "V_A": round(float(A2.mean()), 5), "pariteit": "identiek"}))
