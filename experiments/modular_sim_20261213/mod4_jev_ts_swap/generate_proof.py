#!/usr/bin/env python3
"""Full reproducible generator for Module 4 (`mod4_jev_ts_swap_proof.json`, Experiments 06 & 07).

Reads frozen persistent inputs on node2 (`/media/knight2/claude-data/knight1/modular_sim_inputs_20261213/`),
verifies input SHA-256 hashes against `sim_inputs.json`, generates the 1,511 synthetic parity fixtures (seed=7)
plus 200 real U0 fixtures and executes `node --experimental-strip-types jev_policy.ts` to verify 100% deterministic
Python <-> TypeScript parity, computes exact 4-family Shapley rule attributions, and evaluates JEV reranking and
protected 2<->3 pair swap across U0 (n=1,162), R3DEV (n=750), and Set V shards 00-08 (n=819).

Usage on node2:
    python3 experiments/modular_sim_20261213/mod4_jev_ts_swap/generate_proof.py
    python3 experiments/modular_sim_20261213/mod4_jev_ts_swap/generate_proof.py --verify
"""
from __future__ import annotations
import argparse
import hashlib
import json
import math
import subprocess
import sys
import tempfile
import time
from pathlib import Path
import numpy as np
import polars as pl

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from rerank_core_jev import K, fit_pair, pair_on, pair_x, reorder, starts, swap, zs

S_SIGNS = {"f_mass_pen": -1, "f_adduct_pen": -1, "f_loss_support": 1, "f_frag_cov": 1, "f_bond_energy": 1}
FAM = {
    "mass_and_adduct": ["f_mass_pen", "f_adduct_pen"],
    "neutral_loss": ["f_loss_support"],
    "fragment_coverage": ["f_frag_cov"],
    "bond_energy": ["f_bond_energy"],
}


