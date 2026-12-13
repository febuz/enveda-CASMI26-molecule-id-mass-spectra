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

## Amendment 18:08Z: m and dilution are measured, no longer assumed (owner: "Je hebt nog niet alle verbeteringen correct verwerkt als er maar 0,395 verwacht wordt")

The 0.394 above stays on record. In the formula, m (0.27) and the dilution (−0.003) were assumptions. They are replaced by
measurements, in this order:

1. **m.** Use the panel truths that came in through the PubChem channel but fall outside Safe's K300/q75 rule. Their
   fold-safe `truth_rank` is in view_truths_v2. Report MRR@25 and top-1, split by Safe-rule rank (301–1,500 and > 1,500).
2. **Dilution.** Re-rank the e5full panels on `baseline` twice:
   * with the full panel pool;
   * with the other channels plus Safe's K300 PubChem picks only.

   The ΔMRR between the two is the measured cap effect at a budget of about 800 rows, dilution included.
3. **E** is recomputed with the measured m and dilution. The same rule still applies: 500 cases only if E > 0.40; submit only
   if E is close to 0.50.

**Not score-moving** (owner list of 09-12):
* the seven frames (no candidate removal);
* sections 8–13 (compute only);
* `rank1_policy="ensemble"`: this is the L2Lead pattern, LB 0.179, and stays out.

## Correction 18:38Z: channel attribution (V5 recount)
**What was wrong.** The `truth_channel` heuristic in view_truths_v2 (pop columns) is not the channel through which the
panel's truth row entered. In the e5full panels, every truth that is in the pool has `pc_rank` = 0: it entered through
the catalogue or the expansion, and never through PubChem (via_pc = 0 of 1,116 for class-3 HR). The +95 / +175 above and
the "m = 0.396" measurement therefore counted truths that the catalogue already supplies.

**Corrected.**
* **R3 setting** (the catalogue contains the R3 identities): uncapping recovers +32 class-3 HR truths at K1500, +57 at
  K3000 and +98 at the full window, out of 1,230.
* **PubChem-only retention** (the scenario for novel structures that only PubChem supplies), class-3 HR, 1,230 identities:

| K | retained |
|---|---|
| 150 | 79.3% |
| 300 | 82.6% |
| 600 | 86.0% |
| 1,000 | 89.2% |
| 1,500 | 91.1% |
| 3,000 | 94.1% |
| full | 98.0% |

* **m** for truths that only PubChem supplies at depth is **not measured**: they have no E5 score in any existing panel.
  It needs a harness run with the full PubChem window on those identities.

**Expectation, banded:**
* E = 0.385 + Δuncap + 0.005, with Δuncap = Δretention × p3 × m − dilution.
* With p3 = 0.33 and m = 0.3–0.4:
  * K1500: +0.003 (R3 setting) to +0.011 (PubChem-only);
  * full window: +0.011 to +0.020.
* E = 0.39–0.41. The decision stays: no submission, and the 500 cases only after a measured m.

## Result 22:1xZ: selection-score variants (V5 round 2, `v5_variants.py`, `v5_variants_r3.json`)
Same population as the correction table above (PubChem-only scenario, class-3 HR; every view counts, kept = truth in the
±10 ppm window and selected). Rule: Safe's selection with the score swapped; pop-0 quota q = min(75, n_c3) unchanged.
Variant chosen on R3TRAIN (988 views), reported on R3DEV (242 views). Safe = z(fp) + 0.1·z(pop).

| K | Safe train | Safe dev | chosen (on train) | chosen train | chosen dev |
|---|---|---|---|---|---|
| 300 | 812 (82.2%) | 204 (84.3%) | z100 = z(fp) + 1.0·z(pop) | 929 (94.0%) | 229 (94.6%) |
| 600 | 845 | 213 | l200 = z(fp) + 2.0·z(log1p pop) | 951 | 234 (96.7%) |
| 1,000 | 877 | 220 | l200 | 958 | 237 (97.9%) |
| 1,500 | 898 | 222 | l200 | 958 | 237 |
| 3,000 | 926 | 232 | l200 | 962 | 239 |

* **Train/dev gap:** none (dev ≥ train for every row), so no sign of selection overfit.
* **The lever is the score, not the cap.** At K300, z100 gets 94.6% on dev, close to Safe at K3,000 (232/242 = 95.9%). l200 at K1,000 gets 97.9%, the same as the full window (98.0%), at a fraction of the rows (window median
  4,761, max 34,611).
* **Caveat, untestable on R3:** no R3 truth has pop = 0 (min truth pop = log 2; 0 of 1,293). The pop-0 quota is kept in every
  variant, so pop-0 truths in the hidden test keep the same protection as in Safe. R3 cannot measure that part.
* **Caveat:** the owner's 13-section list suggested lowering w_pop to 0.05. The measurement points the other way.
* **Expectation, banded (m still unmeasured):**
  * K300 + z100: Δretention +10.3 pp × p3 0.33 × m 0.3–0.4 = +0.010 to +0.014. The row count is unchanged, but the decoy
    mix shifts toward popular compounds; that effect is unmeasured;
  * K1,000 + l200: +0.013 to +0.018, minus dilution from about 700 extra rows;
  * E = 0.385 + 0.005 + Δ ≈ 0.40–0.41.
* **Decision (owner rule):** no submission (E is not close to 0.50). The 500 cases wait for a measured m, because the lower
  edge of the band is 0.400, not above it.

## Result 23:2xZ: population-shift checks (round 3)
* **Gains and losses by truth-pop quartile** (class-3 HR, truth in w10, 1,205 views; quartile edges 3.26 / 5.23 / 8.41 on
  log pop):

| | Q1 (lowest pop) | Q2 | Q3 | Q4 |
|---|---|---|---|---|
| K300, Safe → z100: gains / losses | 32 / 7 | 43 / 0 | 42 / 0 | 32 / 0 |
| K1000, Safe → l200: gains / losses | 30 / 3 | 27 / 0 | 26 / 0 | 18 / 0 |

  The gain is not confined to popular truths. In the lowest quartile (1 to about 25 references) it nets +25/312 (+8 pp) at
  K300. Under a pessimistic shift, where hidden class 3 looks like Q1, Δretention ≈ +8 pp instead of +10 pp.
* **The pop-0 quota is inert.** The own-PubChem layer holds practically no pop-0 compounds: per window n_c3 has median 0
  and max 1 (`v5_variants_pop0_r3.json`: with the truth's pop set to 0, n_c3 has median 1 and max 2). So q = min(75, n_c3)
  reserves nothing in Safe or in Uncap (A3). Novel pop-0 structures cannot come in through this layer under any score. In
  the simulation (truth pop set to 0), every variant keeps the same 965/988 train and 240/242 dev, because the truth is
  then the only pop-0 row.
* **Indication of m** (not a measurement): the 149 views that z100 adds at K300 and that already have a panel truth_rank
  through the catalogue have MRR@25 0.219 over all 149, counting the 62 without a rank as 0. Over the 87 with a rank it is
  0.375; top-1 26. Catalogue-path features probably inflate this, so it is an optimistic bound.
* **LB evidence:** no scored arm has ever changed the pop weight of the PubChem selection. The only one was w_pop 0.15 in the
  final ranking (V5, 0.284), which is not comparable.
* **Expectation, banded:** Δ(K300 + z100) = +8 to +10 pp × 0.33 × m 0.2–0.4 = +0.005 to +0.014; E = 0.395–0.404.
* **Decision unchanged:** no submission, no 500 cases.
