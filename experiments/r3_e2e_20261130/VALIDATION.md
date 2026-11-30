# Validation record

Scope: small deterministic fixture tests for the CPU-only phase-2 evaluator.
This is implementation validation, not a run on the R3 panels and not a
leaderboard result.

Environment: the CASMI project virtual environment on macOS, Python 3.12,
Polars and PyArrow from the repository lockfile. No GPU, training data export,
or competition test labels were used.

Checks completed:

- `python -m unittest -v test_stratified_eval.py`: 9 tests pass.
- `python -m py_compile build_strata_manifest.py stratified_eval.py test_stratified_eval.py`:
  pass.
- `git diff --check`: pass.
- Static source scan: no pandas import in this harness.

The fixture suite checks end-to-end MRR and candidate coverage when candidate
pools differ, deterministic paired deltas by class/instrument, class-weighted
bootstrap, absent query/panel handling, identity split leakage, duplicate or
multiple true candidates, recorded instrument metadata, explicit `unknown`
handling, exact train-snapshot SHA verification, and rejection of duplicate
source-row indices. The CLI projection test also verifies reading score and
identity columns only from a wide panel file.

Pending before interpreting a real R3 result: node2 panel workers complete;
identity and candidate panel hashes recorded; baseline and candidate panels
pass the same-query gates; instrument category counts reviewed; worker runtimes
supplied from their logs. The accepted
FRESHDEV feature parity remains tolerance-based; its original strict `pass=false`
record is preserved and must not be rewritten.
