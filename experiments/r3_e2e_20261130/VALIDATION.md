# Validation record

Scope: small deterministic fixture tests for the CPU-only phase-2 evaluator.
This is implementation validation, not a run on the R3 panels and not a
leaderboard result.

Environment: the CASMI project virtual environment on macOS, Python 3.12,
Polars and PyArrow from the repository lockfile. No GPU, training data export,
or competition test labels were used.

Checks completed:

- `python -m unittest -v test_stratified_eval.py`: 13 tests pass.
- `python -m py_compile build_strata_manifest.py stratified_eval.py test_stratified_eval.py`:
  pass.
- `git diff --check`: pass.
- Static source scan: no pandas import in this harness.

The fixture suite checks end-to-end MRR and candidate coverage when candidate
pools differ, deterministic paired deltas by class/instrument, class-weighted
bootstrap, absent query/panel handling, identity split leakage, duplicate or
multiple true candidates, recorded instrument metadata, explicit `unknown`
handling, exact train-snapshot SHA verification, rejection of nonbinary labels
and duplicate source-row indices, and correct per-key assignment of
R3TRAIN/R3DEV/R3HOLD across group partitions. It also rejects missing,
duplicated, or blank cohort metadata.
The CLI projection test verifies reading score and identity columns only from
a wide panel file.

R3 metadata-only integration check on node2:

- Built the group-level manifest from all eight `groups_train*.parquet` files,
  the R3 cohort manifest, and the train snapshot whose SHA-256 is recorded in
  `inputs.json`.
- 1,800 groups mapped exactly: 1,200 R3TRAIN, 300 R3DEV, and 300 R3HOLD. The
  generated metadata artifact SHA-256 is
  `cf2498eff66e6c76fc8bfd9efae465f292b9b7aeaa2cc23d2af92ddcb09a0769`.
- The current grouped rows contain 0 `timsTOF` queries and 193 groups with
  unknown instrument metadata. This R3 run cannot support a timsTOF-specific
  transfer claim; a separate timsTOF cohort is needed for that question.
- This validates metadata mapping and identity partitioning only. It is not a
  panel score. At the time of this record, all eight end-to-end workers were
  still running and had produced no completion markers.

Pending before interpreting a real R3 result: end-to-end workers complete;
identity and candidate panel hashes recorded; baseline and candidate panels
pass the same-query gates; instrument category counts reviewed; worker runtimes
supplied from their logs. The accepted
FRESHDEV feature parity remains tolerance-based; its original strict `pass=false`
record is preserved and must not be rewritten.
