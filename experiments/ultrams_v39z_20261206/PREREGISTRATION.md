# UltraMS proof and V39z, pre-registered (Claude, 6 December 2026, 00:50 UTC)

Written before any UltraMS number on any CASMI26 molecule exists. The only measurements so far are engineering checks
(loader parity, CPU/GPU agreement, throughput; below). No head has been trained and no pool has been scored.

## Owner decisions (06-12)
* "vergeet DreamMS": DrooMS is cancelled; no DrooMS run was started.
* "Focus v39y en v39z Op UltraMS bewijs". V39y is zcode's bio5-m3only probe and stays zcode's. The UltraMS probe is V39z.
* "ga voor de 4 hybride incl UltraMS voor inzending v39z". UltraMS is added as an extra channel; it replaces nothing.

## Asset
* UltraMS-Unsupervised, HF `dsadd4/UltraMS-Unsupervised`, revision `ecf8d5280f63cf068f8bd938761ab45d860b4e99`,
  `model.pt` 834,498,963 B, sha256 `33fee6cde5e9847b011cb0ff1ca7c3c621db95990c0b2730597f6f434e795d36` (the HF LFS oid; verified
  after download on node2). Apache-2.0 for code and weights. Package `ultrams` 0.3.2.post1 (PyPI wheel, pure Python).
