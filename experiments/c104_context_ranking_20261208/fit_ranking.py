"""Fit and evaluate a residual top-1 reranker on the frozen R3 candidate groups."""

import argparse
import hashlib
import json
import multiprocessing
from pathlib import Path
import time

import lightgbm as lgb
import numpy as np
import polars as pl

from case_trace import case_view, digest
from context_features import CONTEXT, REGULAR, prepare, rr_at_25


FOLDS = 4
ROUNDS = 120
WITNESS_THRESHOLDS = (0.10, 0.20, 0.30, 0.40, 0.50, 0.60, 0.70, 0.80, 1.01)
RANKER_THRESHOLDS = (0.0, 0.10, 0.20, 0.35, 0.50, 0.75, 1.0, 1.5, 2.0, 3.0, 100.0)
PARAMS = {
    "objective": "lambdarank", "metric": "ndcg", "ndcg_eval_at": [1, 5, 25],
    "num_leaves": 9, "max_depth": 4, "min_data_in_leaf": 45, "learning_rate": 0.04,
    "lambda_l2": 18.0, "lambdarank_truncation_level": 12, "verbosity": -1,
    "force_col_wise": True, "deterministic": True, "num_threads": 4, "seed": 20261208,
}


def fold_of(key):
    return int.from_bytes(hashlib.sha256(f"c104|{key}".encode()).digest()[:4], "big") % FOLDS


def fit(frame, columns):
    ordered = frame.filter(pl.col("label").any().over("_group")).sort("_group", "cand_key")
    counts = ordered.group_by("_group", maintain_order=True).len()["len"].to_numpy()
    data = lgb.Dataset(ordered.select(columns).to_numpy(), label=ordered["label"].cast(pl.Int8).to_numpy(),
                       group=counts, feature_name=list(columns))
    return lgb.train(PARAMS, data, num_boost_round=ROUNDS)


def with_predictions(frame, scores):
    return frame.with_columns(pl.Series("prediction", scores))


def decisions(matrix, score_name):
    leaders = matrix.filter(pl.col("baseline_rank") == 1).select(
        "_group", pl.col("cand_key").alias("leader"),
        pl.col(score_name).alias("leader_score"), pl.col("dmax").alias("leader_dmax")
    )
    choices = (matrix.sort(["_group", score_name, "baseline_rank", "cand_key"], descending=[False, True, False, False])
               .group_by("_group", maintain_order=True).first()
               .select("_group", pl.col("cand_key").alias("challenger"), "baseline_rank",
                       "label", pl.col(score_name).alias("raw_score"), "dmargin"))
    joined = choices.join(leaders, on="_group", how="inner", validate="1:1")
    advantage = pl.col("raw_score") - pl.col("leader_score")
    if score_name == "dmax":
        advantage = pl.min_horizontal(advantage, pl.col("dmargin"))
    return joined.with_columns(advantage.alias("advantage"))


def outcomes(roster, proposals, threshold):
    frame = roster.join(proposals, on="_group", how="left", validate="1:1")
    eligible = (pl.col("challenger") != pl.col("leader")) & (pl.col("leader_dmax") < 0.7)
    if threshold is not None:
        eligible &= pl.col("advantage") >= threshold
    change = eligible.fill_null(False)
    rank = (pl.when(change & pl.col("label")).then(1)
            .when(change & (pl.col("truth_rank_base") == 1)).then(pl.col("baseline_rank"))
            .otherwise(pl.col("truth_rank_base")))
    return frame.with_columns(change.alias("changed"), rank.alias("truth_rank"))


def metrics(values):
    rows = values.to_dicts()
    n = len(rows)
    wins = sum(r["truth_rank"] == 1 and r["truth_rank_base"] != 1 for r in rows)
    losses = sum(r["truth_rank_base"] == 1 and r["truth_rank"] != 1 for r in rows)
    deltas = [rr_at_25(r["truth_rank"]) - rr_at_25(r["truth_rank_base"]) for r in rows]
    return {
        "views": n, "identities": values["key"].n_unique(), "changed": int(values["changed"].sum()),
        "top1_base": sum(r["truth_rank_base"] == 1 for r in rows) / n,
        "top1": sum(r["truth_rank"] == 1 for r in rows) / n,
        "mrr_base": sum(rr_at_25(r["truth_rank_base"]) for r in rows) / n,
        "mrr25": sum(rr_at_25(r["truth_rank"]) for r in rows) / n,
        "mrr_delta": sum(deltas) / n, "top1_wins": wins, "top1_losses": losses,
        "top25_base": sum(r["truth_rank_base"] is not None and r["truth_rank_base"] <= 25 for r in rows) / n,
        "top25": sum(r["truth_rank"] is not None and r["truth_rank"] <= 25 for r in rows) / n,
    }


def bootstrap(values):
    rows = values.with_columns(pl.struct("truth_rank", "truth_rank_base").map_elements(
        lambda row: rr_at_25(row["truth_rank"]) - rr_at_25(row["truth_rank_base"]),
        return_dtype=pl.Float64,
    ).alias("delta")).group_by("key").agg(pl.len().alias("views"), pl.col("delta").sum()).sort("key")
    rng = np.random.default_rng(20261208)
    draws = rng.integers(0, rows.height, size=(2000, rows.height))
    counts = rows["views"].to_numpy()[draws].sum(axis=1)
    delta = rows["delta"].to_numpy()[draws].sum(axis=1) / counts
    return np.quantile(delta, [0.025, 0.975]).tolist()


