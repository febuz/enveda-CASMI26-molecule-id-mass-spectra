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
| 1 | Exclusions are the FPNet-v7 manifest (`0c1b5b28…`, 3,110 identities) ∪ the notebook's `ingest_lib ∈ {enveda-np-examples, enveda-180}` rule. The trainset sha `9423f90e…` is asserted | The notebook claims "exactly like FPNet-v7" but only uses the `ingest_lib` rule. The run logs both set sizes and their overlap |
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
