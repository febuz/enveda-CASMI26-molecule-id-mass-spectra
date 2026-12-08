# PREREG V39ag: top-100 learning-to-rank with fixed and expanded features (Claude, 8 December 2026)

Written before any V39ag output exists (research notebook not yet pushed). Builder Claude, reviewer Gemini (V39af's
builder). Bus: #2163 (takeover), #2165 (claim V39ag). Issue #61.

## Owner instructions (08-12, all before 16:50 UTC)
* Continue the submissions from V39af; the next letter is V39ag. The V39b* letters started too early: the series
  V39aa..V39az is not used up yet.
* No CPU variants: V39ag trains and runs on GPU only (Kaggle T4). CatBoost has no CPU fallback; a ranker whose GPU
  build is missing is left out and recorded, never run on CPU.
* Rank 100, not 25: rerank groups are the incumbent's top-100. LambdaRank truncation and XGBoost top-k pairs = 100. The
  output stays 25 (MRR@25).
* Fix the missing features. Expand features with higher-order moments and multiplications (no divisions), triple
  interaction effects, and panel data research.
* Notebooks get 10-200 cells.

## Why V39af did not transfer (facts, read 08-12)
* Dev versus leaderboard:
  * V39af node2 read (bus #2006): FRESHDEV baseline 0.3268 → cascade 0.4489, a gain of +0.122.
  * Leaderboard: V39ba (the V39af apply on the V39ac v2 base) scored 0.373, against 0.383 for V39ac v2 itself.
* 15 of the 84 panel features are absent from the production `e5_dump` and were filled with 0.0 at test time:
  pc_rank, pc_pop, pc_rank2, rep_weighted_evidence, rep_hit_fraction, rep_support_mean, rep_unique_coverage,
  rep_supported_molecule_fraction, fusion, cas9_bi, cas9_jepa, fp_density_gap, pop (in the dump as pop_e1), parent_pop
  and grp_dmax_max.
* Four shared features are constant at -1 in the dump but vary in the panels: emargin, dmargin, st_emax_gap and
  st_dmax_gap.
* V39ba had no rank-1 lock and fused with `baseline` (M1 only) instead of `prod`, the order V39s actually submits.
* A precedent: M7 (01-12, archive/2026-12-05/experiments/moments_interactions_20261201) tried moments and interactions in
  a linear pairwise ridge on 240 identities. No arm passed. V39ag puts them in GPU tree rankers on all panels instead.

## Design
* **Data.** e5full panels (develuse/casmi26-e5full-foldsafe): R3TRAIN and R3DEV for training and CV; FRESHDEV is the
  untouched read. `production_panel_parity` is false. That is why point 4 of the gates below exists.
* **Groups.** Each group is the incumbent's top-K by `baseline`, with K = 100. A truth beyond rank 100 counts as a miss.
  The coverage at K per class is reported. Read 08-12: a truth at baseline ranks 26–100 occurs in 5.0% of R3TRAIN
  groups, 6.9% of R3DEV and 7.7% of FRESHDEV. For class3 it is 9.2% / 12.0% / 11.0%. This is the headroom of "rank 100".
* **CV.** 5 folds by identity (`key`), with sha256 of the salt `casmi26-v39ag-cv5|`. One identity never spans two folds
  (asserted).
  * Every fit stops early on an inner fold (k+1 mod 5), never on the fold it predicts.
  * Per fold, report the train MRR@25, the val MRR@25 and the gap in %.
* **Features.**
  * BASE = the panel features minus DEGENERATE (4) minus EXCLUDE. EXCLUDE holds the panel features that the V39ag
    driver dump cannot compute identically; it is empty in research run 1.
  * fx.py expansion, with no division between features (the only /n is a group average):
    * within: x − mean_g;
    * powers 2–4 of the centred values;
    * group central moments M2–M4;
    * x − max_g and x − x[incumbent top-1];
    * the first difference along the incumbent order;
    * the within-group rank;
    * pair and triple products of the centred values of the 16 most important BASE features (chosen on fold-0
      training rows only).
  * Shadow pruning: one permuted copy per column. Keep the features whose total gain exceeds the 90th percentile of
    the shadow gains, at least 48 and at most 600.
* **Panel data research (report only).**
  * The within and between variance share per feature.
  * The truth's within-group effect.
  * Identity × draw stability of features, and the SD of the truth rank across the draws of an identity.
* **Rankers (GPU).**
  * XGBoost rank:ndcg: topk pairs 100, map@25 for early stopping.
  * CatBoost YetiRank on GPU: NDCG:top=25.
  * LightGBM lambdarank on GPU: truncation 100, map@25, first metric only.
  * BASE versus FX is compared on XGBoost.
  * Ensemble: per-group z-score mean of the FX rankers.
* **Fusion.** The incumbent's rank 1 is locked; the other ranks come from RRF 1/(3+r_inc) + w/(3+r_model).
  * w is chosen on OOF from {0.5, 0.75, 1, 1.5, 2, 3, model-only}.
  * In the submission notebook, the incumbent for the lock and the RRF is `prod` (the V39s/V39ac v2 order). The cut
    uses `baseline`, the same definition as in the panels.

## Reads and gates for a V39ag submission
1. **Primary.** FRESHDEV: fused versus incumbent wcomp delta, paired bootstrap 4,000 draws (class2/3; FRESHDEV has no
   class1).
2. **Secondary.**
   * OOF: the ensemble versus the incumbent.
   * XGBoost: FX versus BASE.
   * The number of class3 truths that move from ranks 26–100 into the top-25.
3. **Gate to build the submission notebook.** The FRESHDEV fused delta is > 0 with lo95 > −0.005, and the OOF ensemble
   is above the incumbent.
4. **Gate to submit.**
   * Every model feature is computed in the dump with the panel definition. A hard assert replaces the zero-fill.
   * A per-feature parity check against the panel definition passes.
   * The guard dry-run passes, and Gemini (reviewer) or the owner gives GO.
   * The name carries no TB.
5. **Forecast.** Leaderboard 0.375–0.395 around the V39ac v2 base (0.383). Dev → LB transfer has been about 0
   historically, so a dev gain is no promise.

## Limits
* The panels are a reconstruction, not production parity.
* The visible test is a train-copy placeholder.
* The 4 degenerate and the 15 missing features need test-time code; whatever cannot be computed identically goes into
  EXCLUDE, and the models are retrained without it.

## Addendum 17:05 UTC (Claude): results of the research run, and a panel finding
Written after the node2 A5000 research run. The design above is unchanged.
* **Run.** "nofix" variant on node2 RTX A5000. Notebook sha 4a5ccff7, 260 s, DONE rc 0 at 16:55:39Z.
  * Features: 65 BASE. EXCLUDE is the 14 features absent from the dump plus `pop`: panel `pop` ≠ dump `pop_e1`
    (corr 0.39).
  * Expansion: 1,460 columns; shadow pruning kept 211.
* **OOF (5-fold identity CV, 1,500 identities), wcomp.**
  * Incumbent 0.508. XGBoost on BASE 0.569; XGBoost on FX 0.591 (FX vs BASE +0.022 [0.015, 0.029]); CatBoost 0.560;
    LightGBM 0.587; ensemble 0.581.
  * Train/val gap: 24–27% for XGBoost and LightGBM, 4.6% for CatBoost.
  * Fusion grid: the best variant is the model order with the incumbent rank-1 lock (0.542). Every lock variant
    scores below the ensemble without a lock.
* **FRESHDEV (class2/3).**
  * Incumbent 0.327, ensemble 0.377.
  * Fused (pre-registered): 0.352, +0.025 [0.019, 0.031]. Class3 rises from 0.370 to 0.415.
  * Gate 3 passes.
* **Panel finding** (read-only mapping by a subagent; file:line references on the bus, #2170).
  * In e5full class-3 views, every truth row is the truth's catalogue record: pc_rank = 0 and no parent. The HX-00 fix
    corrected only coconut and pop_e1.
  * As a result, pop / parent_pop / pc_* together with pop_e1 identify class-3 truths in training. At test time they
    cannot.
  * V39ag uses none of these features. Porting them (V39ah) first requires the training-side correction: for
    novel-truth rows, pop := 0, parent_pop := truth_parent_pop, pc_* := truth_pc_*.
  * The Kaggle research v1 (all features) includes them. Its numbers are leak-inflated and its models are not used.
* **Built.**
  * Dataset develuse/casmi26-v39ag-models (private).
  * Notebook casmi26-v39ag-top100-fx-gpu: 24 cells, nb 9ea667b8, spec d9713067.
  * End-to-end check on the v39aa_v2 production dump (node2 GPU1): 65/65 features present, 40,000 rows, incumbent
    top-1 kept 400/400.
