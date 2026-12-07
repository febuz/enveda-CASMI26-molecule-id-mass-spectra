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

## Addendum, 6 December 2026, 10:34 UTC (no E1 or gate number exists)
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

## Addendum, 6 December 2026, 11:57 UTC: Search channel S (no S number exists; Search embeddings still running)
* **What S is.**
  * UltraMS-Search (HF dsadd4/UltraMS-Search rev 669ac09d, model.pt sha b5975a24) embeds spectra (512-d, unit vectors).
  * S scores a candidate by **spectral kNN with structure transfer**. For each usable query spectrum: the k = 256 nearest
    library spectra by cosine s, weights softmax(s / T) with T = 0.02, and
    S_row(c) = Σ_j w_j · Tanimoto(fp(c), fp(mol_j)).
  * Per query: the rows are averaged with weights log1p(n_peaks), the same weighting as U.
  * fp = RDKit Morgan radius 2, 2,048 bits, chirality off.
  * k, T and fp are fixed here. They are not tuned on R3DEV, FRESHDEV or the LB.
* **Library = the panel harness's own reference rule, per class view** (harness_t9 + harness_t9_r3 / harness_t9_fresh,
  `--novel-hide truth` for both r3 and FRESHDEV):
  * the base is train.parquet minus every spectrum of (identity, query library) for all manifest identities;
  * then up to 3 rows per (inchikey14, ionization mode), ordered by priority (enveda-np-examples, enveda-180, pluskal_ms2,
    rest), then |CE − 30|, then row id.
  * **class1** views: this library as is. The truth can be present through its other libraries, as in production for a
    library-locked molecule.
  * **class2 / class3** views: additionally every row of the truth identity (inchikey14 = key) is hidden.
  * Asserts: no query row is in the library; class2/3 libraries hold no row of the key.
  * S is label-free except for this view construction, which uses the view's identity exactly as the harness does.
* **Arm.** E1+S = E1 plus the S block (S, per-view z, rank, gap, availability), same pipeline. It is a **separate arm** with
  E1 as its paired control. The decision rule above applies unchanged.
* **Limits.**
  * Search's training set is undisclosed (owner exception, at most 1 of the 2 final selections).
  * A Kaggle deploy needs library embeddings (~0.9 GB for the harness-style library, fp16) and Search inference on the test
    spectra. Both get a measured runtime and a replication notebook before any probe.

## Addendum, 6 December 2026, 12:04 UTC: baseline parity result (no E1 or gate number exists)
* The parity assert stopped E1 at load. Rows match exactly (3,083,746 r3 rows, 0 unmatched), but `baseline` differs from C1
  in **41 of 3,837 views (12,365 rows, 0.4%)**, max |Δ| 0.086. Every other view is exact.
* **Our side is deterministic.** The pre-reboot partial run (p00–p02) and the new run give identical `baseline` values.
  The 41 views are whole views (all candidates differ), and the class2 and class3 views of the same query differ together.
  So one query-level input in C1's run differs for about 20 queries. The cause is not identified.
* **Rule from here:**
  * E0 = e5full `baseline`, the same frame E1 is built from, so the comparison is internally consistent. The C1-baseline
    E0 is reported next to it.
  * The parity assert becomes: 0 unmatched rows, and the differing views are exactly these 41 (listed in the report). Any
    other difference still aborts.
  * **Sensitivity:** every paired R3DEV statistic is also reported with the 41 views excluded. If a decision differs
    between the two, the stricter outcome counts.

