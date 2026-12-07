"""Descriptive only (not a gate; PREREGISTRATION.md fixes V39z): the deployed V39z form on the pools, with RAW top-25 standing in
for the main driver: reorder ranks 2-25 by the channel score within their slots (top-1 frozen), then RRF 1/(3+r_main)+0.6/(3+r_eng)."""
import json, sys, numpy as np
def reorder(main, scores):
    slots = sorted(r for r in scores if r >= 1)
    if len(slots) < 2: return None
    new = list(main)
    for slot, r in zip(slots, sorted(slots, key=lambda r: (-scores[r], r))): new[slot] = main[r]
    return new
def fuse(main, eng):
    re = {c: i for i, c in enumerate(eng)}; sc = {c: 1/(3+i) + 0.6/(3+re[c]) for i, c in enumerate(main)}
    return sorted(main, key=lambda c: (-sc[c], main.index(c)))
out = {}
for name in ("FRESHDEV", "NP-DEV", "BLIND"):
    F = np.load(f"runs/pool_v1/ums_pool_feats_{name}.npz", allow_pickle=True); g, y, raw, u, c9, nq = F["g"], F["y"], F["raw"], F["u"], F["c9"], int(F["nq"])
    rr = {"MAIN_RAW": 0., "U_FUSED": 0., "CAS9_FUSED": 0.}; moved = 0
    for q in np.unique(g):
        i = np.flatnonzero(g == q); o = i[np.argsort(-raw[i], kind="stable")][:25]; main = list(o)
        for key, ch in (("MAIN_RAW", None), ("U_FUSED", u), ("CAS9_FUSED", c9)):
            lst = main if ch is None else (lambda n: fuse(main, n) if n is not None else main)(reorder(main, {r: float(ch[c]) for r, c in enumerate(main)}))
            assert lst[0] == main[0]
            hit = [k for k, c in enumerate(lst) if y[c] == 1]; rr[key] += 1/(hit[0]+1) if hit else 0.
    out[name] = {k: round(v / nq, 4) for k, v in rr.items()}
print(json.dumps(out))
