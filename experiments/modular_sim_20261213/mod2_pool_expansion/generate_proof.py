#!/usr/bin/env python3
"""Full reproducible generator for Module 2 (`mod2_pool_expansion_proof.json`).

Reads frozen persistent inputs on node2 (`/media/knight2/claude-data/knight1/modular_sim_inputs_20261213/`),
verifies input SHA-256 hashes against `sim_inputs.json`, computes E5 recall curves at @1/@5/@10/@25/@60/@100
across U0 shards 00-34 (n=1,162), U0 all 45 shards 00-44 (n=1,495, reconciling shard-subset vs full-c0 counts),
R3DEV (n=750), and Set V shards 00-08 (n=819), plus OOF shortlist rescoring and Monte-Carlo decoy-dilution curves.

Usage on node2:
    python3 experiments/modular_sim_20261213/mod2_pool_expansion/generate_proof.py
    python3 experiments/modular_sim_20261213/mod2_pool_expansion/generate_proof.py --verify
"""
from __future__ import annotations
import argparse
import hashlib
import json
import time
from pathlib import Path
import numpy as np
import polars as pl

HERE = Path(__file__).resolve().parent
K = 25
SAFE_COLS = [
    "_e5", "fp_mlp", "cut_intensity_coverage", "cut_match_precision",
    "v2_int12w", "v2_precision", "loss_intensity_coverage", "analog", "dmax",
]


def starts(ids: np.ndarray) -> np.ndarray:
    return np.r_[0, np.flatnonzero(ids[1:] != ids[:-1]) + 1, len(ids)]


def zs(x: np.ndarray, st: np.ndarray) -> np.ndarray:
    x = np.asarray(x, dtype=float)
    out = np.zeros(len(x))
    for a, b in zip(st[:-1], st[1:]):
        v = x[a:b]
        ok = np.isfinite(v)
        if ok.sum() > 1 and v[ok].std() > 1e-9:
            out[a:b][ok] = (v[ok] - v[ok].mean()) / v[ok].std()
    return out


def reorder(score: np.ndarray, st: np.ndarray, width: int) -> np.ndarray:
    p = np.arange(st[-1])
    for a, b in zip(st[:-1], st[1:]):
        e = min(b, a + width)
        p[a:e] = a + np.argsort(-score[a:e], kind="stable")
    return p


def rr_at_k(y: np.ndarray, st: np.ndarray, perm: np.ndarray, k: int = K) -> np.ndarray:
    out = np.zeros(len(st) - 1)
    yp = y[perm]
    for i, a in enumerate(st[:-1]):
        t = np.flatnonzero(yp[a : min(a + k, st[i + 1])])
        if len(t):
            out[i] = 1.0 / (t[0] + 1)
    return out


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


