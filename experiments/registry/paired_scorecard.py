"""Paired ranking scorecard for a frozen CASMI candidate panel.

Input columns: key, cls, cond, model, mrr25, top1, recall25. Every model
must have the same identities, classes and clean/perturbed conditions.
This measures ranking on the supplied panel; it does not estimate the Kaggle
leaderboard and does not calculate fingerprint RMSE without probabilities.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import polars as pl

KEY = ["key", "cls", "cond"]
METRICS = ["mrr25", "top1", "recall25"]


def _mean(values: np.ndarray) -> float:
    return float(np.mean(values))


def _paired_ci(delta: np.ndarray, seed: int, repetitions: int) -> list[float]:
    if len(delta) < 2:
        return [float("nan"), float("nan")]
    rng = np.random.default_rng(seed)
    samples = rng.integers(0, len(delta), size=(repetitions, len(delta)))
    means = delta[samples].mean(axis=1)
    return [float(v) for v in np.quantile(means, [0.025, 0.975])]


def score(path: Path, baseline: str, candidate: str, repetitions: int = 4000) -> dict:
    frame = pl.read_parquet(path, columns=KEY + ["model"] + METRICS)
    if frame.null_count().to_numpy().sum() or frame.height == 0:
        raise ValueError("Missing data in the scorecard input")
    frame = frame.filter(pl.col("model").is_in([baseline, candidate]))
    counts = frame.group_by(KEY + ["model"]).len()
    if counts.filter(pl.col("len") != 1).height:
        raise ValueError("A model has duplicated identity/class/condition rows")
    a = frame.filter(pl.col("model") == baseline).drop("model")
    b = frame.filter(pl.col("model") == candidate).drop("model")
    joined = a.join(b, on=KEY, how="inner", suffix="_new").sort(KEY)
    if a.height != b.height or joined.height != a.height:
        raise ValueError("Models have different identity/class/condition panels")
    conditions = set(frame["cond"].to_list())
    if conditions != {"clean", "perturbed"}:
        raise ValueError(f"Expected clean and perturbed, got {sorted(conditions)}")
    if joined.filter(pl.col("mrr25") < 0).height or joined.filter(pl.col("mrr25_new") > 1).height:
        raise ValueError("MRR outside [0,1]")
    sha = hashlib.sha256(path.read_bytes()).hexdigest()
    result = {
        "input": path.name,
        "input_sha256": sha,
        "baseline": baseline,
        "candidate": candidate,
        "identities": joined["key"].n_unique(),
        "rows": joined.height,
        "scope": "supplied panel; not official leaderboard",
        "fingerprint_rmse": None,
        "fingerprint_rmse_reason": "No per-bit probability and truth vectors in this ranking panel",
        "cells": [],
    }
    for cls in sorted(set(joined["cls"].to_list())):
        for cond in ("clean", "perturbed"):
            cell = joined.filter((pl.col("cls") == cls) & (pl.col("cond") == cond))
            if not cell.height:
                continue
            record = {"cls": cls, "cond": cond, "n": cell.height, "metrics": {}}
            for metric in METRICS:
                old = cell[metric].to_numpy()
                new = cell[metric + "_new"].to_numpy()
                delta = new - old
                record["metrics"][metric] = {
                    "baseline": _mean(old),
                    "candidate": _mean(new),
                    "delta": _mean(delta),
                    "paired_bootstrap_95": _paired_ci(delta, 20261122, repetitions),
                }
            result["cells"].append(record)
    # Perturbation loss is paired within each model and identity/class. A
    # positive candidate-minus-baseline value means greater robustness.
    wide = joined.pivot(index=["key", "cls"], on="cond", values=["mrr25", "mrr25_new"])
    required = {"mrr25_clean", "mrr25_perturbed", "mrr25_new_clean", "mrr25_new_perturbed"}
    if not required.issubset(wide.columns) or wide.height * 2 != joined.height:
        raise ValueError("Incomplete clean/perturbed pairs")
    old_loss = wide["mrr25_perturbed"].to_numpy() - wide["mrr25_clean"].to_numpy()
    new_loss = wide["mrr25_new_perturbed"].to_numpy() - wide["mrr25_new_clean"].to_numpy()
    by_identity = (wide.with_columns(pl.Series("old_loss", old_loss),
                                     pl.Series("new_loss", new_loss))
                   .group_by("key").agg(pl.col("old_loss").mean(),
                                        pl.col("new_loss").mean()).sort("key"))
    identity_old = by_identity["old_loss"].to_numpy()
    identity_new = by_identity["new_loss"].to_numpy()
    result["robustness"] = {
        "n_identity": by_identity.height,
        "n_identity_class_pairs": wide.height,
        "aggregation": "equal weight per identity; mean across available classes within identity",
        "baseline_perturbed_minus_clean": _mean(identity_old),
        "candidate_perturbed_minus_clean": _mean(identity_new),
        "delta": _mean(identity_new - identity_old),
        "paired_bootstrap_95": _paired_ci(identity_new - identity_old, 20261123, repetitions),
    }
    return result


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--baseline", required=True)
    parser.add_argument("--candidate", required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--bootstrap", type=int, default=4000)
    args = parser.parse_args()
    if args.baseline == args.candidate or args.bootstrap < 100:
        raise ValueError("Choose distinct models and at least 100 bootstrap draws")
    report = score(args.input, args.baseline, args.candidate, args.bootstrap)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2))
    print(json.dumps({"out": str(args.out), "rows": report["rows"],
                      "robustness_delta": report["robustness"]["delta"]}))


if __name__ == "__main__":
    main()
