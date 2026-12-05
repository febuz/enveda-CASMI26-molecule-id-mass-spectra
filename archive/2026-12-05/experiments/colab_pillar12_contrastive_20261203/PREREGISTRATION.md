# P12: contrastive spectrum↔structure scorer, Colab run (pre-registration)

Registered 2026-12-03 (UTC), before any full-run result. Issue #15.

## Source and status

- **Design:** antigravity's notebook `CASMI26_Pillar1_2_Contrastive_Scorer_RRF_Colab.ipynb`, sha256 `efdb0e45808df73349e989ad333ff3e295e58dfb3b5fe2223da897a79b45878c`. The notebook stays antigravity's file and is not committed here.
- **Runner:** `run_p12_headless.py` (this folder). It is the same model:
  - SpecMolBiEnc, a 6-layer d=512 PeakTransformer with top-128 peaks;
  - a residual MLP on the 10,407-bit fingerprint;
  - symmetric InfoNCE with one same-formula hard negative per row;
  - AdamW 3e-4, cosine, bf16, batch 512.
- **Why the runner exists:** the notebook cannot run headless (`drive.mount`, Colab Secrets). It also needed the fold-safety and evaluation fixes below.

## Changes from the notebook

| # | Change | Why |
|---|---|---|
| 1 | Exclusions are the FPNet-v7 manifest (`0c1b5b28…`, 3,110 identities). The trainset sha `9423f90e…` is asserted. Arm B (below) also drops the notebook's `ingest_lib` rule from training | The notebook claims "exactly like FPNet-v7" but uses only the `ingest_lib` rule, which is a different and much larger set (amendment 1) |
| 2 | Hard negatives come from train molecules only | The notebook sampled held-out validation molecules as negatives |
| 3 | In-batch false negatives are masked out of both cross-entropies: a molecule twice in a batch, or a hard negative equal to another row's positive | Otherwise the loss pushes a spectrum away from its own structure |
| 4 | Checkpoint selection uses the `fpval_select_20261128` half of the 3% `fpval` split. The other half is reported | The notebook selects and reports on the same 3% |
| 5 | Peak preprocessing is vectorised, with the same selection rule | The O(n²) set rebuild per spectrum |
| 6 | The data sits on the GPU as tensors instead of in a DataLoader | Speed; same shuffling, drop_last and augmentation |

## Metric and baselines (fixed now)

- **Primary metric:** isomer MRR@25 on the **report half**. Each query is one held-out identity with all its spectra embeddings averaged. Candidates are every fold-safe train.parquet molecule with the same RDKit formula. Only groups with ≥ 2 members count.
- **Context baselines on the same groups:**
  - the random-rank expectation;
  - a train-probe set (2% of train identities), to give the train/report gap as a percentage.
- **Comparability:** this metric is **not comparable** to Pad57's blind 0.808 or to any leaderboard score. The candidate groups here are the small within-train formula groups, not PubChem windows.

## Gates

- **This run decides nothing about a submission.**
  - No `kaggle datasets create` comes from this run.
  - There is no direct RRF integration into V33a.
- **Further use needs all of the following:**
  1. report-half MRR clearly above the random baseline, with a train/report gap ≤ 15%;
  2. a paired comparison on the same groups against an existing scorer (FPNet v7 or Pad57 TriModal);
  3. an exact-hash FRESHDEV screen with the candidate-pool and source checks;
  4. a review GO from a reviewer other than the builder;
  5. the training code (this runner) and its hashes committed before any dataset upload.

## Compute

- **Hardware:** Colab A100-80GB high-RAM (session `p12-gpu`), via the `colab` CLI. The token goes on the VM as a chmod 600 file.
- **Order:** a smoke run (2% of identities, 1 epoch) first. The epoch count for the full run is then set from the measured epoch time and the compute-unit balance (124 CU at start).
- **Outputs:** downloaded to `reports/colab_pillar12_contrastive_20261203/`.

## Amendment 1 (2026-12-03, after the smoke run, before any full-run result)

**Smoke finding** (2% of identities, 1 epoch, runner `aae265e3`):
- The notebook's `ingest_lib ∈ {enveda-np-examples, enveda-180}` rule excludes **183,191 identities**. The FPNet-v7 manifest excludes 3,110; the overlap is 110.
- Together the two leave 1,208,181 of 2,539,608 rows and **zero timsTOF spectra** (instrument family 0 = 0). FPNet v7 trained on 2,320,687 spectra.
- So the notebook as written would train a scorer that never sees the test instrument, and it is not "exactly like FPNet-v7".

**Panel check:**
- NP-DEV: 324/324 keys are in the manifest (`experiments/candidate_expansion/t9_np_dev_keys.json`).
- FRESHDEV: 300/300 were verified with this manifest in `reports/v25_freshdev_transfer_20261126/v25_freshdev_e2e_verdict.json` (identity set `77471c6c…`).
- CONFIRM-200 membership was not re-checked here.
- The enveda-180 identities are in training in arm A. A scorer from arm A must therefore not be used on an enveda-180 harness.

**Two arms** on the same A100, run concurrently. Runner `592d726c`, switch `EXCL_MODE`.

| Arm | Training rows | Status |
|---|---|---|
| **A: `manifest`** | every manifest-clean row, the FPNet-v7 lineage | primary |
| **B: `union`** | arm A minus every identity matched by the notebook's `ingest_lib` rule | the notebook's intent taken literally; comparison arm |

- **Shared evaluation.** Both arms compute fingerprints and evaluation groups on the same manifest-clean universe. The select, report and report-timsTOF queries and their candidates are identical, so the arms are directly comparable.
- **New stratum `report_timstof`:** report-half queries, embedded from their timsTOF spectra only.
- **Primary comparison:** arm A vs arm B on report-half and report-timsTOF MRR@25. A difference is reported as descriptive, with its n. The gates above are unchanged.
- **Epochs:** 24 for both, unless the measured steady-state step time projects arm A past about 5 hours. In that case both arms use the same lower epoch count, fixed before the full run starts.
