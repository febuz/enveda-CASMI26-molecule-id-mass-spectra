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
pools differ, deterministic paired deltas by class/instrument/source/split, class-weighted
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
- The current R3 groups contain 0 `timsTOF` queries and 193 groups with
  unknown instrument metadata. They cannot support a timsTOF-specific transfer
  claim.
- A separate candidate cohort already exists in
  `ensemble_assets/validation_manifest.parquet`: 414 rows, 156 unique
  identities, all mapped to `timsTOF`, with 46/39 DEV identities and 34/37
  HOLDOUT identities for NP/synthetic cohorts respectively. Its SHA-256 is
  `178ac4383d636dafc1b63ae2b16cab66bceed3b5fb456d884ef6a30202917798`; its 156
  keys are disjoint from the R3 manifest's 1,800 keys, and no key crosses its
  DEV/HOLDOUT split. It is not yet an evaluated panel. The current FPNet v5
  exclusion list contains 0 of these 156 identities; the harness treats
  absence from that list as evidence the model saw the identity during
  training. Do not evaluate this cohort with the current FPNet. A leak-safe
  retrain and separate ranker-training exclusion audit are needed; keep
  HOLDOUT untouched while that protocol is frozen. This follow-up is tracked
  as blocked issue #11; issue #4 remains on the running R3 panels and paired
  harness.
- This validates metadata mapping and identity partitioning only. It is not a
  panel score. At the time of this record, all eight end-to-end workers were
  still running and had produced no completion markers.

Pending before interpreting a real R3 result: end-to-end workers complete;
identity and candidate panel hashes recorded; baseline and candidate panels
pass the same-query gates; instrument category counts reviewed; worker runtimes
supplied from their logs. The accepted
FRESHDEV feature parity remains tolerance-based; its original strict `pass=false`
record is preserved and must not be rewritten.