* The file is used byte-identical. It is loaded with `torch.load(weights_only=True)`, fp32; nothing is converted.
* Pretraining (authors' code and data cards; DD report 06-12): 160,641,162 spectra from GNPS-labelled MassIVE open-format
  files (snapshot 10-08-2025), 93% positive mode. Masked-peak reconstruction, then RT and polarity stages from file
  metadata. No structures or library labels are used.
* Gaps, recorded now:
  * the raw-file-to-shard code is not released, so the corpus can be downloaded but not rebuilt;
  * no corpus/test overlap check exists. Our dev spectra may be in MassIVE. This is label-free exposure only, but it can
    make dev numbers optimistic; the LB probe decides.
* Only the Unsupervised checkpoint is used. MoNA-Contrastive and Search are not used: their training code is not released
  and they are trained on labelled spectra.

## Engineering checks (done before this file; no labels involved)
* Package preprocessing unchanged: top 150 peaks by intensity, max-normalised, clipped to [0,1], m/z-sorted; precursor m/z
  as an extra token. Only non-finite peak pairs are dropped beforehand (the package raises on them). A spectrum with fewer
  than 3 peaks with m/z > 0, or a precursor that is not finite and positive, is skipped per spectrum.
* Batched vs single `encode()`: minimum cosine 0.99999988 (50 spectra). CPU (4 threads) vs GPU fp32: 0.99999988.
  TF32 vs fp32 on GPU: minimum cosine 0.999999 (4,000 spectra).
* Speed: CPU 4 threads 0.12 s per spectrum, so Kaggle inference runs on CPU, fp32. A6000 TF32 about 550 spectra/s.
* All 2,539,608 rows of the official `train.parquet` (sha 9423f90e) are embedded once, row-aligned, TF32, stored fp16.
  Head training and the pool-test queries both read this one table.

## U-head (frozen UltraMS plus own heads)
* **Spectrum side:** the frozen 1024-d UltraMS embedding concatenated with the CAS9 META vector, then
  LayerNorm, Linear 1024, GELU, two residual blocks, LayerNorm, Linear 512, L2-normalised.
* **Molecule side:** the CAS9 molecule tower (MOL_DIM 6,323 multi-view features from the `/dev/shm/casmi26_prep_v1` cache),
  width 1024, two residual blocks, 512 out, random initialisation.
* **Loss:** symmetric InfoNCE with in-batch negatives (learnable temperature, init log 14 as CAS9), batch 4,096 spectra.
  timsTOF rows weigh 3 in the loss (they cannot be augmented once the embedding is frozen). Plus 0.3 × BCE of a
  fingerprint head (Morgan r2 4096) on the spectrum side, as the CAS9 FP auxiliary.
* **Data and split:** exactly the CAS9 fold-safe rows. The 3,110 excluded identities (manifest 0c1b5b28) are removed;
  identity split `h64(ik14+'fpval') % 100`: 0 dev_sel, {1, 2} blind, ≥ 3 train. Rows the package rejects are dropped.
* **Schedule:** AdamW lr 1e-3, weight decay 0.01, 1 epoch linear warmup then cosine, 12 epochs, seed 20261206.
  Every epoch is kept, with train and dev_sel loss and the gap in %.
* **Epoch selection:** dev_sel only. For each dev_sel spectrum, the truth is ranked among all fold-safe identities with
  the same molecular formula; MRR over spectra. Never BLIND, never a pool.

## Proof: the pool-test harness (`cas9_pool_test.py`, model swapped)
* **Pools:** the PubChem rows (src == 1) of the L350-F prefilter top-300; FRESHDEV 297, NP-DEV 324, BLIND 2,000.
  The U-head never trained on any of these identities.
* **Query score:** as for CAS9: the sum over the query's spectra of w · cos(z_spec, z_mol), with w = log1p(n_peaks)
  normalised. Spectra the package rejects are left out; a query without any usable spectrum scores 0 for all candidates.
* **Arms,** all MRR@25 with every query in the denominator, 5-fold LambdaRank by query (the harness's own parameters):
  * LR_A0 = RAW (v7 probability-Tanimoto);
  * LR_AU = RAW + U;
  * LR_AU_SW = RAW + U from the query with the nearest truth mass (swapped control);
  * LR_A3 = RAW + CAS9-base; LR_A3U = RAW + CAS9-base + U.
* **Primary gate** (the harness's pre-registered CAS9 gate, unchanged, applied to U). All three conditions must hold:
  * LR_AU − LR_A0 ≥ +0.005 with lo90 > 0 on at least two of the three sets;
  * no set below −0.005;
  * swapped share ≤ 0.5 on every set where the gain is positive.
* **Reported, not gating:**
  * LR_A3U − LR_A3, i.e. whether U adds over CAS9;
  * U solo vs RAW solo and vs CAS9 solo, paired per query, 90% bootstrap.
* **Multiple comparisons:** one head, one selected epoch. No second head is trained if this one fails the gate.

## V39z (only if the primary gate passes)
* **Base:** V39s (0.385, nb 0b50013f). If V39x scores ≥ 0.389 before V39z launches, V39x becomes the base, and that is
  recorded at launch. V39y is never taken over as a base.
* **One change:** the U-head channel after the driver. Per molecule:
  * the query score above, over the test parquet's spectra for that molecule;
  * scored candidates at main ranks 2–25 are reordered by (−score, main rank) within their own slots;
  * main top-1 frozen; unparsable SMILES keep their slot; fewer than 2 scored: abstain.
  * Then `fusion_cell.fuse_bundle` with the fixed RRF 7804457, and an assertion that no top-1 moved. Same code path as V39x
    (`atlas_rerank.reorder`).
* **The 4 layers:** candidates (V39s), forward simulation (only if V39x is the base), FP plus prior plus U-head, and a
  fixed RRF as layer 4. No new LambdaRank: there are no driver outputs on held-out molecules to train one on honestly.
* **LB window:** [0.378, 0.405]. With top-1 frozen, only truths at ranks 2–25 can move.
* **Decision rule:** ΔLB ≥ +0.004: keep; ΔLB ≤ −0.004: drop; otherwise a tie, and the simpler version wins.
* **Slot rule:** no slot if the fused submission is byte-identical to the base, or if fewer than 40 of 400 molecules
  have a changed order.
* **Execution check:**
  * (a) `submission.main.csv` sha equals the base submission;
  * (b) the fused sha equals the dry-run kernel's fused output.
  Then a claim, 10 minutes, an independent review, and the canonical guard.
* **Kaggle packaging:**
  * dataset `develuse/casmi26-ultrams-unsup-20261206`: `model.pt` byte-identical, the wheel, LICENSE, and a generator
    notebook that downloads the pinned revision and checks the sha;
  * dataset `develuse/casmi26-ultrams-head-20261206`: head weights, training-script sha, config, data manifest (train
    9423f90e, exclusions 0c1b5b28, seed) and per-epoch train/dev metrics;
  * a registry entry for both.

## If the gate does not pass
* No V39z slot.
* The head is still exported as a dataset, labelled "no OOS gain" (owner wish: our own trained models on Kaggle).
* Codex's separate channel (query vs UltraMS embeddings of ICE/GL-predicted spectra, `ultrams-cpu-bridge-20261206`) is not
  covered by this gate. It needs its own pre-registration.

## Addendum, 6 December 2026, 01:08 UTC (engineering only; still no trained head, no pool score)
* **Transformers version.** node2's global environment has transformers 5.12.1, while the package declares `<5`. The same
  2,000 train spectra were embedded on CPU under 5.12.1 and under 4.57.6: minimum cosine 0.99999964. The row-aligned
  table made under 5.12.1 therefore stands. On Kaggle the wheel is installed with `--no-deps` and the image's own
  transformers is used; the dry-run kernel records the version.
* **Smoke run.** 30 steps on the rows embedded so far: the pipeline runs end to end (data, loss, evaluation, checkpoint,
  selection). Its numbers are a pipeline test only and are discarded.
* **Train/dev gap metric.** The InfoNCE eval losses are not comparable between train and dev_sel: a 4,096-row dev batch
  holds about 10 spectra per identity, so it has far fewer unique negatives. The reported gap is therefore the same
  formula-MRR on 2,449 sampled train identities (K ≤ 3 spectra, as dev_sel), `gap_pct_mrr`. Epoch selection is
  unchanged: dev_sel formula-MRR.
* **Kaggle generator** `develuse/casmi26-ultrams-unsup-fetch` v1 pushed at 01:07 UTC: `model.pt` and the wheel from the
  pinned URLs, sha256-verified (wheel `ae28da50…` = the PyPI JSON digest), plus a receipt.

## Slot rule applied, 6 December 2026, 03:05 UTC

**Dry-run v1** (`casmi26-v39z-ultrams-dryrun`, ERROR 02:38 UTC).
* The channel itself completed: 400 molecules reranked in 765 s on CPU.
* It then stopped at its own pandas-free assertion. The importer was transformers → `sklearn/utils/fixes.py`, which does
  `try: import pandas except ImportError`.
* Fix (commit 4e9e198): `sys.modules['pandas'] = None` after `build_pc_index`, so sklearn's own fallback runs. A hard pandas
  dependency would still raise.
* The scoring path is unchanged. Engineering only: no labels involved.

**Dry-run v2** (COMPLETE 03:04 UTC). Read after the slot rule above was written. Compared with V39s v1 (`38f8b8b2`):
* `submission.main.csv` sha256 `38f8b8b2…` = V39s v1, so execution check (a) passes at dry-run level.
* Fused `submission.csv` sha256 `4aa95359b2decbc8fa45a6fde5f2b325f66546a5fdf2e2e8350666e75738f150`. It is not byte-identical to
  V39s.
* Order and candidates:
  * 400 of 400 molecules have a changed 25-candidate order (threshold 40);
  * top-1 moved in 0;
  * candidate sets are identical;
  * median 20 of 25 slots moved.
* Channel audit:
  * 1,213 of 1,213 spectra embedded; 10,000 of 10,000 candidates scored; 0 abstain;
  * `u_top1_differs` 130 (descriptive, frozen);
  * transformers 5.20.2, torch 2.11.0+cpu;
  * `pandas_imported` false.
* V39z vs V39x fused: 400 of 400 molecules differ in order, so the two submissions are not duplicates.

**Result: the slot is used.** It follows the execution check (b) on the live kernel `casmi26-v39z-v39s-ultrams` v2 (nb
`f4d1e100`): the fused sha must equal `4aa95359…`. Then a claim, 10 minutes, an independent review and the canonical guard.
The base stays V39s unless V39x has scored ≥ 0.389 before launch.
