#!/usr/bin/env python3
"""Paired end-to-end CASMI evaluation by identity, class, and instrument.

Each input Parquet file is one scoring arm with columns `mid`, `cand_key`,
`score`, and binary `label`; it may also contain `key` and `cls`. The manifest
comes from build_strata_manifest.py and explicitly maps each query to its
source, instrument family, and split.

Candidate pools may differ between arms: the paired delta then includes both
candidate coverage and ranking. The report also exposes those separately. No
test-set answers are accepted or required. Labels are for the named held-out
evaluation cohorts only.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

import numpy as np
import polars as pl

METRICS = ("mrr25", "top1", "top5", "top25", "candidate_coverage")
MANIFEST_REQUIRED = {"mid", "key", "split", "source", "instrument"}
PANEL_REQUIRED = {"mid", "cand_key", "score", "label"}


def file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _validate_manifest(manifest: pl.DataFrame) -> pl.DataFrame:
    missing = MANIFEST_REQUIRED - set(manifest.columns)
    if missing:
        raise ValueError(f"manifest missing columns: {sorted(missing)}")
    if manifest.height == 0 or manifest.get_column("mid").n_unique() != manifest.height:
        raise ValueError("manifest must contain non-empty unique mids")
    nulls = manifest.select([pl.col(c).is_null().sum().alias(c) for c in MANIFEST_REQUIRED]).row(0, named=True)
    if any(nulls.values()):
        raise ValueError(f"manifest contains null group metadata: {nulls}")
    overlap = manifest.group_by("key").agg(pl.col("split").n_unique().alias("n_splits")).filter(pl.col("n_splits") > 1)
    if overlap.height:
        raise ValueError(f"identity leakage across splits: {overlap.head(10).to_dicts()}")
    return manifest.with_columns(pl.col("mid").cast(pl.String), pl.col("key").cast(pl.String), pl.col("split").cast(pl.String), pl.col("instrument").cast(pl.String), pl.col("source").cast(pl.String))


def _validate_panel(panel: pl.DataFrame, name: str) -> pl.DataFrame:
    missing = PANEL_REQUIRED - set(panel.columns)
    if missing:
        raise ValueError(f"{name} panel missing columns: {sorted(missing)}")
    if panel.height == 0:
        raise ValueError(f"{name} panel is empty")
    # Check before integer casting: otherwise a malformed label such as 0.7
    # could be truncated to 0 and silently treated as a valid negative.
    numeric_label = pl.col("label").cast(pl.Float64, strict=False)
    invalid_label = panel.filter(pl.col("label").is_not_null() & numeric_label.is_null())
    if invalid_label.height:
        raise ValueError(f"{name} labels must be numeric binary values 0/1")
    bad_labels = panel.filter(
        numeric_label.is_not_null() & ~numeric_label.is_in([0.0, 1.0])
    )
    if bad_labels.height:
        raise ValueError(f"{name} labels must be exactly binary 0/1 before casting")
    panel = panel.with_columns(
        pl.col("mid").cast(pl.String),
        pl.col("cand_key").cast(pl.String),
        numeric_label.cast(pl.Int8).alias("label"),
        pl.col("score").cast(pl.Float64),
    )
    if panel.select(pl.any_horizontal(pl.all().is_null()).any()).item():
        raise ValueError(f"{name} panel contains nulls")
    if panel.filter(~pl.col("label").is_in([0, 1])).height:
        raise ValueError(f"{name} labels must be binary 0/1")
    scores = panel.get_column("score").to_numpy()
    if not np.isfinite(scores).all():
        raise ValueError(f"{name} panel has non-finite scores")
    dup = panel.group_by(["mid", "cand_key"]).len().filter(pl.col("len") > 1)
    if dup.height:
        raise ValueError(f"{name} panel has duplicate (mid,cand_key) rows: {dup.head(10).to_dicts()}")
    multi_truth = panel.group_by("mid").agg(pl.col("label").sum().alias("n_truth")).filter(pl.col("n_truth") > 1)
    if multi_truth.height:
        raise ValueError(f"{name} panel has multiple positive candidates for a query: {multi_truth.head(10).to_dicts()}")
    if "cls" in panel.columns:
        bad_cls = panel.group_by("mid").agg(pl.col("cls").drop_nulls().n_unique().alias("n_cls")).filter(pl.col("n_cls") > 1)
        if bad_cls.height:
            raise ValueError(f"{name} panel has inconsistent classes within a query")
    if "key" in panel.columns:
        bad_key = panel.group_by("mid").agg(pl.col("key").drop_nulls().n_unique().alias("n_key")).filter(pl.col("n_key") > 1)
        if bad_key.height:
            raise ValueError(f"{name} panel has inconsistent identity keys within a query")
    return panel


def _query_metrics(panel: pl.DataFrame, manifest: pl.DataFrame, name: str) -> pl.DataFrame:
    panel = _validate_panel(panel, name)
    extra = panel.select("mid").unique().join(manifest.select("mid"), on="mid", how="anti")
    if extra.height:
        raise ValueError(f"{name} contains mids absent from the cohort manifest: {extra.head(10).to_dicts()}")

    # Explicit candidate-key tie-break makes the calculation deterministic.
    ranked = panel.sort(["mid", "score", "cand_key"], descending=[False, True, False], maintain_order=True)
    ranked = ranked.with_columns(pl.col("cand_key").cum_count().over("mid").alias("rank"))
    q = ranked.group_by("mid").agg(
        pl.col("rank").filter(pl.col("label") == 1).min().alias("truth_rank"),
        pl.col("label").sum().alias("truth_present"),
        pl.len().alias("candidate_count"),
        *([pl.col("cls").drop_nulls().first().alias("cls")] if "cls" in ranked.columns else []),
        *([pl.col("key").drop_nulls().first().alias("panel_key")] if "key" in ranked.columns else []),
    )
    if "cls" in manifest.columns and "cls" in q.columns:
        compare_cls = manifest.select("mid", pl.col("cls").cast(pl.String).alias("cls_manifest")).join(
            q.select("mid", pl.col("cls").cast(pl.String).alias("cls_panel")), on="mid", how="inner")
        mismatch = compare_cls.filter(pl.col("cls_manifest").is_not_null() & pl.col("cls_panel").is_not_null() & (pl.col("cls_manifest") != pl.col("cls_panel")))
        if mismatch.height:
            raise ValueError(f"{name} panel classes disagree with the manifest: {mismatch.head(10).to_dicts()}")
        q = q.drop("cls")
    q = manifest.join(q, on="mid", how="left")
    q = q.with_columns(
        pl.col("truth_present").fill_null(0).cast(pl.Int8),
        pl.col("candidate_count").fill_null(0).cast(pl.Int64),
        pl.when(pl.col("truth_rank").is_not_null() & (pl.col("truth_rank") <= 25)).then(1.0 / pl.col("truth_rank")).otherwise(0.0).alias("mrr25"),
        pl.when(pl.col("truth_rank") == 1).then(1).otherwise(0).cast(pl.Int8).alias("top1"),
        pl.when(pl.col("truth_rank").is_not_null() & (pl.col("truth_rank") <= 5)).then(1).otherwise(0).cast(pl.Int8).alias("top5"),
        pl.when(pl.col("truth_rank").is_not_null() & (pl.col("truth_rank") <= 25)).then(1).otherwise(0).cast(pl.Int8).alias("top25"),
        (pl.col("truth_present").fill_null(0) > 0).cast(pl.Int8).alias("candidate_coverage"),
    )
    if "panel_key" in q.columns:
        bad = q.filter(pl.col("panel_key").is_not_null() & (pl.col("panel_key") != pl.col("key")))
        if bad.height:
            raise ValueError(f"{name} panel identity key disagrees with manifest: {bad.select('mid','key','panel_key').head(10).to_dicts()}")
    return q


def _means(df: pl.DataFrame) -> dict[str, Any]:
    if df.height == 0:
        return {"queries": 0, **{m: None for m in METRICS}, "median_candidates": None, "p95_candidates": None}
    out = {m: float(df.get_column(m).mean()) for m in METRICS}
    counts = df.get_column("candidate_count").to_numpy()
    out.update({
        "queries": int(df.height),
        "median_candidates": float(np.median(counts)),
        "p95_candidates": float(np.quantile(counts, 0.95)),
        "unclassified_queries": int(df.get_column("cls").null_count()) if "cls" in df.columns else int(df.height),
    })
    return out


def _stratified_table(df: pl.DataFrame, dimensions: list[str]) -> list[dict[str, Any]]:
    dims = [d for d in dimensions if d in df.columns]
    if not dims:
        return []
    rows = []
    for g in df.partition_by(dims, maintain_order=True):
        key = {d: g.get_column(d)[0] for d in dims}
        rows.append({**key, **_means(g)})
    return sorted(rows, key=lambda r: tuple(str(r.get(d)) for d in dims))


def _stratified_delta_table(df: pl.DataFrame, dimensions: list[str]) -> list[dict[str, Any]]:
    """Summarize paired changes, rather than accidentally reporting baseline means."""
    dims = [d for d in dimensions if d in df.columns]
    rows = []
    for g in df.partition_by(dims, maintain_order=True):
        row = {d: g.get_column(d)[0] for d in dims}
        row["queries"] = g.height
        row["delta_mrr25"] = float(g.get_column("delta_mrr25").mean())
        row["delta_candidate_coverage"] = float(g.get_column("delta_coverage").mean())
        rows.append(row)
    return sorted(rows, key=lambda r: tuple(str(r.get(d)) for d in dims))


def _bootstrap_delta(paired: pl.DataFrame, weights: dict[str, float] | None, n_boot: int, seed: int) -> dict[str, Any]:
    rng = np.random.default_rng(seed)
    valid = paired.filter(pl.col("cls").is_not_null())
    classes = sorted(valid.get_column("cls").unique().to_list(), key=str)
    by_class = {str(c): valid.filter(pl.col("cls") == c).get_column("delta_mrr25").to_numpy().astype(float) for c in classes}
    if weights is None:
        vals = paired.get_column("delta_mrr25").to_numpy().astype(float)
        point = float(vals.mean()) if len(vals) else 0.0
        samples = np.asarray([rng.choice(vals, len(vals), replace=True).mean() for _ in range(n_boot)]) if len(vals) else np.zeros(n_boot)
        estimand = "micro_query_mean"
    else:
        missing = set(by_class) - set(weights)
        absent = set(weights) - set(by_class)
        if missing or absent:
            raise ValueError(f"class weights must match evaluated classes; missing={sorted(missing)}, absent={sorted(absent)}")
        total = sum(weights.values())
        if not np.isfinite(total) or abs(total - 1.0) > 1e-6 or any((not np.isfinite(v) or v < 0) for v in weights.values()):
            raise ValueError("class weights must be finite, non-negative, and sum to 1")
        point = float(sum(weights[c] * by_class[c].mean() for c in weights))
        samples = np.zeros(n_boot, dtype=float)
        for c, arr in by_class.items():
            if not len(arr):
                raise ValueError(f"no evaluation queries for weighted class {c}")
            samples += weights[c] * np.asarray([rng.choice(arr, len(arr), replace=True).mean() for _ in range(n_boot)])
        estimand = "class_weighted_paired_mean"
    return {"estimand": estimand, "delta": point, "lo90": float(np.quantile(samples, 0.05)), "hi90": float(np.quantile(samples, 0.95)), "bootstrap_replicates": n_boot, "seed": seed}


def evaluate(baseline: pl.DataFrame, candidate: pl.DataFrame, manifest: pl.DataFrame,
             weights: dict[str, float] | None = None, n_boot: int = 4000, seed: int = 20261130) -> dict[str, Any]:
    manifest = _validate_manifest(manifest)
    bq = _query_metrics(baseline, manifest, "baseline")
    cq = _query_metrics(candidate, manifest, "candidate")

    # The same query identities must be evaluated in both arms. Candidate sets
    # may differ, but both arms must use the same group/source annotations.
    paired = bq.select("mid", "key", "split", "source", "instrument", *(["cls"] if "cls" in bq.columns else []), *METRICS).join(
        cq.select("mid", *(["cls"] if "cls" in cq.columns else []), *METRICS), on="mid", how="inner", suffix="_candidate"
    )
    if paired.height != manifest.height:
        raise ValueError(f"paired query coverage mismatch: {paired.height} pairs for {manifest.height} manifest groups")
    if "cls_candidate" in paired.columns:
        mismatch = paired.filter(pl.col("cls").is_not_null() & pl.col("cls_candidate").is_not_null() & (pl.col("cls") != pl.col("cls_candidate")))
        if mismatch.height:
            raise ValueError("baseline and candidate disagree on class labels")
        paired = paired.with_columns(pl.coalesce([pl.col("cls"), pl.col("cls_candidate")]).alias("cls")).drop("cls_candidate")
    for c in ("key", "split", "source", "instrument"):
        if c not in paired.columns:
            raise ValueError(f"paired query table lacks metadata {c}")
    paired = paired.with_columns((pl.col("mrr25_candidate") - pl.col("mrr25")).alias("delta_mrr25"),
                                 (pl.col("candidate_coverage_candidate") - pl.col("candidate_coverage")).alias("delta_coverage"))
    # Candidate set overlap is descriptive only; it is not used to choose the arm.
    bkeys = baseline.select("mid", "cand_key").unique().with_columns(pl.lit(1).alias("_b"))
    ckeys = candidate.select("mid", "cand_key").unique().with_columns(pl.lit(1).alias("_c"))
    b_pairs = bkeys.select("mid", "cand_key")
    c_pairs = ckeys.select("mid", "cand_key")
    only_baseline = b_pairs.join(c_pairs, on=["mid", "cand_key"], how="anti").height
    only_candidate = c_pairs.join(b_pairs, on=["mid", "cand_key"], how="anti").height
    candidate_sets_equal = bool(only_baseline == 0 and only_candidate == 0)

    # Use a shared class label for arm tables while retaining all queries in
    # micro averages. `cls` may be absent for queries with no scored rows.
    base_out = {"overall": _means(bq), "by_class": _stratified_table(bq, ["cls"]), "by_instrument": _stratified_table(bq, ["instrument"]), "by_source": _stratified_table(bq, ["source"]), "by_split": _stratified_table(bq, ["split"]), "by_class_instrument": _stratified_table(bq, ["cls", "instrument"])}
    cand_out = {"overall": _means(cq), "by_class": _stratified_table(cq, ["cls"]), "by_instrument": _stratified_table(cq, ["instrument"]), "by_source": _stratified_table(cq, ["source"]), "by_split": _stratified_table(cq, ["split"]), "by_class_instrument": _stratified_table(cq, ["cls", "instrument"])}
    if "cls" not in paired.columns:
        paired = paired.with_columns(pl.lit(None, dtype=pl.String).alias("cls"))
    paired_by = _stratified_delta_table(paired, ["cls", "instrument"])
    runtime = None
    n_rows_b = baseline.height
    n_rows_c = candidate.height
    return {
        "protocol": "paired_end_to_end_mrr25_v1",
        "score_direction": "higher_is_better",
        "candidate_pool_mode": "end_to_end; candidate sets may differ; coverage and ranking reported separately",
        "tie_break": "score descending, cand_key ascending",
        "n_queries": int(manifest.height),
        "candidate_sets_equal": candidate_sets_equal,
        "candidate_set_difference_rows": {"only_baseline": int(only_baseline), "only_candidate": int(only_candidate)},
        "candidate_rows": {"baseline": n_rows_b, "candidate": n_rows_c},
        "arms": {"baseline": base_out, "candidate": cand_out},
        "paired_delta": {
            "mrr25": _bootstrap_delta(paired.with_columns((pl.col("mrr25_candidate") - pl.col("mrr25")).alias("delta_mrr25")), weights, n_boot, seed),
            "candidate_coverage": _bootstrap_delta(paired.with_columns((pl.col("candidate_coverage_candidate") - pl.col("candidate_coverage")).alias("delta_mrr25")), weights, n_boot, seed + 1),
            "by_class_instrument": paired_by,
            "by_source": _stratified_delta_table(paired.with_columns((pl.col("mrr25_candidate") - pl.col("mrr25")).alias("delta_mrr25")), ["source"]),
            "by_split": _stratified_delta_table(paired.with_columns((pl.col("mrr25_candidate") - pl.col("mrr25")).alias("delta_mrr25")), ["split"]),
        },
        "interpretation": {
            "relevance": "candidate_coverage is the fraction of queries whose true identity occurs anywhere in that arm's candidate pool",
            "ranking_accuracy": "MRR@25 and top-k hit rates are computed after deterministic within-query sorting",
            "robustness": "paired bootstrap intervals plus class/instrument/split strata; unclassified groups stay in micro averages",
            "timeliness": "attach measured end-to-end runtimes externally; score-only runtime is not inferred from file sizes",
            "rmse": "not reported: raw ranking scores are not calibrated targets, so RMSE would be an uninterpretable scale metric",
        },
        "runtime": runtime,
    }


def _read_weights(path: Path | None) -> dict[str, float] | None:
    if path is None:
        return None
    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError("class weights JSON must be an object: class label -> weight")
    return {str(k): float(v) for k, v in raw.items()}


def _read_panel(path: Path, score_column: str) -> pl.DataFrame:
    """Read only panel identity/label/score columns from a wide feature file."""
    names = set(pl.read_parquet_schema(path).names())
    required = {"mid", "cand_key", "label", score_column}
    missing = required - names
    if missing:
        raise ValueError(f"{path} missing required panel columns: {sorted(missing)}")
    columns = ["mid", "cand_key", "label", score_column]
    columns.extend(c for c in ("key", "cls") if c in names and c not in columns)
    panel = pl.read_parquet(path, columns=columns)
    if score_column != "score":
        panel = panel.rename({score_column: "score"})
    return panel


def _read_panels(paths: list[Path], score_column: str) -> pl.DataFrame:
    """Read and concatenate sharded panels while projecting only required fields."""
    if not paths:
        raise ValueError("at least one panel Parquet is required")
    resolved = [p.resolve() for p in paths]
    if len(set(resolved)) != len(resolved):
        raise ValueError("panel shard paths must be unique")
    parts = [_read_panel(path, score_column) for path in paths]
    columns = parts[0].columns
    if any(part.columns != columns for part in parts[1:]):
        raise ValueError("panel shards have inconsistent projected schemas")
    return pl.concat(parts, how="vertical")


def _panel_file_provenance(paths: list[Path]) -> dict[str, Any]:
    files = [{"path": str(path), "sha256": file_sha256(path)} for path in paths]
    digest = hashlib.sha256("\n".join(sorted(item["sha256"] for item in files)).encode()).hexdigest()
    return {"sha256": digest, "files": files}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--baseline", required=True, action="append", type=Path, help="labeled validation panel Parquet; repeat for shards")
    ap.add_argument("--candidate", required=True, action="append", type=Path, help="candidate arm panel Parquet; repeat for shards")
    ap.add_argument("--baseline-score-column", default="score", help="score column name in the baseline Parquet")
    ap.add_argument("--candidate-score-column", default="score", help="score column name in the candidate Parquet")
    ap.add_argument("--manifest", required=True, type=Path, help="group/source/instrument metadata Parquet")
    ap.add_argument("--class-weights", type=Path, help="optional exact official class weights; if omitted, report micro-query mean only")
    ap.add_argument("--bootstrap", type=int, default=4000)
    ap.add_argument("--seed", type=int, default=20261130)
    ap.add_argument("--baseline-runtime-seconds", type=float)
    ap.add_argument("--candidate-runtime-seconds", type=float)
    ap.add_argument("--out", required=True, type=Path)
    a = ap.parse_args()
    if a.bootstrap < 100:
        raise ValueError("use at least 100 bootstrap replicates for a reported interval")
    baseline = _read_panels(a.baseline, a.baseline_score_column)
    candidate = _read_panels(a.candidate, a.candidate_score_column)
    manifest = pl.read_parquet(a.manifest)
    result = evaluate(baseline, candidate, manifest, _read_weights(a.class_weights), a.bootstrap, a.seed)
    runtime = {}
    for arm, secs, n_rows in (("baseline", a.baseline_runtime_seconds, baseline.height), ("candidate", a.candidate_runtime_seconds, candidate.height)):
        runtime[arm] = {"seconds": secs,
                        "queries_per_second": (result["n_queries"] / secs) if secs and secs > 0 else None,
                        "candidate_rows_per_second": (n_rows / secs) if secs and secs > 0 else None}
    result["runtime"] = runtime
    baseline_provenance = _panel_file_provenance(a.baseline)
    candidate_provenance = _panel_file_provenance(a.candidate)
    result["provenance"] = {
        "baseline_sha256": baseline_provenance["sha256"],
        "baseline_files": baseline_provenance["files"],
        "candidate_sha256": candidate_provenance["sha256"],
        "candidate_files": candidate_provenance["files"],
        "manifest_sha256": file_sha256(a.manifest),
        "class_weights_sha256": file_sha256(a.class_weights) if a.class_weights else None,
    }
    a.out.parent.mkdir(parents=True, exist_ok=True)
    tmp = a.out.with_suffix(a.out.suffix + ".tmp")
    tmp.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    tmp.replace(a.out)
    print(json.dumps({"status": "ok", "n_queries": result["n_queries"], "mrr25_delta": result["paired_delta"]["mrr25"], "coverage_delta": result["paired_delta"]["candidate_coverage"], "candidate_sets_equal": result["candidate_sets_equal"], "out": str(a.out)}, sort_keys=True))


if __name__ == "__main__":
    main()
