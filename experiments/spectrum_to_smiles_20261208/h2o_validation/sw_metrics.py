#!/usr/bin/env python3
"""Cell F: metrics from the exported parquet (polars only, no pandas)."""
import hashlib, json, os, pathlib, sys
sys.modules["pandas"] = None
import polars as pl

T = pathlib.Path(os.environ.get("T", "/media/knight2/claude-data/knight1/h2o_sw_test_20261208"))
OUT = T / "run" / f"out_{sys.argv[1] if len(sys.argv) > 1 else 'sys'}"
PATH = "/media/knight2/claude-data/knight1/joint_matrix_20261206/e5full/r3_p00.parquet"

meta = pl.read_parquet(str(OUT / "top100" / "*.parquet"),
                       columns=["rid", "_group", "key", "cls", "brank", "baseline", "y", "fold"])
# fold check: Spark UDF == hashlib in Python
chk = meta.select(pl.col("key").unique()).with_columns(pl.col("key").map_elements(
    lambda k: int(hashlib.sha256(("casmi26-v39ag-cv5|" + k).encode()).hexdigest(), 16) % 5,
    return_dtype=pl.Int32).alias("f_py"))
bad = meta.join(chk, on="key").filter(pl.col("fold") != pl.col("f_py")).height
groups_all = pl.scan_parquet(PATH).group_by("_group").agg(pl.col("label").cast(pl.Int8).max().alias("has_truth")).collect()

def truth_ranks(df, score):
    d = df.sort(["_group", "brank"]).with_columns(
        pl.col(score).fill_null(-1e18).rank("ordinal", descending=True).over("_group").alias("_r"))
    return d.group_by("_group").agg(pl.col("cls").first(), pl.col("fold").first(),
                                    pl.col("_r").filter(pl.col("y") == 1).min().alias("tr"))

def summarize(tr):
    x = tr.with_columns(pl.col("tr").fill_null(10**9))
    agg = [pl.len().alias("groups"),
           pl.when(pl.col("tr") <= 25).then(1.0 / pl.col("tr")).otherwise(0.0).mean().round(4).alias("MRR@25"),
           (pl.col("tr") <= 1).mean().round(4).alias("R@1"),
           (pl.col("tr") <= 25).mean().round(4).alias("R@25")]
    return pl.concat([x.select([pl.lit("ALL").alias("cls")] + agg), x.group_by("cls").agg(agg).sort("cls")])

def mrr25(tr):
    x = tr.with_columns(pl.col("tr").fill_null(10**9))
    return float(x.select(pl.when(pl.col("tr") <= 25).then(1.0 / pl.col("tr")).otherwise(0.0).mean()).item())

report = {"fold_mismatch_rows": bad, "groups_in_file": groups_all.height,
          "groups_with_truth_in_file": int(groups_all["has_truth"].sum()),
          "groups_with_truth_in_top100": int(meta.group_by("_group").agg(pl.col("y").max())["y"].sum()),
          "rows_top100": meta.height}
tables = {"baseline": summarize(truth_ranks(meta, "baseline"))}
for algo in ("gbm", "xgb"):
    p = OUT / f"scores_{algo}"
    if not p.exists():
        continue
    sc = pl.read_parquet(str(p / "*.parquet")).with_columns(pl.col("rid").cast(pl.Int64))
    d = meta.join(sc.drop("fold"), on="rid", how="inner")
    assert d.height == meta.height, (d.height, meta.height)
    tables[algo] = summarize(truth_ranks(d, "oof"))
    cvcols = sorted(c for c in sc.columns if c.startswith("cv"))
    gap = []
    for c in cvcols:
        # which fold did this CV model hold out? its scores equal the OOF scores there
        diffs = d.group_by("fold").agg((pl.col(c) - pl.col("oof")).abs().max().alias("md")).sort("md")
        f_out = int(diffs["fold"][0])
        tr_in = truth_ranks(d.filter(pl.col("fold") != f_out), c)
        tr_out = truth_ranks(d.filter(pl.col("fold") == f_out), "oof")
        gap.append({"cv_model": c, "holdout_fold": f_out, "holdout_maxdiff": float(diffs["md"][0]),
                    "train_mrr25": round(mrr25(tr_in), 4), "val_mrr25": round(mrr25(tr_out), 4)})
    tm = sum(g["train_mrr25"] for g in gap) / len(gap); vm = sum(g["val_mrr25"] for g in gap) / len(gap)
    report[f"{algo}_gap"] = {"per_fold": gap, "train_mrr25_mean": round(tm, 4), "val_mrr25_mean": round(vm, 4),
                             "gap_pct_of_train": round(100 * (tm - vm) / tm, 1)}
pl.Config.set_tbl_rows(20); pl.Config.set_tbl_hide_dataframe_shape(True)
for k, t in tables.items():
    print(f"== {k} (top-100 per group, denominator = all groups in file)"); print(t)
    report[f"table_{k}"] = t.to_dicts()
print(json.dumps({k: v for k, v in report.items() if not k.startswith("table_")}, indent=1))
(OUT / "metrics.json").write_text(json.dumps(report, indent=1))
print("pandas imported:", sys.modules.get("pandas") is not None)
