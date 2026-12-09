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

## Amendment 17:25Z (per date -u): owner rule and decision rule, written before the V5 result

**Owner (09-12, verbatim):** "Toon eerst aan met eigen berekeningen dat het beter is op Colab en Kaggle met GPU en dien alleen in als we dicht bij 0,50 komen naar verwachting, voer als we boven 0,40 uit komen naar verwachting de 500 cases uit en sla ze op in een nieuwe map de pdfs".

**Submission.** None, under any V5 outcome. The highest possible centre is about 0.385 + 0.03 + 0.01, well below "close to 0.50".

**Expectation formula (LB public):**

  E = 0.385 (MA-C104 centre) + Δuncap + ΔV3

* **ΔV3 = +0.005** (band 0 to +0.01, session 2). It cannot be measured on R3, which has 0 timsTOF.
* **Δuncap** is built in three steps:
  1. **Recall gain.** Δrecall = recall(w10, K1500, qK4) − recall(w10, K300, q75). Measured in `v5_retention.py`:
     * held-out (FPNet v5 excludes all R3 identities);
     * on class-3 high-resolution views;
     * the "other" channels (catalogue / expansion) count as kept in both arms.
  2. **Converted to LB** as Δuncap = Δrecall(class3_hr) × p3 × m.
     * p3 = class-3 share of the hidden test: 0.33 (band 0.2–0.5).
     * m = conditional MRR of a recovered truth: 0.27 (band 0.20–0.37). These are the measured PubChem-channel truths at selection rank 151–1500 in view_truths_v2.
  3. **Dilution cost: −0.003** (band 0 to −0.01). More distractors in ranks 2–25; rank 1 is locked to the E5 leader.
* **Validity gate.** The parity check must reproduce at least 90% of the panel's own PubChem-channel truths under the panel rule. Otherwise V5 is not valid and E keeps the centre 0.39.

**Decision.**
* **500 cases:** run them (PDFs to a new folder) only if E > 0.40, i.e. if Δuncap > +0.010.
* **Shifted window:** reported as a separate arm. It is not part of E.

## Result V5 (17:44Z per date -u; `v5_report_r3_full.json`, node2, 236 s)
**Run.** 1,500 R3 identities (3,837 views). FPNet v5 excludes all of them.

**Validity gate: passed.** The panel rule reproduces 867 of the 875 PubChem-channel truths (99.1%).

**Window sizes at ±10 ppm:** median 4,761, p95 16,409, max 34,611. 5 of 1,500 windows exceed 30k, so A2 rarely applies.

**Class-3 high-resolution (1,230 views):**

| arm | recall | Δ vs Safe K300/q75 |
|---|---|---|
| panel pool (R3 harness rule) | 1,116 | +83 |
| Safe K300, q75 (MA-C104) | 1,033 (84.0%) | — |
| K600 | 1,071 | +38 |
| **K1500, qK4 (Uncap)** | **1,128 (91.7%)** | **+95 (+7.7 pp)** |
| K3000 | 1,163 | +130 |
| full window | 1,208 | +175 (+14.2 pp) |
| shifted window [−5.5, +1.5], K1500 | 1,027 | −6 |

* The panels' PubChem rule (FP top-500 ∪ pop top-300) keeps 83 more truths than Safe's rule. Dev metrics on the e5full panels therefore overstate Safe's pool.
* The shifted window loses 175 truths of 1,205 on R3, which has mixed instruments and no timsTOF. It is a timsTOF calibration and cannot be judged on R3.

**Expectation by the registered formula:**
* Δuncap = 0.077 × 0.33 × 0.27 − 0.003 = **+0.004** (band −0.007 to +0.014).
* E = 0.385 + 0.004 + 0.005 = **0.394** (band about 0.37–0.41).
* Full window: E = 0.400. Runtime about +8 h for stage 5 alone, which is not feasible.

**Decision under the rule: E ≤ 0.40.**
* The 500 cases do not run for Uncap.
* No submission.
