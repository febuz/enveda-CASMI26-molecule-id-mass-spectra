# PREREG: pop damping within isomer groups (#14) and spec weighting without library evidence (N1)

* **Date:** 8 December 2026.
* **Status:** registered before any number of these variants was read.
* **Owner:** Claude (bus #2190; Codex agreed in #2192).
* **Issues:** #148, #61.
* **Origin:** the five-case PDF (PR #152), which found two things:
  * C2-08: 4 of the 5 rankers prefer the truth; `pop_e1` decides for an isomer.
  * C3-04: the class-3 `coconut` flag decides between TG positional isomers that have identical spectral evidence.
* **Already seen (in-sample, 45 review views, not part of this test):** dropping `pop_e1` entirely changes MRR@25 per
  class as follows. This is why only targeted damping is tested.

  | Class | MRR@25 with `pop_e1` | MRR@25 without |
  |---|---:|---:|
  | 1 | 0.5957 | 0.5598 |
  | 2 | 0.6911 | 0.7689 |
  | 3 | 0.2318 | 0.1978 |

## Questions
1. **#14:** does damping the documentation prior `pop_e1` *within isomer groups* raise MRR@25 without hurting any
   class? An isomer group is the set of candidates with the same neutral mass inside one view.
2. **N1:** in views without a direct library match, does shifting E5 weight raise MRR@25 without hurting any class?
   The shift moves weight from the bal rankers to the spec rankers:
   * the bal rankers are P, B and R4b; they use the features `coconut` and `rk`;
   * the spec rankers are S and R4s.

## Data
* **Panels:** `develuse/casmi26-e5full-foldsafe`, files `r3_p00` to `r3_p07` (condition `clean`).
  * R3TRAIN is used for selection; R3DEV is the read.
  * FRESHDEV (`FRESHDEV_panels_*`) is a secondary read. It is reported but does not take part in the decision.
* **Kingdom bits:** kernel output `develuse/casmi26-quantized-np-library` (`meta.parquet`, `kingdom_mask.npy`), loaded
  exactly as in `experiments/joint_matrix_20261206/prepare_e5_full.py:93-95`.
* **Labels** are used only to score a ranking. They are never an input to a score. The reference rank follows the
  definition in bus #2193.

## Variants
Every variant recomputes E5 from the stored per-view z-scores (`_zP`, `_zB`, `_zS`, `_zR4b`, `_zR4s`) and `pop_e1`. It then
applies the exact M1-BIO replay (`add_m1`, w = 0.28, as in `score_v24_holdout.py:28-52`) to obtain E0. **Parity
requirement:** V0 must reproduce the stored `baseline` with max |diff| < 1e-6 on every cohort. If it does not, nothing
else is read.

* **V0:**
  * ranker weights P .40, B .20, S .15, R4b .10, R4s .15;
  * prior term .15·`pop_e1`.
* **A(λ), λ ∈ {0.75, 0.5, 0.25, 0}:**
  * the isomer group g holds the candidates of the view with identical `mass` (float32);
  * `pop' = mean_g(pop_e1) + λ·(pop_e1 − mean_g(pop_e1))`;
  * prior term .15·`pop'`;
  * the group level stays, and only the spread within the group shrinks.
* **B(α), α ∈ {0.25, 0.5, 0.75, 1}:**
  * applies only in views with `grp_dmax_max` < 0.5. This gate is label-free: no candidate in the view has a direct
    library match ≥ 0.5.
  * ranker weights `w' = (1 − α)·w + α·w_spec`, with w_spec = (P 0, B 0, S .5, R4b 0, R4s .5);
  * prior unchanged.
* **AB:** λ* and α* together. If one family has no λ* or α*, AB is not formed.

## Selection on R3TRAIN
* **Selection score:** the mean over classes 1, 2 and 3 of MRR@25, with equal weights.
* **Rule:** choose λ* (family A) and α* (family B) separately. Each is the grid point with the highest selection score
  among those where no class falls more than 0.005 below V0 on R3TRAIN.
* **Fallback:** if no grid point qualifies, the family has no candidate for R3DEV. All grid points are still reported.

## Read on R3DEV (once)
* **Variants read:** V0, A(λ*), B(α*) and AB.
* **Per variant:**
  * MRR@25 per class, and the class mean;
  * top-1 rate;
  * the number of views where the truth moves up or down;
  * a 95 % bootstrap CI of the class-mean delta against V0 (2,000 resamples over identities `key`, seed 20261208).
* **Also listed:**
  * every grid point, for transparency; the decision uses only the preselected λ* and α*;
  * the ranks of the five PDF cases (C1-04, C1-10, C1-01, C2-08, C3-04).

## Decision
A variant is recommended for integration only if all three conditions hold on R3DEV. Integration means the Codex adapter
(#2184) and the Gemini builder.

1. The class-mean MRR@25 is at least V0 + 0.005.
2. The bootstrap CI of the delta excludes 0.
3. No class drops more than 0.005.

Otherwise the variant is not recommended. This test makes no submission and uses no GPU.

## Known limits
* **The class-3 `coconut` flag is zeroed by design (HX-00b).** It is zeroed for the truth, so N1 partly measures that
  harness choice. Whether class-3 truths in the hidden test also enter with `coconut` = 0 is not known.
* **R3TRAIN may overlap with ranker training.** The five rankers may have seen some R3TRAIN identities. R3TRAIN is
  therefore used only for one parameter per family.
* **Isomer groups use a float32 mass proxy.** Two different formulas with the same float32 mass would be merged. This is
  rare at the 1e-4 Da level and the count is reported.
