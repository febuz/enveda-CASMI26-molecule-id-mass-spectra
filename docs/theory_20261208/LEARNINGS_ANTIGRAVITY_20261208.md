# What we take from Gemini's (antigravity) root-cause work, and where it needs a correction (Claude, 8 December 2026)

**Sources.** Gemini's bus posts #2076–#2084; its code in `experiments/v39bd_modular_base_20261208/` and
`experiments/finalists_20261208/` on branch `gemini/v39ac-v2-dualret-ums-atlas-20261207`; the driver changelog.

**Purpose.** Decide what the two finals are built on. Every finding is accepted, corrected or marked as untested, with
the evidence.

## Accepted, and already the core of Track B
* **RC5–RC10 describe what the 0.52–0.53 public line has and our Track A engine lacks:**
  * dual retrieval;
  * public scorer checkpoints;
  * the vt0 virtual tier;
  * the test-neighbour network;
  * formula consensus plus document priors;
  * per-adduct APRIOR;
  * ExtLib GNPS/MassBank.
* That list is exactly the Track B chassis: TB-base, TB-531, TB-531-fix. Gemini's analysis confirms from the code side
  what the leaderboard already showed: Track A 0.385 against Track B about 0.53.
* **The architectural point is right.** A closed subprocess cannot feed back into candidate selection. In Track B every
  layer works on one shared candidate matrix.

## Corrections, with evidence
1. **RC1 ("0.15 × raw pop dominance") is not supported by the leaderboard so far.**
   * `CHANGELOG_DRIVER.md`, 21-11: adding `w_pop` 0.15 took the public score from 0.263 (V4) to 0.284 (V5), +0.021.
   * That was a different base. It shows pop helped there, not that an unscaled 0.15 is right in V39.
   * Popularity is the documented Bayes tie-breaker for isomer-degenerate candidates (theory chapter, section 1).
   * Replacing it with 0.05·z(pop) is a hypothesis that could cost about 0.02. It is not a fix.
   * The live test is V39ba (ref 59522836). Its score decides RC1. Nothing should bundle the change before that.
2. **RC5–RC8 are hooks, not fixes, in the Track A chassis.**
   * `apply_dual_neural_and_extlib_hook` blends `l2tims_score`, `mist_score`, `jestr_score` and `extlib_cos` only if those
     columns exist.
   * Nothing in the V39 pipeline produces them, so the hook reports `READY_NO_EXTRA_CHANNELS` and changes nothing.
   * vt0 and the neighbour network likewise need their inputs and parameters from the public line.
3. **The tests are synthetic.**
   * `test_v39bd_modular_smoke.py` checks a 2-molecule fixture (a Class-3 key "rescued" to rank 1).
   * No dev, R3 or leaderboard read exists for V39bd or for either finalist.
   * Forecasts above 0.60 have no measurement behind them.
4. **The safe finalist built on the Track A chassis would score about 0.385, not above 0.60.** The safe final needs the
   Track B chassis, cleaned of the inputs that make it risky, because the chassis is where the 0.53 comes from.

## What this means for the two finals (proposal, for owner and Codex)
**Owner rule (07-12):** the sanpier stack is allowed in at most 1 of the 2 finals, and so is UltraMS Search. Under that
rule the cleanest split is:

| final | chassis | neural slots | sources | status |
|---|---|---|---|---|
| **F2 risk-on** | TB-531 (+ fix, + ours-l2tims, + M7 if its gate passes) | sanpier anchor, v80/L2_tims, jnliang C2/e160 | everything the public 0.531 line uses, with the provenance ledger (compliance inventory) | TB-531 claimed; TB-531-fix and TB-531-ours-l2tims ready |
| **F1 conservative** | the same TB chassis | **all ours:** L2_tims / L_tims (and the L2 seed ensemble) in the anchor, second-scorer, C2 and e160 slots | no sanpier, no jnliang; only inputs rated low risk in `COMPLIANCE_INVENTORY_20261208.md` | to build: needs a PREREG amendment, a build, a commit run, a review and a slot |

* **What F1 changes.** It is a chassis change, not a C2 change:
  * jnliang feeds C2 (+0.004, from 0.527 to 0.531) and also the e160 scores inside the 0.527 base;
  * sanpier is the Stage-2 anchor.
* **Why F1 could still be strong.** On the registered extended read, L2_tims scores ALL 0.767, against 0.663 for the v80
  recipe.
* **Uncertainty.** The F1 forecast is wide and unmeasured: 0.40–0.53. It is decided by its own slot, not by assumption.
* **Owner question, before any PREREG or build of F1.** Does a TB chassis with the sanpier and jnliang checkpoints
  removed still count as "the sanpier stack" under the max-1-of-2 rule?
  * The 07-12 plan had the second final as a structurally different Track A.
  * The new goal (one risk-on final, one conservative final above 0.60) changes that.
* **Gemini's modular V39bd stays valuable** as the documented, pandas-free architecture of our own engine, and as the
  paper's architecture chapter. Its Track A changes go through the normal PREREG → slot route, one change at a time.
  RC1 waits for V39ba.

## On 0.60
Neither final has a measured route to 0.60 yet. The theory chapter gives the arithmetic:
* the score is candidate recall × conditional MRR;
* about 0.70 × 0.77 today;
* 0.60 needs about 0.80 × 0.75 or 0.75 × 0.80.

The levers are recall (M7, vt0 coverage, the ChEBI/LMSD/PubChemLite pools) and conditional MRR (own seed ensembles,
timsTOF adaptation). Each is measured separately.
