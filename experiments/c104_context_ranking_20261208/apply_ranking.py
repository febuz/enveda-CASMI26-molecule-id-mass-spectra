"""Label-free inference for an R3 residual ranker with a two-position swap."""

import argparse
import hashlib
import math
from pathlib import Path

import lightgbm as lgb
import numpy as np
import polars as pl


PAIR = ("_group", "cand_key")
LOCK = 0.70


def predict_swaps(shortlist, model, threshold):
    """Return one keyed instruction for each group that passes the gate."""
    if not math.isfinite(threshold):
        raise ValueError("A finite decision threshold is required")
    features = model.feature_name()
    if any(name in {"label", "key", "truth_rank_base", "cohort", "_group", "cand_key"}
           or name.startswith("truth_") for name in features):
        raise ValueError("The model expects evidence that is unavailable during inference")
    if set([*PAIR, "baseline_rank", "dmax", *features]) - set(shortlist.columns):
        raise ValueError("Incomplete inference feature matrix")
    if shortlist.select(pl.struct(*PAIR).is_duplicated().any()).item():
        raise ValueError("Duplicate candidate key within a ranking group")
    scores = model.predict(shortlist.select(features).to_numpy(), num_threads=4)
    if not np.all(np.isfinite(scores)):
        raise ValueError("The ranker returned missing or infinite scores")
    scored = shortlist.select(*PAIR, "baseline_rank", "dmax").with_columns(pl.Series("score", scores))
    leaders = scored.filter(pl.col("baseline_rank") == 1).select(
        "_group", pl.col("cand_key").alias("previous_top"),
        pl.col("score").alias("previous_score"), pl.col("dmax").alias("previous_direct"),
    )
    if leaders.height != scored["_group"].n_unique() or leaders["_group"].n_unique() != leaders.height:
        raise ValueError("The shortlist needs exactly one baseline winner per group")
    challengers = (
        scored.sort(["_group", "score", "baseline_rank", "cand_key"], descending=[False, True, False, False])
        .group_by("_group", maintain_order=True).first()
        .select("_group", pl.col("cand_key").alias("new_top"),
                pl.col("baseline_rank").alias("challenger_rank"), pl.col("score").alias("new_score"))
    )
    return (challengers.join(leaders, on="_group", validate="1:1")
            .with_columns((pl.col("new_score") - pl.col("previous_score")).alias("advantage"))
            .filter((pl.col("new_top") != pl.col("previous_top")) &
                    (pl.col("previous_direct") < LOCK) & (pl.col("advantage") >= threshold))
            .sort("_group"))


def apply_swaps(full_panel, swaps):
    """Apply swaps to the same candidate identities while retaining their row payload."""
    required = {*PAIR, "baseline_rank"}
    if required - set(full_panel.columns):
        raise ValueError("Missing original ranking columns")
    duplicate = full_panel.select(pl.struct("_group", "cand_key").is_duplicated().any()).item()
    repeated_positions = full_panel.select(pl.struct("_group", "baseline_rank").is_duplicated().any()).item()
    if duplicate or repeated_positions:
        raise ValueError("Duplicate full-panel candidate or position")
    expected = pl.concat([
        swaps.select("_group", pl.col("new_top").alias("cand_key"), pl.col("challenger_rank").alias("expected")),
        swaps.select("_group", pl.col("previous_top").alias("cand_key"), pl.lit(1.0).alias("expected"))
    ], how="vertical_relaxed")
    checked = expected.join(full_panel.select(*PAIR, "baseline_rank"), on=list(PAIR), how="left", validate="1:1")
    if checked.filter(pl.col("baseline_rank").is_null() | (pl.col("baseline_rank") != pl.col("expected"))).height:
        raise ValueError("A swap was calculated on a different candidate ordering")
    moves = pl.concat([
        swaps.select("_group", pl.col("new_top").alias("cand_key"), pl.lit(1).alias("_new_rank")),
        swaps.select("_group", pl.col("previous_top").alias("cand_key"), pl.col("challenger_rank").alias("_new_rank")),
    ], how="vertical_relaxed")
    combined = full_panel.join(moves, on=list(PAIR), how="left", validate="1:1")
    return (combined.with_columns(pl.coalesce("_new_rank", "baseline_rank").cast(pl.UInt32).alias("rank"))
            .drop("_new_rank").sort("_group", "rank"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--shortlist", type=Path, required=True)
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--sha256", required=True, help="Expected model SHA-256 from the training receipt")
    parser.add_argument("--threshold", type=float, required=True)
    parser.add_argument("--output", type=Path, required=True, help="Parquet output")
    parser.add_argument("--full-panel", type=Path, help="Optional original panel to apply the keyed swaps to")
    args = parser.parse_args()
    if hashlib.sha256(args.model.read_bytes()).hexdigest() != args.sha256:
        raise ValueError("Model file differs from its training receipt")
    model = lgb.Booster(model_file=str(args.model))
    swaps = predict_swaps(pl.read_parquet(args.shortlist), model, args.threshold)
    result = apply_swaps(pl.read_parquet(args.full_panel), swaps) if args.full_panel else swaps
    result.write_parquet(args.output)


if __name__ == "__main__":
    main()