def boot_ci(d: np.ndarray, grp: list[str], n: int = 10000, seed: int = 20261213) -> tuple[list[float], float]:
    rng = np.random.default_rng(seed)
    gmap = {x: i for i, x in enumerate(dict.fromkeys(grp))}
    q = np.array([gmap[x] for x in grp])
    s_vec, n_vec = np.bincount(q, d), np.bincount(q)
    means = np.concatenate([
        (lambda idx: s_vec[idx].sum(1) / n_vec[idx].sum(1))(rng.integers(0, len(s_vec), (500, len(s_vec))))
        for _ in range(n // 500)
    ])
    return [round(float(x), 5) for x in np.percentile(means, [2.5, 97.5])], round(float(max((means <= 0).mean(), 1.0 / n)), 5)


def compare(x: np.ndarray, ref: np.ndarray, grp: list[str]) -> dict:
    ci, p = boot_ci(x - ref, grp)
    return {
        "mrr25": round(float(x.mean()), 5),
        "ref_mrr25": round(float(ref.mean()), 5),
        "delta_mrr25": round(float((x - ref).mean()), 5),
        "delta_pct": round(float(100.0 * (x - ref).mean() / max(ref.mean(), 1e-9)), 3),
        "ci95": ci,
        "p_one_sided": p,
        "improved": int((x > ref).sum()),
        "worsened": int((x < ref).sum()),
        "top1_gained": int(((x == 1.0) & (ref < 1.0)).sum()),
        "top1_lost": int(((x < 1.0) & (ref == 1.0)).sum()),
    }


def rr_at_k(y: np.ndarray, st: np.ndarray, perm: np.ndarray, k: int = K) -> np.ndarray:
    out = np.zeros(len(st) - 1)
    yp = y[perm]
    for i, a in enumerate(st[:-1]):
        t = np.flatnonzero(yp[a : min(a + k, st[i + 1])])
        if len(t):
            out[i] = 1.0 / (t[0] + 1)
    return out


def run_synthetic_1511_parity(ts_file: Path) -> dict:
    r = np.random.default_rng(7)
    queries = []

    def add_case(n, kind, miss=0.0, const=False, ties=False, **kw):
        e = np.sort(r.normal(size=n).round(1 if ties else 9))[::-1]
        feats = {}
        for c in ("a", "b", "c"):
            v = r.normal(size=n).round(1 if ties else 9)
            v = np.zeros(n) + 3.0 if (const and c == "a") else v
            feats[c] = [None if r.random() < miss else float(x) for x in v]
        pol = {"action": kind, "channels": {"a": {"weight": float(r.choice([0, 0.1, 0.5, 2])), "sign": 1}, "b": {"weight": 0.3, "sign": -1}}, "width": int(r.choice([25, 60, 100]))}
        if kind.startswith("compare"):
            pol["pair"] = {"features": ["_e5", "a", "b", "c"], "w": r.normal(size=5).round(6).tolist()}
        q = {"id": f"q{len(queries)}", "keys": [f"k{i}" for i in range(n)], "e5": e.tolist(), "features": feats, "policy": pol}
        q.update(kw)
        queries.append(q)

    for i in range(1500):
        add_case(int(r.integers(1, 130)), ("scoreWiderList", "compareTopTwo", "compareTwoThree", "keepBaseline")[i % 4], miss=(0, 0.3, 1.0)[i % 3], const=(i % 5 == 0), ties=(i % 7 == 0))
    for n in (1, 2, 3):
        for k in ("scoreWiderList", "compareTopTwo", "compareTwoThree"):
            add_case(n, k)
    add_case(5, "scoreWiderList", e5=[1.0, 2.0, 0.0, -1.0, -2.0])
    add_case(3, "scoreWiderList", keys=["x", "x", "y"])

    def py_eval(q):
        e = np.array(q["e5"]); n = len(e); st = np.array([0, n]); p = q["policy"]
        f = {k: np.array([np.nan if x is None else x for x in v], float) for k, v in q["features"].items()}
        o = np.arange(n)
        if len(set(q["keys"])) < n or (np.diff(e) > 0).any():
            return None
        if p["action"] == "scoreWiderList":
            s = zs(e, st) + sum(c["weight"] * c["sign"] * zs(f[k], st) for k, c in p["channels"].items())
            o = reorder(s, st, p["width"])
        elif p["action"].startswith("compare"):
            idx = 1 if p["action"] == "compareTopTwo" else 2
            Z = np.stack([zs(e if c == "_e5" else f[c], st) for c in p["pair"]["features"]], 1)
            o = swap(o, st, idx, pair_on(pair_x(Z, st, idx), np.array(p["pair"]["w"])) & (n > idx))
        return [q["keys"][j] for j in o]

    with tempfile.TemporaryDirectory() as td:
        fx, out = Path(td) / "fixtures.json", Path(td) / "uit.json"
        fx_bytes = json.dumps(queries).encode()
        fx.write_bytes(fx_bytes)
        subprocess.run(["node", "--experimental-strip-types", "--no-warnings", str(ts_file), str(fx), str(out)], check=True)
        ts_out = json.loads(out.read_text())
    bad = [q["id"] for q, t in zip(queries, ts_out) if py_eval(q) != t.get("order")]
    return {
        "cases": len(queries),
        "mismatches": bad[:20],
        "exact_match": not bad and len(ts_out) == len(queries),
        "reordered_cases": sum(bool(t.get("events")) for t in ts_out),
        "rejected_malformed_cases": sum("error" in t for t in ts_out),
        "fixtures_sha256": hashlib.sha256(fx_bytes).hexdigest(),
        "jev_policy_ts_sha256": hashlib.sha256(ts_file.read_bytes()).hexdigest(),
    }


def compute_proof(cfg: dict) -> dict:
    base = Path(cfg["node2_dir"])
    pair_cols = cfg["pair_columns"]
    for fname, meta in cfg["inputs"].items():
        fpath = base / fname
        digest = hashlib.sha256(fpath.read_bytes()).hexdigest()
        if digest != meta["sha256"]:
            raise ValueError(f"Input SHA-256 mismatch for {fpath}: {digest} != {meta['sha256']}")

    def load_p(fname: str):
        df = pl.read_parquet(base / fname)
        mid = df["molecule_id"].to_numpy()
        st = starts(mid)
        ids = mid[st[:-1]]
        y = df["label"].fill_null(0).to_numpy() > 0
        Z = np.stack([zs(df[c].to_numpy(), st) for c in pair_cols], 1)
        e = Z[:, 0]
        E = rr_at_k(y, st, np.arange(df.height), K)
        grp = [df["group_key"][int(a)] for a in st[:-1]]
        fold = np.array([int(df["fold"][int(a)]) for a in st[:-1]])
        cls = np.array([df["cov_class"][int(a)] for a in st[:-1]])
        pos = np.arange(df.height) - np.repeat(st[:-1], np.diff(st))
        t25 = pos < K
        fmat = {}
        for fn, cols in FAM.items():
            acc = np.zeros(df.height)
            for c in cols:
                v = df[c].to_numpy().astype(float).copy()
                v[~t25] = np.nan
                acc += zs(v, st) * S_SIGNS[c]
            fmat[fn] = acc
        return df, ids, st, y, Z, e, E, grp, fold, cls, fmat

    U0 = load_p("panel_U0_shards00_34_n1162.parquet")
    R3 = load_p("panel_R3DEV_n750.parquet")
    V = load_p("panel_SetV_shards00_08_n819.parquet")

    df_U, ids_U, st_U, y_U, Z_U, e_U, E_U, grp_U, fold_U, _, ZU = U0
    G_GRID = (0.0, 0.05, 0.1, 0.2, 0.35, 0.5, 1.0)
    oof_jev_U = np.zeros(len(ids_U))
    fold_weights = []
    for f in range(5):
        tr, te = fold_U != f, fold_U == f
        w = {k: 0.0 for k in ZU}
        best = E_U[tr].mean()
        for _ in range(2):
            for fn in ZU:
                for g in G_GRID:
                    sc = e_U + sum((g if q == fn else w[q]) * ZU[q] for q in ZU)
                    m = rr_at_k(y_U, st_U, reorder(sc, st_U, K), K)[tr].mean()
                    if m > best + 1e-9:
                        best, w = m, {**w, fn: g}
        oof_jev_U[te] = rr_at_k(y_U, st_U, reorder(e_U + sum(w[q] * ZU[q] for q in ZU), st_U, K), K)[te]
        fold_weights.append(w)
    frozen_w = {fn: float(np.median([fw[fn] for fw in fold_weights])) for fn in ZU}

    def exact_shapley(tup, weights):
        _, ids, st, y, _, e, _, _, _, _, ZP = tup
        fams = list(ZP.keys())
        kf = len(fams)
        fact = math.factorial
        vals = {mask: rr_at_k(y, st, reorder(e + sum(weights[fams[j]] * ZP[fams[j]] for j in range(kf) if (mask >> j) & 1), st, K), K) for mask in range(1 << kf)}
        shap = {}
        for j, fn in enumerate(fams):
            phi = np.zeros(len(ids))
            for mask in range(1 << kf):
                if (mask >> j) & 1:
                    continue
                sz = bin(mask).count("1")
                phi += (fact(sz) * fact(kf - sz - 1) / fact(kf)) * (vals[mask | (1 << j)] - vals[mask])
            shap[fn] = {
                "mean_shapley_delta_mrr25": round(float(phi.mean()), 6),
                "positive_cases": int((phi > 1e-9).sum()),
                "negative_cases": int((phi < -1e-9).sum()),
            }
        return shap, vals[(1 << kf) - 1]

    shap_U, _ = exact_shapley(U0, frozen_w)
    shap_R, full_R = exact_shapley(R3, frozen_w)
    shap_V, full_V = exact_shapley(V, frozen_w)

    def r3_break(rr_eval, tup):
        _, _, _, _, _, _, E_r, grp_r, _, cls_r, _ = tup
        res = {"all": compare(rr_eval, E_r, grp_r)}
        for c in sorted(set(cls_r.tolist())):
            m = cls_r == c
            res[f"class_{c}"] = compare(rr_eval[m], E_r[m], [g for g, ok in zip(grp_r, m) if ok])
            res[f"class_{c}"]["n_views"] = int(m.sum())
        res["veto_triggered_0005"] = any(res[f"class_{c}"]["delta_mrr25"] < -0.005 for c in sorted(set(cls_r.tolist())))
        return res

    # Protected 2<->3 pair swap (top-1 locked)
    x23_U = pair_x(Z_U, st_U, 2)
    y23_U = np.array([1 if (b - a > 2 and y_U[a + 2]) else (0 if (b - a > 2 and y_U[a + 1]) else -1) for a, b in zip(st_U[:-1], st_U[1:])])
    oof_23_U = np.zeros(len(ids_U))
    w23_folds = []
    base_U = np.arange(df_U.height)
    for f in range(5):
        tr_ok = (fold_U != f) & (y23_U >= 0)
        wf = fit_pair(x23_U[tr_ok], y23_U[tr_ok].astype(float), l2=10.0)
        w23_folds.append(wf)
        te = fold_U == f
        oof_23_U[te] = rr_at_k(y_U, st_U, swap(base_U, st_U, 2, pair_on(x23_U, wf)), K)[te]
    w23_med = np.median(np.stack(w23_folds), axis=0)
    rr_23_R = rr_at_k(R3[3], R3[2], swap(np.arange(R3[0].height), R3[2], 2, pair_on(pair_x(R3[4], R3[2], 2), w23_med)), K)
    rr_23_V = rr_at_k(V[3], V[2], swap(np.arange(V[0].height), V[2], 2, pair_on(pair_x(V[4], V[2], 2), w23_med)), K)

    ts_file = HERE / "jev_policy.ts"
    synth_parity = run_synthetic_1511_parity(ts_file)
    real_q = []
    for idx in range(min(200, len(ids_U))):
        a, b = int(st_U[idx]), int(st_U[idx + 1])
        keys = df_U["cand_key"][a:b].to_list()
        if len(set(keys)) < len(keys):
            continue
        e5v = df_U["_e5"][a:b].to_numpy().tolist()
        feats = {c: [None if not np.isfinite(x) else float(x) for x in df_U[c][a:b].to_numpy()] for c in S_SIGNS}
        chans = {c: {"weight": float(frozen_w[next(fn for fn, cols in FAM.items() if c in cols)]), "sign": S_SIGNS[c]} for c in S_SIGNS}
        real_q.append({"id": str(ids_U[idx]), "keys": keys, "e5": e5v, "features": feats, "policy": {"action": "scoreWiderList", "channels": chans, "width": 25}})

    with tempfile.TemporaryDirectory() as td:
        fx_r, out_r = Path(td) / "real.json", Path(td) / "real_out.json"
        fx_r.write_text(json.dumps(real_q))
        subprocess.run(["node", "--experimental-strip-types", "--no-warnings", str(ts_file), str(fx_r), str(out_r)], check=True)
        ts_real_out = json.loads(out_r.read_text())

    mismatches_real = []
    for q, tout in zip(real_q, ts_real_out):
        e = np.array(q["e5"]); n = len(e); st1 = np.array([0, n])
        fmap = {k: np.array([np.nan if x is None else x for x in v], float) for k, v in q["features"].items()}
        s = zs(e, st1) + sum(c["weight"] * c["sign"] * zs(fmap[k], st1) for k, c in q["policy"]["channels"].items())
        if [q["keys"][j] for j in reorder(s, st1, 25)] != tout.get("order"):
            mismatches_real.append(q["id"])

    return {
        "utc": time.strftime("%FT%TZ", time.gmtime()),
        "input_dir": str(base),
        "frozen_jev_weights": frozen_w,
        "typescript_parity": {
            "synthetic_1511": synth_parity,
            "real_u0_queries_tested": len(real_q),
            "real_u0_mismatches": len(mismatches_real),
            "real_u0_exact_match": len(mismatches_real) == 0,
            "events_emitted_on_real_u0": sum(len(t.get("events", [])) for t in ts_real_out),
        },
        "jev_rerank": {
            "U0_oof": compare(oof_jev_U, E_U, grp_U),
            "R3DEV_transfer": r3_break(full_R, R3),
            "Set_V_transfer": compare(full_V, V[6], V[7]),
        },
        "protected_swap_2_3": {
            "U0_oof": compare(oof_23_U, E_U, grp_U),
            "R3DEV_transfer": r3_break(rr_23_R, R3),
            "Set_V_transfer": compare(rr_23_V, V[6], V[7]),
        },
        "shapley_explainability": {"U0": shap_U, "R3DEV": shap_R, "Set_V": shap_V},
        "generator_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
    }


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--verify", action="store_true", help="Recompute and assert exact parity with mod4_jev_ts_swap_proof.json")
    args = ap.parse_args()
    cfg = json.loads((HERE / "sim_inputs.json").read_text())
    proof_path = HERE / "mod4_jev_ts_swap_proof.json"
    fresh = compute_proof(cfg)
    if args.verify:
        recorded = json.loads(proof_path.read_text())
        for k in fresh:
            if k != "utc":
                assert fresh[k] == recorded[k], f"Mismatch in key {k}"
        print("VERIFY-OK: mod4_jev_ts_swap_proof.json reproduced byte-identically across all metrics.")
    else:
        proof_path.write_text(json.dumps(fresh, indent=2) + "\n")
        print(f"Wrote {proof_path}")


if __name__ == "__main__":
    main()
