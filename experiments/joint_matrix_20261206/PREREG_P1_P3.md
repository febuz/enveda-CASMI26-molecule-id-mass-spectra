# Pre-registration P1–P3: joint matrix on r3 panels, meta-ranker E1, confidence gate (Claude, 6 December 2026, 10:21 UTC)
Plan: `docs/PLAN_INTEGRATED_RANKER_2026-12-06.md` with the codex addendum (PR96/PR97).
Inventory: `joint_matrix_inventory.json` (PR98).

**Written before any E1 or gate number exists.** The only number known so far is the E0 anchor, which reproduces codex's
`loss_budget_report.json`.

## Facts this rests on (checked 10:16–10:20 UTC)
* **r3 panels.**
  * 1,800 NP queries; 4,608,961 rows; 75 T9 harness columns.
  * One SMILES per (mid, cand_key).
  * Up to three **class views** (`cls`) per query: class1 has 996 views, class2 1,800, class3 1,800.
* **Parity.** The r3 harness reproduced the FRESHDEV T9 panels (`runs/r3/parity/parity_accept.json`, 30-11):
  * candidate sets, labels and spectral features are identical;
  * float-level residuals in 4 of 24 groups.
* **Not in the panels.** The V39s stages after T9 (E5 ranker, BIO5, M2/M3) are absent. So E-results are T9-level evidence,
  not V39s production parity.
* **Exposure.** All 1,800 identities are in exclusions 0c1b5b28, so none is in our CAS9 / U-head / FPNet training split.
* **Roles (C1).**
  * R3TRAIN: 3,087 views, 1,200 identities.
  * R3DEV: 750 views, 300 identities, split 150/300/300 over class 1/2/3.
  * E0 anchor: C1 `baseline` gives R3DEV MRR@25 **0.5068**, equal to codex's value.
* **Independent check.**
  * FRESHDEV (300 identities): **0 overlap** with r3, and its T9 panels exist (`runs/s1v7/panels`).
  * NP-DEV: **300 of 324 identities overlap** r3, so it is **not** used as a check for anything trained on r3.

## Fixed design
* **Group** = view (mid, cls). **Folds** = 5-fold GroupKFold by identity (`key`) within R3TRAIN.
* **Bootstrap** on identity clusters: 2,000 resamples, seed 20261206, lo90.
* **Label** = exact metric key match (y ∈ {0, 1}).
* **E0:** C1 `baseline` order.
* **E1:** LambdaRank on the r3 columns plus the UltraMS family as **one** block. The block is U, plus per-view z-score, rank
  and margin of U. LightGBM parameters are the pool harness's `prm`; boosting rounds are chosen by inner CV on R3TRAIN only.
  * E1 is read once on R3DEV.
  * After U scores exist for FRESHDEV T9 panels, E1 is read once on FRESHDEV.
* **E1 without U** (same pipeline, U block dropped) is the paired control for the UltraMS leg. The UltraMS leg is
  "E1 − E1 without U".
* **P3 gate.** P(top-1 correct) is a LightGBM binary model on view-level features:
  * the driver margin, dmax, dmargin, agreement of the top-1s, and U margin;
  * trained out-of-fold on R3TRAIN.
  * The meta-ranker may replace the baseline top-1 only where P < θ. Otherwise the baseline top-1 stays first and the rest
    is reordered.

## Class mixture (the V39w lesson)
* Results are always reported **per class** (1/2/3).
* The panel's own mixture is never the deciding number.
* **Deciding scenario S1 ("lock-heavy", LB-like): class weights 0.97 / 0.02 / 0.01.** This follows from 389/400 test
  molecules being library-locked and V39w's −0.039 from flipping them.
* S2, the panel mixture, is reported only.
* **Class-1 non-inferiority** must hold:
  * Δ MRR@25 on class 1 ≥ −0.002;
  * top-1 changes among class-1 views whose baseline top-1 is correct ≤ 1%.
* θ is chosen on R3TRAIN out-of-fold as the largest-gain θ that meets class-1 non-inferiority. It is never chosen on R3DEV,
  FRESHDEV or the LB.

## Decision rule for any LB probe from this line
* Δ S1-MRR@25 ≥ +0.004 with lo90 > 0 on **both** R3DEV and FRESHDEV;
* class-1 non-inferiority on both;
* no class below −0.005.

Otherwise there is **no slot**, and the result is reported as is, favourable or not.
* A probe needs a measured Kaggle runtime for every added channel.
* It goes through the normal chain: claim, 10 minutes, independent review, guard.
* The Search channel S may enter only as a separate arm, and in at most one of the two final selections (owner
  exception).

## Addendum, 6 December 2026, 10:35 UTC (no E1 or gate number exists)
* **The FRESHDEV T9 panels have only class2 and class3 views.** There are 300 queries and no class1 view: 537,821 rows and
  268,923 unique (mid, cand_key).
* So on FRESHDEV:
  * S1 (97% class 1) is undefined;
  * class-1 non-inferiority cannot be measured.
* The decision rule therefore becomes:
  1. **R3DEV:** Δ S1 ≥ +0.004 with lo90 > 0, class-1 non-inferiority, and no class below −0.005.
  2. **FRESHDEV:** the per-class Δ for class 2 and class 3 must not be below −0.005 for either class, and their mean must
     have lo90 > 0.
  3. Class-1 evidence comes from R3DEV only. This is stated as a limit for any probe.
* U is scored on the FRESHDEV T9 panels in the same run as r3: one CAS9 prefix load, same head and same code.

## Addendum, 6 December 2026, 10:44 UTC: E1 feature set made production-faithful (no E1 or gate number exists)
* Reading C1's `prepare.py` showed that `baseline` is the full E5 recipe:
  * fp_mlp recomputed with FPNet v7;
  * the rk fix;
  * the PCP300 view;
  * five rankers (P, B, S, R4b, R4s), z-scored and weighted, plus pop_e1;
  * the M1 prior.
* The raw r3 panel columns are therefore *not* the features production uses (fp_mlp, rk, pop and the candidate set all
  differ).
* **Changes:**
  * E1 and E1noU now use `prepare_e5_full.py`. This is C1's `prepare.py` with only four changes: all numeric columns kept;
    the FRESHDEV T9 panels added; a new output directory; set-prefixed file names.
  * **Features** = the union of the five rankers' feature lists, plus their per-view `_s*`/`_z*` scores, plus `pop_e1`,
    `_e5` and `baseline`. The meta-ranker therefore sits on top of the existing ensemble.
  * The r3 rows must reproduce C1's `baseline` exactly. This is asserted, and the run aborts otherwise.
* Unchanged: everything else in this file (groups, folds, parameters, metrics, mixtures, class-1 rule, decision rule).
* The prior reproduces C1 (sha d95e7b3c).
