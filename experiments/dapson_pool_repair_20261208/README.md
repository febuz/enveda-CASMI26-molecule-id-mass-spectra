# C1-01 dapson: mass-anchor candidate-pool repair

## Root cause

The production driver reduced every acquisition to neutral mass and took an
unweighted median. For C1-01, one LC-ESI-QFT measurement at `m/z 249.0692` and
three nominal LC-ESI-QQ measurements at `m/z 247.0000` yielded an old median of
`248.007276 Da`. The existing ±30-ppm training-catalogue window then excluded
dapson. The molecule was already in the official training candidate catalogue;
this was a precursor aggregation error, not a missing external source.

## Change

- Add an optional instrument-precision-weighted neutral-mass estimator to
  `experiments/generalization_20261118/competition_safe_inference.py`.
- Preserve the original median path as the default. The new inference route is
  activated explicitly with `--instrument-mass-anchor`.
- Retain all MS/MS spectra. Precision/outlier logic affects only precursor-mass
  estimation and the mass window used to retrieve structures.
- When every usable acquisition is low-resolution QQ/ion-trap or coarse
  integer-m/z data, use a ±0.5-Da candidate window. With a precise measurement,
  use the existing ±30-ppm window after robust 50-ppm outlier rejection.
- Add the explicit flag to a separate private, own-only final notebook.

`FrozenEngine.candidates` was not changed. GitNexus rated that method
**CRITICAL** (27 impacted symbols / 15 flows); the shared `prepare_queries`
parser was left unchanged because GitNexus rated it HIGH. The new
`estimate_neutral_mass` helper is rated **HIGH**: two direct callers and three
flows are affected (the opt-in final-notebook route and its case reproducer).
The legacy runner remains on its original median path. Instrument labels are
attached with a row-alignment check only when the new final-notebook flag is
active. This is a deliberately bounded, opt-in change; it has not been run as
a full Kaggle kernel.

## C1-01 CPU evidence

`check_case.py` reads the four recorded query rows from the official training
parquet. Candidate generation uses the corrected precursor estimate and the
existing `training_candidate_catalog.parquet` mass slice; the reference
identity is consulted only for post-hoc verification.

- Old median: `248.0072764521 Da`, post-hoc error `−220.3973 ppm`.
- New QFT anchor: `248.0619235479 Da`, post-hoc error `−0.1011 ppm`.
- Old window: dapson absent. Corrected ±30-ppm window: dapson present.
- Corrected training-catalogue slice: 14 raw rows, 13 metric keys; 5 rows have
  formula `C12H12N2O2S`; dapson is one of them.
- The four query rows supply precursor measurements only; no query spectrum is
  used as a library reference. The training table contains 135 other spectra
  for the same metric identity, but this check does not score them.

The receipt proves candidate recovery in the training-catalogue layer. It does
not report the entire source-union pool size, a new E5/E0 rank, a model-score
change, a Kaggle execution, or a competition score. The notebook was built and
AST-parsed but not executed or pushed.

## Files

- `check_case.py`: reproducible node2 CPU check.
- `c1_01_receipt.json`: copied node2 result, including row-level mass weights.
- `build_dapson_notebook.py`: builds the private own-only notebook with the new
  flag enabled.
- `notebook_build_receipt.json`: notebook SHA and build status.
- `../final_notebook/kaggle/casmi26-dapson-massguard-20261208/`: generated
  inference notebook and Kaggle kernel metadata.