## Addendum, 6 December 2026, 14:28 UTC: LB-calibrated deciding scenario S3 and arms E2 / E1S (no E2, E1S, U2 or S number exists)
*Owner decision 06-12: no slot today; build the deploy for tomorrow. E1/P3 were read under S1 (no slot). Their decision
stands and S3 is **not** applied to them.*
* **Why S1 goes.** S1 assumes that LB ≈ 97% class1. The E0 levels contradict it: R3DEV class1 E0 is 0.732, the LB is
  0.385. Panel lock rates (top-1 dmax ≥ 0.7, the driver's flag) are 57% in class1 views and 7–15% in class2/3. On the
  test, 389/400 molecules are locked.
* **Strata.** Each view gets one stratum, from its **E0** top-1 (observable at test time and identical for every arm):
  * `lock_c1`: locked, class1 view (truth in the library);
  * `lock_c23`: locked, class2/3 view (a strong analog, truth absent);
  * `unlocked`.
* **Calibration (E0 only, all cohorts pooled).** E0 MRR@25 is lock_c1 0.968 (513 views), lock_c23 0.292 (352),
  unlocked 0.510 (3,572). Solve LB 0.385 = 0.97·[p·0.968 + (1−p)·0.292] + 0.03·0.510, which gives p = 0.132.
* **S3 weights: lock_c1 0.128, lock_c23 0.842, unlocked 0.030.** One parameter fitted to one LB number, which is a limit.
* **Decision rule for every arm read from now on:**
  1. **R3DEV:** Δ S3 ≥ +0.004 with lo90 > 0 (identity bootstrap 2,000, seed 20261206).
  2. **Class-1 non-inferiority on R3DEV, unchanged:** Δ class1 ≥ −0.002, and at most 1% of correct class1 top-1s change
     (the V39w protection).
  3. **FRESHDEV:** S3 over its strata (lock_c23 and unlocked, renormalised to 0.966 / 0.034) with lo90 > 0, and no class
     below −0.005.
  4. A measured Kaggle runtime, then the normal chain (claim, 10 min, independent review, guard).
* **Gate θ** for every new arm is chosen on R3TRAIN OOF as the largest S3 gain under class-1 non-inferiority. It is never
  chosen on R3DEV, FRESHDEV or the LB.
* **New arms** (same features, folds, LightGBM parameters and rounds rule as E1; each read once on R3DEV and FRESHDEV):
  * **E2** = E5 features + the U2 block (v2 fine-tuned UltraMS U-head, `ums_r3_scores.py` with the v2 head). U2 replaces
    U: one UltraMS family.
  * **E1S** = E1 + the S block (Search kNN, previous addendum). It is a separate arm, and Search may be in at most 1 of
    the 2 final selections.
  * **E2-gate, E1S-gate** = the P3 gate design on the respective arm, θ chosen under S3 as above.
  * **E1-gate under S3** is *not* an arm. E1/P3 are already read, so they are reported under S3 only as context, labelled
    post hoc.

## Addendum, 6 December 2026, 15:29 UTC (date -u; first written as 15:50 by mistake): deploy of E1S-gate as V39aa (written before any Kaggle output of V39aa exists)
*Owner: "Build it for tomorrow"; label after V39z is V39aa (owner). E1S-gate passed S3 legs 1–3 (AUDIT a8cca4f); leg 4 open.*
* **Decision object, unchanged from the read.** Model `model_E1S.txt` 17708097, gate `gate_E1S.txt` cf3a2cd2, θ = 0.013337
  (R3TRAIN OOF). E0 = `_e5` + M1-only BIO5 (the harness `add_m1`). If p ≥ θ, the **E0 top-1** is pinned. Ranks 2–25 (or
  all ranks when p < θ) follow the arm, then the driver's output rule applies (official-key dedup, 25).
* **Base: V39s, not V39z.** U is inside the arm, so V39z's UltraMS RRF step is not stacked on top (no double count). The
  driver gains only `--e5-dump`. Without the flag it is byte-for-byte the V39s behaviour (patch_driver.py; patched sha
  11ba424e).
* **Known deviation, accepted before the run:**
  * the pinned top-1 is the E0 top-1 (M1-only), as evaluated, not the V39s production top-1 (M1+M2+M3);
  * the count of views where the two differ is reported;
  * stop condition: if they differ in more than 10% of test views.
* **Channels on the test.**
  * U: own U-head v1 (68971f65), the V39z code, run on every dumped candidate.
  * S: UltraMS-Search, K 256, T 0.02, Morgan r2 2048. Library = train.parquet under the s_knn.py rule with no exclusions
    (test identities are unknown; this is the class1 rule). 1,016,866 rows, dataset develuse/casmi26-search-library-20261206.
* **Replication evidence, before the Kaggle run:**
  1. arm_step.py = e_arms.py on the FRESHDEV frames: arm scores identical, 6/6 arm-order views, class deltas equal.
  2. s_test.py vs s_knn.py on FRESHDEV (class1 rule, node2 CPU): correlation 0.99999996, max |Δ| 8e-4, top-1 289/294.
  3. Library selection re-derived exactly. Vector re-embedding of 1,024 rows: median cosine 0.99999994, min 0.999998
     (gate ≥ 0.999).
  4. End to end on FRESHDEV with live U (node2 CPU): U max |Δ| 3.6e-4 with the same null pattern; arm top-1 300/300 in
     both view sets; the same 6 arm-order views as e_arms.
* **Not proven: driver-panel = harness-panel features** (`production_panel_parity: False`). Weaker check on the Kaggle
  output, before any submission. Stop and investigate if any of these holds:
  * a. arm-order views (p < θ) exceed 10% of test views (dev: 1.3% R3DEV, 1.0% FRESHDEV);
  * b. `_e5` recomputed from the dumped `_z*` and `pop_e1` differs from the dumped `_e5` by more than 1e-6;
  * c. for any of the arm's 10 highest-gain features, the test median lies outside the [p1, p99] range of the dev frames;
  * d. U or S coverage is below 90% of candidates (dev: 97.6%);
  * e. E0 vs production top-1 differ in more than 10% of views (the deviation above).
  Reported regardless: n_cand quantiles, p quantiles, kept views, top-1 changed vs V39s.
* **Source policy.** Search, the Search library and the arm carry `owner_exception_unstated_training_set` (PR #100,
  implementer ≠ reviewer, labelled no-automerge). V39aa is a Search-bearing candidate, so at most one such pick can be
  among the 2 final selections.
* **Chain:**
  1. one Kaggle CPU commit run (runtime measurement; no GPU quota);
  2. checks a–e;
  3. PR #100 independent GO and merge;
  4. claim (bus 1854), 10 min, independent review of V39aa, guard dry run, then live.
  Earliest: tomorrow, 07-12.

## Addendum: arm E1SF (FraGNNet block, A1), 16:09 UTC 06-12 (date -u), before any FraGNNet candidate score exists

* **Why now.** The owner asked to redo deployability for a 9 h run. Both Kaggle limits are 9 h on 4 vCPUs. FraGNNet's
  cost is CPU DAG preparation, not GPU.
* **Measured cost.** `experiments/fgn_deploy_20261206/bench_fgn_dag.py`: 600 FRESHDEV top-25 candidates on 4 vCPUs
  (2 cores + hyperthreads, node2 Xeon 8259CL). 0.788 molecules/s; mean 4.92 CPU-s, median 0.91, p99 69; 1.5% unscorable.
* **K fixed at 20 candidates per view, by E0 baseline rank**, identical on dev and test. The minimum useful K (10) was
  fixed before the benchmark. Arithmetic, with Kaggle 20% slower (0.63/s) and V39aa about 7,450 s:
  * 400 molecules: 12,700 s of DAGs, about 25,000 s in total;
  * 500 molecules: 15,900 s of DAGs, about 26,700 s in total.
  K 25 would leave under 2,000 s at 500 molecules, so it is not used.
* **Channel f.** FraGNNet as trained by fgn_train (selection on val_cos_sim_0.01, as the training config).
  * f = the mean over the molecule's query spectra of FraGNNet cos_sim_0.01 between the predicted spectrum (candidate,
    the spectrum's adduct and collision energy) and the query spectrum.
  * f is computed only for top-20 candidates. Beyond K, or where FraGNNet cannot fragment the molecule, f is missing and
    `f_avail = 0` (add_block convention).
  * Fold safety, checked: no R3TRAIN, R3DEV or FRESHDEV truth is a FraGNNet training molecule (0 of 1,110 / 279 / 274).
* **Arm E1SF** = e_arms.py with blocks [u, s, f], the same rounds rule, R3TRAIN training and gate construction as E1S
  (gate channel u, θ from R3TRAIN OOF under the class-1 non-inferiority scan).
* **Pass rule.** All S3 legs as for E1S (1–3 on dev, 4 runtime + chain). In addition, the channel must add over E1S:
  R3DEV ΔS3 (E1SF − E1S) ≥ +0.004 with lo90 > 0. FRESHDEV ΔS3 (E1SF − E1S) must not be negative at its lo90 by more
  than 0.005.
* **Deploy conditions.**
  * A Kaggle CPU kernel installs and imports the shipped FraGNNet environment offline, and reproduces node2 DAGs on
    50 SMILES.
  * The test notebook builds DAGs for test top-20 under a hard deadline of 25,000 s from notebook start. Candidates
    not reached by then get f missing; the count is reported.
  * K is not changed after the dev read.
* **Prior.** Modest. FIORA A4 (forward simulation) added about nothing over ICE/GL (real vs B1: d +0.004, lo90 −0.018).

## Addendum: arm E1U (Search-free counterpart), 16:16 UTC 06-12 (date -u), before any E1U number

* **Why.** Search carries the owner exception (unstated training set) and may be in at most 1 of the 2 final selections.
  The second selection needs a Search-free arm read under the same rule. E1 (P3, 12:39 UTC) was read under S1 only and
  with p3_gate.py, not under S3.
* **Arm E1U** = e_arms.py with blocks [u] (U-head v1 68971f65, the same scores_long_u files as E1S). Same rounds rule,
  R3TRAIN training, gate construction (gate channel u, θ from the R3TRAIN OOF class-1 non-inferiority scan) and S3
  legs 1–3 as E1S; leg 4 is runtime + chain.
* **Relation to E2.** E2 (U2 replaces U) is also Search-free. Which UltraMS family is used follows the v2 pool test
  (v2 replaces v1 only if LR_AU is higher on ≥ 2 of 3 sets and lower by > 0.005 on none). Only one Search-free arm goes
  to the LB: E2 if v2 wins the pool test and E2 passes S3, otherwise E1U if it passes S3.
* **Code change.** e_arms.py gets one SPEC entry ('E1U': gate channel u, BLK('u')). E1S and E2 code paths are unchanged.

## Addendum: channel D (DreaMS kNN) and arm E1UD, 16:36 UTC 06-12 (date -u), before any D, E1U, E2 or E1UD number has been read

* **Why.** DreaMS is explicitly permitted by the host (#745604, #748882; MIT). A kNN channel from it needs no owner
  exception, unlike UltraMS-Search (training set unstated).
* **Channel D.**
  * The s_knn.py computation, unchanged except for the embeddings: same library rule and exclusions per view_lib, K 256,
    TEMP 0.02, Morgan r2 2048 nochiral, row weights log1p(n_peaks capped at 150).
  * Embeddings: DreaMS (HF roman-bushuiev/DreaMS rev c81a6276, TorchScript sha df698669, 1024-d unit vectors) from
    `experiments/dreams_20261206/dreams_embed.py`, with the project adapter's preprocessing.
  * Domain [M+H]+ with precursor ≤ 1000. Queries or library rows outside it are missing (`d_avail = 0`).
* **Arm E1UD** = e_arms.py with blocks [u, d]. Same rounds, R3TRAIN training, gate construction (gate channel u) and S3
  legs 1–4 as E1S.
* **One Search-free LB candidate, replacing the E1U addendum's E2-else-E1U rule.**
  * Among E1U, E2 (only if v2 wins the pool test) and E1UD, the candidates are the arms that pass S3 legs 1–3.
  * Of those, the one with the highest R3DEV ΔS3 vs E0 goes to the LB.
  * If none passes, no Search-free arm goes to the LB.

## Addendum: UltraMS stays; H2O XGBoost ensemble; owner 06-12, 16:47 UTC (date -u), before any E1SD or *.ens number

The owner: "Wanneer DreaMS volledig werkt en goede score toevoeging laat zien willen we alsnog UltraMS gebruiken … We
willen ook naast de lightgbm de H2O xgboost hebben in ensemble." (When DreaMS fully works and shows a good score gain,
we still want to use UltraMS … Alongside LightGBM, we also want H2O XGBoost in an ensemble.)

* **UltraMS stays.** D (DreaMS) is only added, never a replacement for U or S. The Search-bearing pick is E1S (V39aa)
  unless arm **E1SD** (blocks [u, s, d]) passes S3 legs 1–3 and adds over E1S: R3DEV ΔS3 (E1SD − E1S) ≥ +0.004 with
  lo90 > 0, and FRESHDEV ΔS3 (E1SD − E1S) lo90 ≥ −0.005. This is the same add-over rule as E1SF.
* **Ensemble arms X.ens**, for X in {E1S, E1U, E1UD, E1SD, E2}:
  * s = the within-view mean of the percentile ranks of (a) the LightGBM lambdarank score (unchanged) and (b) an H2O
    XGBoost binomial probability of label > 0.
  * Both are trained on R3TRAIN with the same features.
  * H2O: h2o 3.46.0.7. Parameters: max_depth 6, learn_rate 0.05, sample_rate 0.8, col_sample_rate_per_tree 0.8,
    seed 7, nthreads 24.
  * ntrees: early stopping on 5 key-grouped folds (logloss, stopping_rounds 20, at most 2,000 trees), mean best
    iteration, the same way as the LightGBM rounds rule.
  * H2O has no learning-to-rank objective for XGBoost, so (b) is pointwise by construction.
  * The R3TRAIN OOF for the gate uses the same 5 folds as the arm. The gate is rebuilt with the same construction.
* **Decision.** X.ens replaces X when two conditions hold:
  * X.ens passes S3 legs 1–3;
  * its R3DEV and FRESHDEV ΔS3 vs E0 point estimates are each ≥ those of X − 0.002.
  The owner prefers ensembles; this only stops a clearly worse one.
* **Deploy.** H2O needs a JVM. A Kaggle CPU kill-switch (offline H2O + JVM, MOJO or in-process) must pass before a .ens
  arm can be submitted.

## Addendum: A4 FIORA channel A and arm E1SA, 18:59 UTC 06-12 (date -u), before any FIORA score on the r3 or FRESHDEV panels exists

* **Why.** The A4 OFAT screen (FRESHDEV top-60, ``fiora_a4_report.json``) meets the five-atlases promotion gate at the
  pre-registered w = 0.50: non-MSG d_wcomp +0.020, lo90 +0.001 vs B0, and +0.0039 vs B1 (ICE+GL). At w = 0.25 it is
  inconclusive (lo90 −0.002), and in the non-MSnLib stratum lo90 is −0.002 (w25) / −0.002 (w50). So promotion is
  marginal and partly MSnLib-overlap driven. The joint-matrix read below decides.
* **Channel A.** FIORA OS v1.0.0 (pinned e19ef82, model sha 27380712), the screen's prediction and cosine code, unchanged.
  * Candidates: the same top-20 by E0 per view as channel F (``fgn_deploy_20261206/dev_k20/cands_top20.parquet``).
  * a = mean over the view's query spectra of the FIORA predicted-vs-observed cosine. Candidates outside the top-20,
    or with an invalid FIORA SMILES, are missing (``a_avail = 0``).
* **Arm E1SA** = e_arms.py with blocks [u, s, a], same rounds rule, R3TRAIN training, gate construction and S3 legs.
  * Add-over rule, as E1SF: replaces E1S only if R3DEV ΔS3 (E1SA − E1S) ≥ +0.004 with lo90 > 0 and FRESHDEV ΔS3
    (E1SA − E1S) lo90 ≥ −0.005, and legs 1–3 pass.
  * Deploy: a Kaggle FIORA runtime kill-switch (offline env, 400 molecules × top-20 within the 9 h budget) must pass first.
* Read once. No other weight, K or block combination is tried on these panels.

## Addendum: owner decision on discussion-scan sources; channels M (MIST) and J (JESTR), arms E1SM / E1SJ; 20:03 UTC 06-12 (date -u), before any MIST or JESTR score on the r3 or FRESHDEV panels exists

* **Owner decision**, 06-12 at about 20:00 UTC: "Ja riskeer het", in answer to the three questions in
  ``docs/DISCUSSION_SCAN_2026-12-06.md``.
  1. GNPS-NIST14-MATCHES is allowed in our own policy (host: #745832, #763616).
     * The runtime filter and ``source_policy`` change goes in a separate PR with Codex review. The owner syncs it.
     * It does not touch V39aa.
     * The "UltraMS-Search in at most 1 of 2 finals" rule lapses with it; it is reconfirmed at final selection.
  2. MIST and JESTR are built as channels.
  3. ChEBI/LMSD pool coverage is measured.
  * Not included: the sanpier scorer stack and the 21-11 zero-trust rule were not asked about and stay as they are.
* **Earlier MIST evidence.** 18-11 frozen confirmation as a stand-alone ranker: holdout MRR@25 0.335 on 128 molecules,
  delta −0.343 (CI95 −0.413 to −0.272) against the baseline of that day (VERSIONS.csv). It was never measured as an
  added channel; this addendum measures that.
* **Channel M.**
  * Model: MIST MassSpecGym checkpoint, Zenodo record 23303289 (MIT), file sha256 pinned in the job report. Training
    code: github.com/samgoldman97/mist. Host: #751373 "yes allowed", #742991.
  * Score: m = mean over the view's query spectra of the cosine between MIST's predicted fingerprint probabilities and
    the candidate's fingerprint, of the type MIST was trained on.
  * Candidates: the same top-20 by E0 per view as channels F and A (``fgn_deploy_20261206/dev_k20/cands_top20.parquet``),
    on all r3 splits and FRESHDEV.
  * Missing: m_avail = 0 when the candidate is outside the top-20, its SMILES is invalid, or the spectrum's adduct is
    unsupported.
* **Channel J.**
  * Model: JESTR (github.com/HassounLab/JESTR, MIT) with its released MassSpecGym-trained weights, sha256 pinned. Host:
    #750330 (public checkpoint, training code and data).
  * Score: j = mean over the view's query spectra of the cosine between the spectrum and molecule embeddings.
  * Same candidates as M. The public code supports [M+H]+ only; other adducts give j_avail = 0.
* **Arms.** E1SM = e_arms.py blocks [u, s, m]; E1SJ = [u, s, j]. Same rounds rule, R3TRAIN training, gate construction and
  S3 legs as E1SA.
* **Leakage stratum.** Both models were trained on MassSpecGym.
  * The deciding read uses the non-MSG stratum: views whose answer IK14 is not in MassSpecGym (HF
    roman-bushuiev/MassSpecGym, IK14 of every record, set sha256 in the report). The overlap count per panel is reported.
  * Add-over rule vs E1S, on the non-MSG stratum: R3DEV ΔS3 ≥ +0.004 with lo90 > 0, FRESHDEV ΔS3 lo90 ≥ −0.005, and legs
    1–3 pass.
  * The all-views numbers are reported, not decided on.
* **Deploy.** A Kaggle runtime kill-switch (offline env, 400 molecules × top-20 within the 9 h budget) must pass first.
* **Deadlines.**
  * Channel scores not complete by 09-12 12:00 UTC: the arm closes as "not measured in time".
  * No arm after 10-12 12:00 UTC.
* **ChEBI/LMSD coverage.**
  * Measure: the share of R3DEV + FRESHDEV views whose answer IK14 is absent from the current candidate pool but present
    in ChEBI ∪ LMSD with the same formula.
  * Below 1.0% of views: recorded as measured and not adopted.
  * At or above 1.0%: a pool extension needs its own addendum, because every channel would need re-scoring.
* Read once. No other weight, K or block combination is tried on these panels.

## Addendum, 6 December 2026, 22:17 UTC (date -u): G-test ("grotere test") and the backtest forecast for V39aa (written before any V39aa v2 output or LB score exists)
*Owner 06-12 ~22:05 UTC: "Werk een grotere test uit die betere indicaties kan geven".*
* **G1, LB backtest: done before this addendum.** `experiments/lb_backtest_20261206/backtest.py` reads the 50 most recent
  submissions; the result is in `backtest_report.json`.
  * Over 18 scored children of V33a/V39s, the window midpoint predicted +0.0081 on average; the realized mean was
    −0.0089.
  * 0/18 beat the parent and 15/18 were worse. The in-window rate was 0.61.
  * The slope of realized on predicted is −0.71 through the origin (CI90 −1.22 to −0.27); the OLS slope is 0.01
    (CI90 −1.01 to 1.36).
  * RMSE of the window midpoint is 0.0215. RMSE of a "no change" forecast is 0.0147.
  * **Consequence:** the dev → LB transfer of our forecasts is not "about 3× optimistic". It is indistinguishable from
    zero, with a negative bias. Dev deltas alone are no longer used as an LB forecast.
* **Forecast for V39aa v2 under the G1 model.** V39aa keeps the E0 top-1 in all 400 test views (v1 output:
  `top1_changed_vs_driver` 0, `arm_order_views` 0), so only ranks 2–25 can move. Forecast:
  * median 0.384;
  * 80% band [0.380, 0.388];
  * P(LB ≥ 0.389) ≈ 0.15.

  **Reading:**
  * ≥ 0.389 would be the first child in 19 to beat its parent. It falsifies the G1 zero-transfer model for top-1-preserving
    rank 2–25 changes, and the S3 route counts as transferring.
  * 0.381–0.388 is consistent with G1.
  * ≤ 0.380 means that rank 2–25 reordering by the arm hurts on the test.

  The pre-registered window [0.378, 0.405] and the go-live decision are unchanged (owner GO).
* **G2, label-free test-side checks** with the V39aa v1 test dump (`arm_deploy_20261206/v39aa_out/e5_dump.parquet`, 400
  views; labels are not used and cannot be):
  * a. On the dev frames: does the E0 top-1 `dmax` separate lock_c1 from lock_c23 (AUC, and the share with dmax ≥ 0.99 per
    stratum)? If AUC ≥ 0.8, the test's E0 top-1 dmax distribution gives an independent estimate p̂ of the class-1 share
    (mixture fit), compared with the one-parameter S3 p = 0.132.
  * b. A domain classifier, dev locked views vs test views, on view-level observables only: n_cand, E0 margin, dmax,
    dmargin, library, and U/S top-1 gaps. 5-fold AUC; importance weights clipped at 20; Kish ESS reported.
    Importance-weighted ΔS3 per arm (E1S, E1U, E2, E1S-gate) on pooled R3DEV + FRESHDEV.
  * Both are diagnostics. They change no pre-registered decision.
* **G3, variance reduction: post hoc magnitude only.**
  * Pooled 5-fold cross-fit by identity over R3TRAIN + R3DEV + FRESHDEV: 352 lock_c23 views instead of 54 + 82.
  * Same features and parameters as e_arms; θ nested per fold.
  * Labelled post hoc. Decisions under the 14:28 rule are unchanged.
  * Started only after V39aa is submitted (node2 load).
* **R3HOLD** (300 identities in the r3 panels; not in e5full; never opened) is **not** used for exploration. It is
  reserved for a single pre-registered read of the two final candidates, which is the owner's decision.
* **A fresh large panel** (2,000 new fold-safe identities, about 8 h of CPU) buys variance only, not bias reduction. It has
  the lowest priority and is not started without owner GO.

## Amendment, 6 December 2026, 22:34 UTC (date -u): the visible test.parquet is a train-copy placeholder; corrected V39aa forecast (written after submission ref 59461242 at 22:30 UTC, before its LB score exists)
* **Finding (label-free, node2, `g_test/dup_check.py`).**
  * All 1,213 spectra in the visible `test.parquet` (400 molecules) are byte-identical, in m/z, intensities and
    precursor, to train spectra.
  * Each molecule maps to exactly one train key.
  * The V39aa output scores pseudo-MRR@25 **0.964** (top-1 0.95) against those duplicated train labels, while the LB is
    0.385.
  * **The LB is computed on a different, hidden test.** The visible test is a placeholder.
* **Consequences (no decision is reopened; the submission stands):**
  1. Every "test" statistic taken from the visible test describes the placeholder, not the scored test. This includes:
     * "389/400 locked", the premise of S1, of S3's 0.97 locked share and of the V39w lesson;
     * V39aa checks c and e;
     * `kept_views 400` and `top1_changed_vs_driver 0`;
     * the whole G2 leg (domain AUC 0.998, dmax/emax, the isomer-trap bound): **withdrawn as test evidence**.
  2. The S3 weights have no valid anchor. The hidden test's lock rate and class mix are unknown, and the LB is the only
     signal about them.
  3. The 22:17 forecast's premise ("V39aa keeps the E0 top-1 in all 400 test views, only ranks 2–25 move") was wrong.
     On the hidden test the gate can route views to arm order.
* **Corrected forecast for V39aa (G1 empirical, 18 era children):**
  * median 0.380;
  * 80% band [0.354, 0.385];
  * P(LB ≥ 0.389) ≈ 0.05, from (0+1)/(18+2).

  The 22:17 forecast is kept above for the record.
* **G4 redefined.** A "test-twin" cannot target placeholder features. The LB backtest stays the only hidden-test signal;
  the G-test continues with dev panels plus the LB ladder (see docs/GTEST_2026-12-06.md).

## Addendum: E1SF checkpoint and GPU inference, 7 December 2026, 01:28 UTC (date -u), before any channel-f score from the trained FraGNNet exists

* **What went wrong with the registered selection.** The training config selects on `val_cos_sim_0.01_epoch/mean`.
  * The best value of the run, 0.7260994, came at the end of "epoch 4" (global step about 10,518). Two independent
    resumes from `time-epoch=004-step=0010504.ckpt` reproduced it to 7 digits, at 19:18 and 20:22 UTC.
  * After the stall restart of 22:01 UTC, the run resumed from a mid-epoch time checkpoint (step 13,029, still labelled
    epoch 4). It re-ran "epoch 4" and wrote the same file name, `model-epoch=004.ckpt`, with val 0.698. That file was then
    replaced by `model-epoch=005` (0.704) and `model-epoch=007` (0.711).
  * The 0.726 epoch-end checkpoint therefore no longer exists. Whether the post-resume values (0.698–0.711) reflect a
    resume artefact or ordinary training dynamics is not separable.
* **Rule, fixed now.**
  * Candidates: `time-epoch=004-step=0010504.ckpt` (14 optimizer steps before the 0.726 epoch end) and the training's own
    epoch-best checkpoint after the final epoch.
  * Both get one validation pass on the config's own val split, in one process (`experiments/fgn_deploy_20261206/fgn_val.py`).
  * Channel f uses the one with the higher `val_cos_sim_0.01`. That is the registered selection metric, measured on
    FraGNNet's internal val split, never on R3DEV or FRESHDEV.
  * One checkpoint, one read. No other checkpoint is scored on the dev panels.
  * Copies with sha: `/media/knight2/claude-data/knight1/fgn_ckpt_keep_20261207/`.
* **GPU inference.** The dev scores are computed on the A6000. Deploy scores would come from Kaggle CPU.
  * Parity gate before the full run: the same 30 FRESHDEV views on CPU and GPU with the selected checkpoint.
  * Pass requires identical availability and max |Δ score| ≤ 1e-3. On a fail, the run stops.
* **Unchanged.** K = 20, the f definition, arm E1SF = blocks [u, s, f], the S3 legs and the add-over rule (16:09 UTC
  addendum, `addover.py` with the registered S3 weights).
* **Reading.** Per G1 (docs/GTEST_2026-12-06.md), a pass is a dev result only, not LB evidence. The read is reported per
  stratum next to the registered S3.
* **Scripts.** `gpu_queue/jobs/fgn_infer.sh` (wait for the training → val pass → parity → FRESHDEV → r3) and
  `chain_e1sf.sh` (E1SF into `e_arms_v3`). The E1S gated frames are copied from `e_arms_v2` after a content check of
  `views_universe.parquet`.
* **Added 01:41 UTC (date -u), before any val pass ran: reproduction check.** The val pass on the final epoch-best
  checkpoint must reproduce the val the training logged for it (`current_score` in its ModelCheckpoint state; 0.7109192
  for `model-epoch=007`) to 1e-4. If it does not, no checkpoint is selected and the job stops.

## Addendum: V39ab decomposition probe, 7 December 2026, 01:45 UTC (date -u), before the probe kernel has run and before any V39aa score exists

* **Why.**
  * G1: dev → LB transfer is about zero.
  * About 30 scored variants since 28-11 lie between 0.377 and 0.385, whatever they changed: rerankers, new libraries,
    ICEBERG, UltraMS, atlas fusion.
  * The visible test is a placeholder, so only the LB can say where V39s's 0.385 comes from.
* **Probe** `V39ab-V39s-LockOnly-PROBE` (labelled probe, not a candidate): the V39s notebook with the V39aa patched driver
  (`--e5-dump`, output unchanged), then `experiments/arm_deploy_20261206/probe_step.py`.
  * Locked views keep the V39s submission row byte for byte. Locked = the E0 top-1 (baseline rank 1 after the e_arms
    dedup) has dmax ≥ 0.7.
  * Every other view gets the single SMILES `C` (methane, mass 16 Da; the test masses are 157–1,159 Da), so it scores 0.
  * Hence probe LB P = locked views' reciprocal-rank sum / 400. The rest of V39s's score, 0.385 − P, comes from the
    unlocked views.
* **Prior, not anchored.** With dev composition (19.5% locked views) and dev E0 MRRs, P would be about 0.135. The hidden
  class mix is unknown, so the 80% band is wide: [0.04, 0.33].
* **What each outcome decides** (for V39ac and later; the probe itself is never a final selection):
  * **P ≥ 0.30.** At least 78% of 0.385 comes from library-locked views; the unlocked machinery adds ≤ 0.085. Next work:
    library coverage and lock precision (spectral libraries, the GNPS-NIST14-MATCHES policy route). Unlocked rerankers
    stop.
  * **P ≤ 0.15.** Unlocked views carry ≥ 0.235. The plateau sits in unlocked ranking or recall. Next work: recall
    diagnostics (pool sources reachable for hidden molecules) and unlocked ranking.
  * **0.15 < P < 0.30.** Both matter. Split the work by the measured shares.
* **Rules.**
  * Live only with owner GO (it uses a slot); canonical guard; claim → 10 min → dry-run → live.
  * The guard's content checks (1–25 valid SMILES per molecule, detail and keys match, audit passed) are met by
    construction. Code path tested on node2 against the V39aa v2 placeholder output: 389 locked, 11 masked, audit passed.
