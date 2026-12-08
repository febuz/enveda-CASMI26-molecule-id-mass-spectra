"""Rank complete candidate panels and explain each query using observed evidence."""

import argparse
import hashlib
import json
from pathlib import Path
import time

import lightgbm as lgb
import polars as pl

from apply_ranking import LOCK, apply_swaps, predict_swaps
from context_features import fit_shortlist, order_panel


def batch_rank(full, model, threshold, scored_shortlist=None):
    """Use one label-free policy for each candidate group and retain its original rows."""
    started = time.monotonic()
    if not full.height or full["baseline"].null_count() or full["dmax"].null_count():
        raise ValueError("A full panel needs finite baseline and direct evidence per candidate")
    if not full.select(pl.all_horizontal(pl.col("baseline").is_finite(), pl.col("dmax").is_finite()).all()).item():
        raise ValueError("Nonfinite baseline score or direct match")
    ordered = order_panel(full)
    selected = fit_shortlist(ordered) if scored_shortlist is None else scored_shortlist
    select_keys = selected.select("_group", "cand_key", "baseline_rank")
    verified = select_keys.join(ordered.select("_group", "cand_key", "baseline_rank"),
                                on=["_group", "cand_key"], how="left", suffix="_full", validate="1:1")
    if verified.filter(pl.col("baseline_rank_full").is_null() |
                       (pl.col("baseline_rank") != pl.col("baseline_rank_full"))).height:
        raise ValueError("The scoring shortlist and full candidate order differ")
    if selected["_group"].n_unique() != ordered["_group"].n_unique():
        raise ValueError("A query on the full panel lacks a scoring shortlist")
    swaps = predict_swaps(selected, model, threshold)
    ranked = apply_swaps(ordered, swaps)
    observation = (
        ordered.group_by("_group").agg(
            pl.col("cand_key").first().alias("original_first"),
            pl.col("dmax").first().alias("winner_dmax"),
            pl.col("dmax").max().alias("pool_max_dmax"),
            pl.len().alias("pool_size"))
        .join(selected.group_by("_group").len().rename({"len": "scored_candidates"}),
              on="_group", validate="1:1")
        .join(swaps.select("_group", "new_top", "advantage"), on="_group", how="left", validate="1:1")
        .with_columns(pl.coalesce("new_top", "original_first").alias("selected_first"),
                      pl.col("new_top").is_not_null().alias("swapped"))
        .with_columns(
            pl.when(pl.col("winner_dmax") >= LOCK).then(pl.lit("library_lock"))
            .when(pl.col("pool_max_dmax") >= 0.50).then(pl.lit("direct_witness_rank"))
            .otherwise(pl.lit("structure_rank")).alias("evidence_route"),
        )
        .drop("new_top").sort("_group")
    )
    if ranked.height != full.height:
        raise ValueError("Candidate count changed during rank assignment")
    receipt = {
        "groups": observation.height, "candidate_rows": full.height,
        "scored_rows": selected.height,
        "swaps": swaps.height, "threshold": threshold, "library_lock_dmax": LOCK,
        "evidence_routes": {name: {"queries": n, "swaps": m} for name, n, m in
                            observation.group_by("evidence_route").agg(pl.len(), pl.col("swapped").sum()).sort("evidence_route").iter_rows()},
        "seconds": round(time.monotonic() - started, 4),
    }
    return ranked, observation, receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--full-panel", required=True, type=Path)
    parser.add_argument("--shortlist", type=Path)
    parser.add_argument("--model", required=True, type=Path)
    parser.add_argument("--sha256", required=True)
    parser.add_argument("--threshold", required=True, type=float)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    observed = hashlib.sha256(args.model.read_bytes()).hexdigest()
    if observed != args.sha256:
        raise ValueError("Model hash differs from the training receipt")
    model = lgb.Booster(model_file=str(args.model))
    full = pl.read_parquet(args.full_panel)
    shortlist = pl.read_parquet(args.shortlist) if args.shortlist else None
    ranked, observation, receipt = batch_rank(full, model, args.threshold, shortlist)
    args.output.mkdir(parents=True, exist_ok=True)
    ranked.write_parquet(args.output / "ranking.parquet")
    observation.write_parquet(args.output / "decisions.parquet")
    (args.output / "batch_receipt.json").write_text(json.dumps({**receipt, "model_sha256": observed}, indent=2) + "\n")
    print(json.dumps(receipt))


if __name__ == "__main__":
    main()