def select_threshold(roster, proposals, grid):
    best = None
    ranked = []
    for threshold in grid:
        results = outcomes(roster, proposals, threshold)
        all_metrics = metrics(results)
        c1 = metrics(results.filter(pl.col("cls") == "class1"))
        allowable_losses = c1["top1_base"] * c1["views"] * 0.01
        feasible = c1["mrr_delta"] >= -0.002 and c1["top1_losses"] <= allowable_losses + 1e-10
        ranked.append({"threshold": threshold, "allowed": feasible, "all": all_metrics, "class1": c1})
        if feasible:
            score = (all_metrics["mrr_delta"], threshold)
            if best is None or score > best:
                best = score
    if best is None:
        raise ValueError("The grid must include a no-change outcome")
    return best[1], ranked


def run(matrix, roster, root, output):
    start = time.monotonic()
    r3train = matrix.filter(pl.col("cohort") == "R3TRAIN")
    dev = matrix.filter(pl.col("cohort") == "R3DEV")
    train_roster = roster.filter(pl.col("cohort") == "R3TRAIN")
    dev_roster = roster.filter(pl.col("cohort") == "R3DEV")
    if set(r3train["key"]) & set(dev["key"]):
        raise ValueError("Cross-cohort identity exposure")
    folds = {k: fold_of(k) for k in set(r3train["key"])}
    r3train = r3train.with_columns(pl.col("key").replace_strict(folds, return_dtype=pl.UInt8).alias("fold"))
    c1 = root / "runs/c1_residual_20261201/prepared"
    case_id = case_view(c1, "class1", 4)["gid"]
    known = (pl.scan_parquet(sorted(c1.glob("p??.parquet"))).filter(pl.col("_group") == case_id)
             .select("cand_key").sort("cand_key").collect()["cand_key"])
    pseudonyms = {key: f"k{i}" for i, key in enumerate(known, 1)}
    report = {
        "scope": "R3TRAIN identity-grouped OOF and comparison on the previously used, fit-disjoint R3DEV",
        "protected_holdout_accessed": False, "matrix_rows": matrix.height,
        "training_identities": r3train["key"].n_unique(), "evaluation_identities": dev["key"].n_unique(),
        "candidate_rule": "E0 top12 plus up to six positive-dmax witnesses. Preserve ranks except the selected top-1 swap.",
        "shortlist_truth_retention": (dev.filter("label")["_group"].n_unique() /
                                       dev_roster.filter(pl.col("truth_rank_base").is_not_null()).height),
        "arms": {},
    }
    for arm, features in (("measured", None), ("panel", REGULAR), ("acquisition", REGULAR + CONTEXT)):
        preds = []
        if not features:
            oof_proposals = decisions(r3train, "dmax")
            dev_proposals = decisions(dev, "dmax")
            grid = WITNESS_THRESHOLDS
        else:
            for fold in range(FOLDS):
                validation = r3train.filter(pl.col("fold") == fold)
                model = fit(r3train.filter(pl.col("fold") != fold), features)
                preds.append(with_predictions(validation, model.predict(validation.select(features).to_numpy())))
            oof_proposals = decisions(pl.concat(preds), "prediction")
            model = fit(r3train, features)
            model_path = output / f"{arm}.lgb.txt"
            model.save_model(str(model_path))
            dev_proposals = decisions(with_predictions(dev, model.predict(dev.select(features).to_numpy())), "prediction")
            grid = RANKER_THRESHOLDS
        threshold, sweep = select_threshold(train_roster, oof_proposals, grid)
        dev_runs = {}
        for variant, level in (("guarded", threshold), ("diagnostic", grid[0])):
            result = outcomes(dev_roster, dev_proposals, level)
            example = result.filter(pl.col("_group") == case_id).to_dicts()[0]
            dev_runs[variant] = {
                "overall": metrics(result), "paired_ci95": bootstrap(result),
                "classes": {kind: {**metrics(frame), "paired_ci95": bootstrap(frame)}
                            for (kind,), frame in result.group_by("cls")},
                "case": {"truth_rank": example["truth_rank"], "old_truth_rank": example["truth_rank_base"],
                         "chosen_top1": pseudonyms[(example["challenger"] if example["changed"] else example["leader"])],
                         "challenger": pseudonyms[example["challenger"]], "advantage": example["advantage"],
                         "changed": example["changed"]},
            }
        report["arms"][arm] = {"threshold": threshold, "train_oof_sweep": sweep,
                               "feature_names": list(features) if features else ["dmax", "dmargin"],
                               "r3dev": dev_runs}
        if features:
            report["arms"][arm]["model_sha256"] = digest(model_path)
            report["arms"][arm]["top_feature_gain"] = sorted(zip(features, model.feature_importance("gain").tolist()),
                                                           key=lambda row: -row[1])[:12]
        print(arm, threshold, dev_runs["guarded"]["overall"], dev_runs["guarded"]["case"], flush=True)
    evidence = dev.filter((pl.col("_group") == case_id) & pl.col("cand_key").is_in(
        [key for key, name in pseudonyms.items() if name in {"k350", "k500"}]
    )).select("cand_key", *REGULAR, *CONTEXT).to_dicts()
    report["case_features"] = {pseudonyms[item.pop("cand_key")]: item for item in evidence}
    report["elapsed_fit_seconds"] = round(time.monotonic() - start, 3)
    (output / "ranking_report.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument("--train", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    if args.resume:
        matrix = pl.read_parquet(args.output / "candidate_features.parquet")
        roster = pl.read_parquet(args.output / "roster.parquet")
    else:
        matrix, roster = prepare(args.root, args.train, args.output, args.workers)
    print(f"Features ready for {matrix.height} candidate rows and {roster.height} ranking groups.", flush=True)
    run(matrix, roster, args.root, args.output)


if __name__ == "__main__":
    multiprocessing.set_start_method("spawn")
    main()
