# R3 paired end-to-end harness, phase 2

This small CPU-side harness separates three effects that an R3 experiment can
otherwise mix together:

1. **Relevance:** whether the correct structure occurs anywhere in each arm's
   candidate pool (`candidate_coverage`).
2. **Ranking accuracy:** MRR@25 and top-1/top-5/top-25 hit rates, including a
   zero when the truth is absent.
3. **Robustness and transfer:** paired bootstrap intervals and stratification
   by the explicit source/instrument manifest, split, and answer class.

Runtime is reported from measured worker times supplied on the command line;
the harness does not mistake file size or evaluator speed for inference
throughput. RMSE is intentionally omitted because LambdaRank/FPNet raw scores are
not calibrated numeric targets. Comparing their arbitrary scales with RMSE
would not measure molecular identification quality.

## Inputs

- Group files from the R3 panel workers, with `mid`, `key`, and stable `rows`
  indices into the exact `train.parquet` snapshot. The group partitions contain
  R3TRAIN, R3DEV and R3HOLD together; their split must not be inferred from the
  filename or assigned as one label per partition.
- The authoritative R3 cohort manifest with `key`, `cohort`, and `query_lib`.
  The builder maps each grouped identity to its recorded split and query source,
  and rejects missing or duplicate cohort keys.
- The exact training Parquet snapshot used to produce the stable row indices.
  The builder reads only `ingest_lib` and `instrument_type` metadata columns;
  it does not infer instrument from a library name. Null/sentinel instrument
  values are recorded as `unknown`, never silently grouped with non-timsTOF.
  Multiple source or instrument values for a query are retained as an explicit
  `mixed:` category. The expected full-file SHA-256 from the R3 input manifest
  is required and checked before row indices are resolved.
- One or more labeled offline panel Parquets per arm with `mid`, `cand_key`, a
  score column, and binary `label`; optional `key` and `cls` columns are
  cross-checked. Score columns may differ between arms (for example, existing
  `fusion` versus a new `r3_fusion` column). Repeat `--baseline` and
  `--candidate` for every shard. The CLI reads only identity/label/score
  columns from wide feature files, so unused spectrum/model features are not
  loaded into memory. Per-shard and combined content hashes are recorded.
- A group-level strata manifest produced by `build_strata_manifest.py`.

The evaluator accepts held-out labels only for offline cohorts. It never reads
the competition test file or test truth. Candidate pools may differ between
arms; in that case the paired end-to-end delta includes changes to candidate
coverage and ranking, and the report displays both separately. If candidate
sets are identical, `candidate_sets_equal=true` provides the fixed-pool check.

## Commands

```bash
python3 build_strata_manifest.py \
  --train /path/to/train.parquet \
  --expected-train-sha256 SHA_FROM_R3_INPUTS_JSON \
  --cohort-manifest /path/to/r3_manifest.parquet \
  --groups /path/to/groups_train0.parquet \
  --groups /path/to/groups_train1.parquet \
  --groups /path/to/groups_train2.parquet \
  --groups /path/to/groups_train3.parquet \
  --groups /path/to/groups_train4.parquet \
  --groups /path/to/groups_train5.parquet \
  --groups /path/to/groups_train6.parquet \
  --groups /path/to/groups_train7.parquet \
  --out /path/to/cohort_manifest.parquet

python3 stratified_eval.py \
  --baseline /path/to/baseline_scores_00.parquet \
  --baseline /path/to/baseline_scores_01.parquet \
  --baseline-score-column fusion \
  --candidate /path/to/r3_scores_00.parquet \
  --candidate /path/to/r3_scores_01.parquet \
  --candidate-score-column r3_fusion \
  --manifest /path/to/cohort_manifest.parquet \
  --baseline-runtime-seconds 1200 \
  --candidate-runtime-seconds 1340 \
  --bootstrap 4000 \
  --out /path/to/r3_e2e_report.json

python3 -m unittest -v test_stratified_eval.py
```

If exact official class weights are provided, pass them as JSON with
`--class-weights`; otherwise the report gives the micro-query mean and every
class separately, without calling that a weighted official score.

## Gates before an R3 result is interpreted

- All evaluated mids exist in the source manifest; each InChIKey14 belongs to
  exactly one split.
- Within each arm, `(mid, cand_key)` is unique, labels are binary, and no query
  has more than one positive candidate.
- Both arms cover the same query IDs and source/instrument annotations.
- Instrument strata come from the recorded `instrument_type` values in the
  exact training snapshot; inspect the resulting category counts and keep
  `unknown`/`mixed` groups explicit.
- Report candidate coverage, MRR@25, top-k hit rates, per-class and per-
  instrument deltas, 90% paired bootstrap bounds, and measured runtimes.
- Use the preregistered promotion gate from the controlling R3 plan. This tool
  reports evidence; it does not pick thresholds or tune model weights.