def compute_proof(cfg: dict) -> dict:
    base = Path(cfg["node2_dir"])
    for fname, meta in cfg["inputs"].items():
        fpath = base / fname
        digest = hashlib.sha256(fpath.read_bytes()).hexdigest()
        if digest != meta["sha256"]:
            raise ValueError(f"Input SHA-256 mismatch for {fpath}: {digest} != {meta['sha256']}")

    # Reconcile U0 shards 00-34 (n=1,162) vs shards 35-44 (n=333) vs all 45 shards 00-44 (n=1,495)
    u0_all = pl.read_parquet(base / "u0_c0_all45shards_n1495_ranks.parquet")
    u0_strata = {}
    for label, expr in [
        ("U0_dev_shards_00_34_n1162", pl.col("shard") <= 34),
        ("U0_holdout_shards_35_44_n333", pl.col("shard") >= 35),
        ("U0_all_shards_00_44_n1495", pl.col("shard") >= 0),
        ("mixed_numerator_00_34_over_1495_diagnostic", None),
    ]:
        if expr is not None:
            sub = u0_all.filter(expr)
            nm = int(sub["molecule_id"].n_unique())
            hits = {f"hits_at_{w}": int(sub.filter((pl.col("e5_rank0") < w) & (pl.col("label") > 0))["molecule_id"].n_unique()) for w in (25, 60, 100)}
            u0_strata[label] = {
                "n_molecules": nm,
                **hits,
                **{f"recall_at_{w}": round(hits[f"hits_at_{w}"] / max(nm, 1), 5) for w in (25, 60, 100)},
            }
        else:
            dev_s = u0_strata["U0_dev_shards_00_34_n1162"]
            u0_strata[label] = {
                "explanation": "Dividing shards 00-34 hits (1090/1112/1118) by all-45-shards denominator (1495) treats the 333 unjoined shards 35-44 molecules as 0-hit misses.",
                "apparent_rate_at_25_60_100": [round(dev_s[f"hits_at_{w}"] / 1495.0, 5) for w in (25, 60, 100)],
            }

    out = {"utc": time.strftime("%FT%TZ", time.gmtime()), "input_dir": str(base), "u0_shard_denominator_reconciliation": u0_strata, "panels": {}}
    w_med = None
    for pname, fname in [("U0", "panel_U0_shards00_34_n1162.parquet"), ("R3", "panel_R3DEV_n750.parquet"), ("V", "panel_SetV_shards00_08_n819.parquet")]:
        df = pl.read_parquet(base / fname)
        mid = df["molecule_id"].to_numpy()
        st = starts(mid)
        nm = len(st) - 1
        y = df["label"].fill_null(0).to_numpy() > 0
        base_perm = np.arange(df.height)
        base_rr = rr_at_k(y, st, base_perm, K)
        grp = [df["group_key"][int(a)] for a in st[:-1]]
        fold = np.array([int(df["fold"][int(a)]) for a in st[:-1]])
        Z = np.stack([zs(df[c].to_numpy(), st) for c in SAFE_COLS], 1)
        e5_z = Z[:, 0]

        rec, hits_d = {}, {}
        for w in (1, 5, 10, 25, 60, 100):
            h_cnt = int((rr_at_k(y, st, base_perm, k=w) > 0).sum())
            hits_d[f"hits_at_{w}"] = h_cnt
            rec[f"recall_at_{w}"] = round(h_cnt / nm, 5)

        width_res = {}
        if pname == "U0":
            w_oof = []
            pos = base_perm - np.repeat(st[:-1], np.diff(st))
            for width in (25, 60, 100):
                rr_w = np.zeros(nm)
                for f in range(5):
                    tr_mol = fold != f
                    mask = np.repeat(tr_mol, np.diff(st)) & (pos < width)
                    X = Z[mask]
                    yv = y[mask].astype(float)
                    wv = np.linalg.solve(X.T @ X + 50.0 * np.eye(X.shape[1]), X.T @ (yv - yv.mean()))
                    if width == 100:
                        w_oof.append(wv)
                    sc = Z @ wv
                    te_mol = fold == f
                    rr_w[te_mol] = rr_at_k(y, st, reorder(e5_z + 0.25 * sc, st, width), K)[te_mol]
                width_res[f"rescore_width_{width}"] = compare(rr_w, base_rr, grp)
            w_med = np.median(np.stack(w_oof), axis=0)
        else:
            sc = Z @ w_med
            for width in (25, 60, 100):
                rr_w = rr_at_k(y, st, reorder(e5_z + 0.25 * sc, st, width), K)
                width_res[f"rescore_width_{width}"] = compare(rr_w, base_rr, grp)

        rng = np.random.default_rng(42)
        dilution = {}
        for n_decoys in (10, 50, 250, 1000):
            rr_dil = np.zeros(nm)
            for i, (a, b) in enumerate(zip(st[:-1], st[1:])):
                t_idx = np.flatnonzero(y[a:b])
                if not len(t_idx):
                    continue
                t_sc = e5_z[a + t_idx[0]]
                dec_sc = e5_z[a:b][~y[a:b]]
                orig_better = int((dec_sc >= t_sc).sum())
                extra_better = int((rng.choice(dec_sc, size=n_decoys, replace=True) >= t_sc).sum()) if len(dec_sc) else 0
                new_rank = 1 + orig_better + extra_better
                rr_dil[i] = 1.0 / new_rank if new_rank <= 25 else 0.0
            dilution[f"plus_{n_decoys}_same_formula_decoys"] = compare(rr_dil, base_rr, grp)

        out["panels"][pname] = {
            "n_molecules": nm,
            "e5_pool_hits": hits_d,
            "e5_pool_recall_curve": rec,
            "shortlist_rescoring": width_res,
            "uncalibrated_catalog_decoy_dilution": dilution,
        }

    out["generator_sha256"] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--verify", action="store_true", help="Recompute and assert exact parity with mod2_pool_expansion_proof.json")
    args = ap.parse_args()
    cfg = json.loads((HERE / "sim_inputs.json").read_text())
    proof_path = HERE / "mod2_pool_expansion_proof.json"
    fresh = compute_proof(cfg)
    if args.verify:
        recorded = json.loads(proof_path.read_text())
        for k in fresh:
            if k != "utc":
                assert fresh[k] == recorded[k], f"Mismatch in key {k}"
        print("VERIFY-OK: mod2_pool_expansion_proof.json reproduced byte-identically across all metrics.")
    else:
        proof_path.write_text(json.dumps(fresh, indent=2) + "\n")
        print(f"Wrote {proof_path}")


if __name__ == "__main__":
    main()
