"""Verify the frozen ranker on a label-free matrix and compare to the training receipt."""

import argparse
import hashlib
import json
import math
from pathlib import Path
import time

import lightgbm as lgb
import polars as pl

from apply_ranking import apply_swaps, predict_swaps


def rr_at_25(rank):
    return 1.0 / rank if rank is not None and 1 <= rank <= 25 else 0.0


def verify(dataset):
    started = time.monotonic()
    manifest = json.loads((dataset / "manifest.json").read_text())
    for name, sha in manifest["files"].items():
        if hashlib.sha256((dataset / name).read_bytes()).hexdigest() != sha:
            raise ValueError(f"{name} differs from the frozen fixture")
    model_path = dataset / "panel.lgb.txt"
    if manifest["files"][model_path.name] != manifest["model_sha256"]:
        raise ValueError("Wrong model referenced in fixture")
    model = lgb.Booster(model_file=str(model_path))
    threshold = manifest["threshold"]
    recorded_case = {}
    for kind in ("e5", "e0"):
        source = pl.read_parquet(dataset / f"case_{kind}_full.parquet")
        shortlist = pl.read_parquet(dataset / f"case_{kind}_shortlist.parquet")
        inferred = apply_swaps(source, predict_swaps(shortlist, model, threshold))
        if inferred.height != 522 or set(inferred["cand_key"]) != set(source["cand_key"]):
            raise ValueError("The exact case lost candidate rows during inference")
        recorded_case[kind] = {
            "candidates": inferred.height,
            "original_first": source.filter(pl.col("baseline_rank") == 1)["cand_key"].item(),
            "new_first": inferred.filter(pl.col("rank") == 1)["cand_key"].item(),
            "original_reference_rank": source.filter(pl.col("cand_key") == "k350")["baseline_rank"].item(),
            "new_reference_rank": inferred.filter(pl.col("cand_key") == "k350")["rank"].item(),
        }

    matrix = pl.read_parquet(dataset / "r3dev_shortlist.parquet")
    if set(matrix.columns) & {"label", "truth_candidate", "truth_rank_base"}:
        raise ValueError("The inference matrix includes evaluation data")
    swaps = predict_swaps(matrix, model, threshold)
    labels = pl.read_parquet(dataset / "r3dev_evaluation.parquet")
    paired = labels.join(swaps, on="_group", how="left", validate="1:1").to_dicts()
    before = [row["truth_rank_base"] for row in paired]
    after = [
        1 if row["new_top"] is not None and row["new_top"] == row["truth_candidate"]
        else row["challenger_rank"] if row["new_top"] is not None and row["truth_rank_base"] == 1
        else row["truth_rank_base"]
        for row in paired
    ]
    n = len(paired)
    rows = {
        "views": n, "changed": swaps.height,
        "top1_wins": sum(new == 1 and old != 1 for old, new in zip(before, after, strict=True)),
        "top1_losses": sum(old == 1 and new != 1 for old, new in zip(before, after, strict=True)),
        "mrr_base": sum(map(rr_at_25, before)) / n, "mrr25": sum(map(rr_at_25, after)) / n,
    }
    for key, value in rows.items():
        if not math.isclose(value, manifest["expected"][key], abs_tol=1e-12):
            raise ValueError(f"Result {key} {value!r} disagrees with training receipt")
    return {"case": recorded_case, "r3dev": rows, "model_sha256": manifest["model_sha256"],
            "threshold": threshold, "lightgbm": lgb.__version__, "polars": pl.__version__,
            "elapsed_seconds": round(time.monotonic() - started, 4)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", required=True, type=Path)
    parser.add_argument("--output", type=Path, default=Path("ranking_inference_receipt.json"))
    args = parser.parse_args()
    proof = verify(args.dataset)
    args.output.write_text(json.dumps(proof, indent=2) + "\n")
    print(json.dumps(proof))


if __name__ == "__main__":
    main()
