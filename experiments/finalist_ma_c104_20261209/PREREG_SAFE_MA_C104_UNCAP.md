# PREREG: Safe-MA-C104 and Safe-MA-C104-Uncap as a measurement pair (Claude, 2026-12-09 17:12Z per date -u, #61)

Written before any build of Uncap runs and before any score of either kernel.

## Kernels (T4, offline, test runs only; no submission without owner approval)
| kernel | content | notebook_sha256 |
|---|---|---|
| `develuse/finalist-1-safe-ma-c104` v1 | Safe v3 (db239bc9) + C1-01 mass anchor (4cffcdac, ported) + rank1 gate 999 + Stage 10b c104 context ranker (R3TRAIN refit, model b51fb899 embedded). Leader stays E5. | 7031608777a5ad33ef08df1cd9100815246cd6ddb421148d62d8ef6d36f55427 |
| `develuse/finalist-1-safe-ma-c104-uncap` v1 | MA-C104 + `remove_limits.py`. Engine edits: A2 no 30k PubChem pre-trim; A4 pop-only PubChem selection without FPNet probabilities; A3 pop-0 quota max(75, K/4); A8 full CSI prior. Notebook edits: A1 `pubchem_k2` 300 → 1,500; V3 signed ppm with prior −2.0 / σ 1.1 (Claude session 2, a912b56c). | 494f75bed0173fbdc8b5fad16d136a25ed1187091e362f8de644469e52ea6998 |

The single difference within the pair is the limit batch plus V3. B3 (neighbor columns) and the shifted PubChem window
are not in this pair.

## Measured ceiling (view_truths_v2, 4,437 panel views; high-resolution views 3,590)
* High-resolution views lose 135 truths from the pool: 122 "in own PubChem, not selected", 9 not in PubChem, 4 mass.
* Removing the PubChem cap entirely recovers at most 3.4 points of pool recall on these views.
* The recovered truths have a low selection score (FPNet + pop). Expected conditional MRR@25 ≈ 0.27 (the level of
  PubChem-channel truths at FP rank 151–300) or lower.

## Forecasts (LB public; only read if the owner approves a measurement submission)
* MA-C104: 0.37–0.41 (unchanged since REVIEW_REQUEST_SAFE_MA_C104.md).
* Uncap − MA-C104: −0.010 to +0.025, centre +0.008.
  * Limits: +0.003 to +0.02, higher only if the hidden test is mostly class 3.
  * V3: +0.000 to +0.010 (session 2).
  * Risk: more distractors in ranks 2–25.
* Neither kernel is expected above 0.50. Under owner directive cap-0385 neither goes in without explicit owner approval
  as a measurement submission.

## Runtime forecast (commit run = visible test, 400 molecules)
* Stage 5 rises from 5,183 s to 6,600–11,700 s:
  * per-row model A: 2.85 ms/row;
  * model B: 13.5 ms/row;
  * plus about 480k extra rows.
* Stage 8b rises from 2,063 s to about 4,700 s.
* Total about 3.5–5 h, against the stage-5 budget of 27,000 s.
* **Fail rule:** `degraded > 0` or a total above 8 h means K is too high for the hidden rerun; next K = 1,000.

## Readings from the commit runs (label-free)
* **Done line (Uncap):** `pubchem_window_max`, `pubchem_window_median`, `pubchem_windows_over_30k` (how often A2
  applied), `pubchem_no_fpnet_probs`, `pubchem_median_per_molecule` (expected 1,500).
* **Stage 9:** `signed_ppm_groups` (expected 400).
* **Stage times.**
* **Rank-1 changes against MA-C104** on the visible test. These are in-sample, so not a quality measure.
