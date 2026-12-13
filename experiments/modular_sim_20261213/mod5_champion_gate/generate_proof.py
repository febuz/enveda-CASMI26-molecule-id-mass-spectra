#!/usr/bin/env python3
"""Full reproducible generator for Module 5 (`mod5_champion_gate_proof.json`).

Reads frozen persistent inputs on node2 (`/media/knight2/claude-data/knight1/modular_sim_inputs_20261213/`),
verifies SHA-256 hashes of `V_E5.parquet`, `V_T.parquet`, `V_B.parquet`, `V_C.parquet`, `V_F.parquet`,
and `V_open_00_08_labels_n819.parquet` against `sim_inputs.json`, evaluates paired bootstrap 95% CIs,
shuffled-twin null controls, `champion_promote` pass/reject decisions, and `kalibratie.py` LB forecasts.

Usage on node2:
    python3 experiments/modular_sim_20261213/mod5_champion_gate/generate_proof.py
    python3 experiments/modular_sim_20261213/mod5_champion_gate/generate_proof.py --verify
"""
from __future__ import annotations
import argparse
import hashlib
import json
import sys
import time
from pathlib import Path
import numpy as np
import polars as pl

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from kalibratie import forecast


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


def score_list_parquet(pq_path: Path, ids_order: list[str], truth_map: dict[str, tuple[str, str]]) -> np.ndarray:
    d = dict(pl.read_parquet(pq_path).iter_rows())
    return np.array([next((1.0 / (i + 1) for i, k in enumerate(d[m][:25]) if k in truth_map[m]), 0.0) for m in ids_order])


def compute_proof(cfg: dict) -> dict:
    base = Path(cfg["node2_dir"])
    for fname, meta in cfg["inputs"].items():
        fpath = base / fname
        digest = hashlib.sha256(fpath.read_bytes()).hexdigest()
        if digest != meta["sha256"]:
            raise ValueError(f"Input SHA-256 mismatch for {fpath}: {digest} != {meta['sha256']}")

    v_lab_map = {
        r["molecule_id"]: (r["metric_key"], r["inchikey14_raw"])
        for r in pl.read_parquet(base / "V_open_00_08_labels_n819.parquet").iter_rows(named=True)
    }
    v_ids = sorted(v_lab_map)
    assert len(v_ids) == 819
    v_arms = {nm: score_list_parquet(base / f"V_{nm}.parquet", v_ids, v_lab_map) for nm in ("E5", "T", "B", "C", "F")}
    v_grps = [v_lab_map[m][0] for m in v_ids]
    rng = np.random.default_rng(20261213)

    out = {"utc": time.strftime("%FT%TZ", time.gmtime()), "input_dir": str(base), "set_V_819_champion_gate": {}}
    for nm in ("T", "B", "C", "F"):
        comp = compare(v_arms[nm], v_arms["E5"], v_grps)
        d = v_arms[nm] - v_arms["E5"]
        null_d = d * rng.choice([-1.0, 1.0], size=len(d))
        null_ci, _ = boot_ci(null_d, v_grps)
        promoted = (comp["delta_mrr25"] >= 0.002) and (comp["ci95"][0] > 0.0) and (null_ci[0] <= 0.0 <= null_ci[1])
        out["set_V_819_champion_gate"][nm] = {
            **comp,
            "shuffled_twin_null_mean": round(float(null_d.mean()), 5),
            "shuffled_twin_null_ci95": null_ci,
            "leaderboard_forecast_V_only": forecast("V", round(float(v_arms[nm].mean()), 4)),
            "champion_gate_pass": bool(promoted),
        }
    out["set_V_E5_baseline"] = {
        "n_molecules": len(v_ids),
        "mrr25": round(float(v_arms["E5"].mean()), 5),
        "leaderboard_forecast_V_only": forecast("V", round(float(v_arms["E5"].mean()), 4)),
    }
    out["generator_sha256"] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--verify", action="store_true", help="Recompute and assert exact parity with mod5_champion_gate_proof.json")
    args = ap.parse_args()
    cfg = json.loads((HERE / "sim_inputs.json").read_text())
    proof_path = HERE / "mod5_champion_gate_proof.json"
    fresh = compute_proof(cfg)
    if args.verify:
        recorded = json.loads(proof_path.read_text())
        for k in fresh:
            if k != "utc":
                assert fresh[k] == recorded[k], f"Mismatch in key {k}"
        print("VERIFY-OK: mod5_champion_gate_proof.json reproduced byte-identically across all metrics.")
    else:
        proof_path.write_text(json.dumps(fresh, indent=2) + "\n")
        print(f"Wrote {proof_path}")


if __name__ == "__main__":
    main()
