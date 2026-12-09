"""Rebuild the four C1-04 stage inputs that can be recovered from local drivers."""

import argparse
import json
from pathlib import Path
import sys

import lightgbm as lgb
import numpy as np
import polars as pl
import torch

from case_trace import case_view, digest


EXPERTS = {
    "P": ("casmi26-audit-v4-analysis", "Rplusfp", 0.40),
    "B": ("casmi26-h2e-rkfix", "E_bal", 0.20),
    "S": ("casmi26-h2e-rkfix", "E_spec", 0.15),
    "R4b": ("casmi26-h2g-regularized-ranker", "R4_extratrees_bal", 0.10),
    "R4s": ("casmi26-h2g-regularized-ranker", "R4_extratrees_spec", 0.15),
}


def replay(root, train, fpnet_dir, trace, panel_output=None):
    r3 = root / "runs/r3"
    sys.path[:0] = [str(r3 / "src"), str(r3 / "code")]
    from analyze_v3 import with_gid
    from analyze_h2b import prep_panel
    from corrected_panels import fix_rk
    from r3_e5_retrain import s1d_v7
    from score_v24_holdout import add_m1

    c1 = root / "runs/c1_residual_20261201/prepared"
    view = trace.get("view") or case_view(c1, "class1", 4)
    filters = (
        (pl.col("mid") == view["mid"]) & (pl.col("cls") == view["cls"])
        & (pl.col("cond") == view["cond"]) & (pl.col("catv") == view["catv"])
    )
    raw = pl.scan_parquet(sorted(r3.glob("panels/p*/panels/*.parquet"))).filter(filters).collect()
    raw = with_gid(raw)
    group = (pl.scan_parquet(sorted(r3.glob("panels/p*/groups_train*.parquet")))
             .filter(pl.col("mid") == view["mid"]).select("mid", "rows").collect())
    group_ids = dict(group.iter_rows())
    torch.set_num_threads(4)
    torch.backends.mha.set_fastpath_enabled(False)
    prior = np.load(c1 / "fixed_bit_prior.npy")
    raw = raw.with_columns(pl.Series("fp_mlp", s1d_v7(raw, group_ids, train, fpnet_dir, prior, lambda **_: None)))

    data = root / "runs/s1v7/data"
    pop_dir = data / "casmi26-own-prior-fast/out"
    pop = (pl.read_csv(pop_dir / "own_pool_popularity.csv", columns=["inchikey14", "pop"],
                       schema_overrides={"inchikey14": pl.String, "pop": pl.Float64})
           .drop_nulls().group_by("inchikey14").agg(pl.col("pop").max()))
    ppop = dict(pl.read_parquet(pop_dir / "own_pool_popularity.parquet", columns=["std_ik14", "pop"])
                .group_by("std_ik14").agg(pl.col("pop").max()).iter_rows())
    meta = next((data / "casmi26-quantized-np-library").rglob("meta.parquet"))
    masks = np.load(meta.parent / "kingdom_mask.npy").astype(np.uint8)
    km = {k: int(v) for k, v in zip(pl.read_parquet(meta, columns=["ik14"])["ik14"], masks, strict=True) if int(v) & 15}
    engine = lgb.Booster(model_file=str(data / "casmi26-fragment-ablation-and-audit/fragment_ablation/experimental_ranker.txt"))
    frame = prep_panel(fix_rk(raw, engine), pop, ppop, mode="h1_pcp300")
    is_t2 = pl.col("t2").fill_null("").cast(pl.String) != ""
    parents = frame.filter(~is_t2).select("gid", "cand_key").unique().with_columns(pl.lit(True).alias("parent_present"))
    frame = frame.join(parents, left_on=["gid", "parent_key"], right_on=["gid", "cand_key"], how="left", maintain_order="left")
    frame = frame.filter(~(is_t2 & pl.col("parent_present").fill_null(False)))
    hashes, feature_orders = {}, {}
    for expert, (asset, name, _) in EXPERTS.items():
        folder = next(p.parent for p in (data / asset).rglob("features.json") if p.parent.name == name)
        features = json.loads((folder / "features.json").read_text())
        feature_orders[expert] = features
        paths = sorted(folder.glob("classmixed_ranker_seed*.txt"))
        if len(paths) != 3:
            raise ValueError(f"{expert}: expected three original experts")
        x = frame.select(features).to_numpy().astype(np.float32)
        values = np.stack([lgb.Booster(model_file=str(p)).predict(x, num_threads=4) for p in paths], axis=1)
        means = values.mean(axis=1)
        frame = frame.with_columns(pl.Series(f"score_{expert}", means),
                                   *[pl.Series(f"{expert}_seed_{i}", column) for i, column in enumerate(values.T, 1)])
        c = pl.col(f"score_{expert}")
        frame = frame.with_columns(((c - c.mean()) / (c.std(ddof=0) + 1e-9)).alias(f"z_{expert}"))
        hashes[expert] = {p.name: digest(p) for p in [*paths, folder / "features.json"]}
    frame = frame.with_columns((sum(weight * pl.col(f"z_{expert}") for expert, (_, _, weight) in EXPERTS.items())
                                + 0.15 * pl.col("pop_e1")).alias("_e5"))
    frame = frame.with_columns(pl.Series("e0", add_m1(frame, "_e5", km, 0.28)))
    frame = frame.sort(["e0", "cand_key"], descending=[True, False]).unique("cand_key", keep="first", maintain_order=True)
    if panel_output is not None:
        frame.select(pl.col("gid").alias("_group"), "cand_key", "_e5", "e0").write_parquet(panel_output)
    by_key = dict(zip(frame["cand_key"], frame.to_dicts(), strict=True))
    old_scores = {}
    for role in ("top", "truth"):
        expected = trace["case"]["stages"]["e5"][role]
        if expected is not None:
            old_scores[f"k{expected['candidate']}"] = expected
    out = {}
    for alias, candidate in trace["candidate_details"].items():
        key = candidate["metric_key"]
        row = by_key[key]
        old = old_scores.get(alias)
        # The old recording is the authority if the target-only replay diverges.
        if old is not None and (abs(row["_e5"] - old["score"]) > 1e-6
                                or abs(row["fp_mlp"] - old["fp_mlp"]) > 1e-6):
            raise ValueError(f"{alias}: replay {row['_e5']:.9f} differs from stored {old['score']:.9f}")
        out[alias] = {
            "e5": row["_e5"], "e0": row["e0"], "bio_addition": row["e0"] - row["_e5"],
            "fp_mlp": row["fp_mlp"], "pop_e1": row["pop_e1"], "t2_tag": row["t2"],
            "bio_mask": km.get(key, 0),
            "feature_values": {name: float(row[name]) if row[name] is not None and np.isfinite(row[name]) else None
                               for name in sorted(set().union(*feature_orders.values()))},
            "experts": {
                name: {"raw_seeds": [row[f"{name}_seed_{i}"] for i in (1, 2, 3)],
                       "mean": row[f"score_{name}"], "z": row[f"z_{name}"], "weight": weight,
                       "contribution": row[f"z_{name}"] * weight}
                for name, (_, _, weight) in EXPERTS.items()
            },
        }
    if frame.height != trace["case"]["replay_pool_candidates"]:
        raise ValueError("Replayed pool differs from the original case")
    truth_key = trace.get("truth_metric_key", view["key"])
    ranks = {}
    for stage_name, score in (("e5", "_e5"), ("e0", "e0")):
        ordering = frame.sort([score, "cand_key"], descending=[True, False])["cand_key"].to_list()
        ranks[stage_name] = ordering.index(truth_key) + 1 if truth_key in ordering else None
        if ranks[stage_name] != trace["case"]["stages"][stage_name]["truth_rank"]:
            raise ValueError(f"{stage_name}: replayed order differs from the recorded case")
    return {"case": trace["case"]["case"], "source_trace_train_sha256": trace["train_sha256"],
            "candidates": out, "expert_files_sha256": hashes, "expert_features": feature_orders,
            "pool_size": frame.height, "truth_ranks": ranks}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument("--train", required=True, type=Path)
    parser.add_argument("--fpnet", required=True, type=Path)
    parser.add_argument("--trace", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--panel-output", type=Path)
    args = parser.parse_args()
    answer = replay(args.root, args.train, args.fpnet, json.loads(args.trace.read_text()), args.panel_output)
    args.output.write_text(json.dumps(answer, indent=2) + "\n")
    print("Both candidate E5 scores and FPNet inputs match the recorded case.")


if __name__ == "__main__":
    main()
