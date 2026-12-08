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

## Addendum 17:01 UTC (Claude, commit b27825e; first labelled "17:05 UTC", an estimate): results of the research run, and a panel finding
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

## Addendum 17:23 UTC (Claude, commit 8ef9107; first labelled "17:35 UTC", an estimate): V39ag leak check, parity statement, and the V39ah design
Written before any V39ah output exists. The owner said "go" (before 17:06:13Z, date -u); I read that as: continue the V39ag path.
The live submission needs a GO that states the two points below.

### 1. Class-3 catalogue-record check for the 65 V39ag features
* Script: `class3_leak_check.py`; output on node2 at `v39ag_20261208/class3_leak_check.json`. No model was fit.
* Method: for each group, the truth's mid-rank percentile among the non-truth rows of the channel it would come
  through at test time.
  * Class 3: PubChem rows when truth_pc_rank > 0, otherwise expansion rows.
  * Classes 1 and 2: catalogue rows.
* Sample: all e5full panels, 3.50 M rows; 720 / 1,605 / 1,457 groups for classes 1 / 2 / 3.
* **Library membership is clean.**
  * For class-3 truths, `library`, `dmax`, `emax`, `n_hit05`, `n_hit07`, `n_ehit05`, `top1cnt`, `emargin` and
    `dmargin` are > 0 in 0% of groups. That is the test-time state of a novel compound. Class 2 gives the same 0%;
    class 1 gives 70–80%.
  * `coconut` is 0 for every class-3 truth, the same as for PubChem rows.
* **Descriptors separate class-3 truths somewhat more.** Truth percentile among PubChem rows versus among catalogue
  rows (class 3 / class 2):
  * logp 0.385 / 0.493; tpsa 0.640 / 0.567; hba 0.606 / 0.533; cut_log_hypotheses 0.410 / 0.484;
  * `cut_*` > 0 for 98.9% of class-3 truths against 90.1% of PubChem rows.
  * This reads as catalogue-like (natural-product) chemistry against PubChem chemistry. It is a prior about the test
    distribution, not a membership flag, but it is unmeasured on the hidden test.
* **The pop_e1 source test.** pop_e1 ∉ {pop, parent_pop − 1, pc_pop on PubChem rows} for 728 of 1,457 class-3 truths and
  for 0 of 3.50 M other rows. V39ag uses none of `pop`, `parent_pop` and `pc_*`, so the test cannot fire inside V39ag.

### 2. Parity statement (gate 4) for V39ag
* The visible test is a train copy that self-matches the library, so the end-to-end run is an execution check only.
* The panels used a library of at most 3 spectra per identity × polarity, minus the query's own spectra. V39s takes
  direct/entropy scores from all train rows, and analog neighbours from the cap-3 rows.
* For a candidate with train spectra (class-1-like), test-time `dmax`, `emax`, `n_hit*` and `top1cnt` are therefore ≥
  their panel values.
* The model relies on these features mostly through within-group ranks (`rank__top1cnt`, `rank__n_hit07` and
  `rank__n_ehit05` are in the shadow top-12). Ranks are unaffected as long as the order is preserved.
* No R3DEV replay through the driver has been run. This deviation stands as stated.

### 3. V39ah (owner: "Fix the missing features")
* **Features.** The 65 V39ag features, plus:
  * the 4 previously degenerate features (`emargin`, `dmargin`, `st_emax_gap`, `st_dmax_gap`). The driver computes
    them with the panel formula; the constant −1 is a visible-test artifact;
  * the ported features: `rep_*` (5), `pop`, `parent_pop`, `pc_pop`, `fp_density_gap` and `grp_dmax_max`.
  * Total 79. EXCLUDE: `pc_rank`, `pc_rank2`, `fusion`, `cas9_bi`, `cas9_jepa`.
* **Exclusion reasons.**
  * `pc_rank` and `pc_rank2`: FPNet v5 in the panels, v7 in the driver.
  * `fusion`: computed over a different pool.
  * `cas9_*`: missing for all FRESHDEV rows, and there is no driver path.
* **Training-side correction (class-3 truth rows only).** Measured 08-12:
  * Non-truth PubChem rows have pop = 0 (99.99%) and pop_e1 = pc_pop (100%).
  * Non-truth expansion rows have pop = 0 (99.99%) and pc_pop = 0 (100%).
  * Class-3 truths have pop > 0 (97.9%) and pc_pop = parent_pop = 0. Their pop_e1 equals truth_pc_pop (73.4%) or
    truth_parent_pop − 1 (26.6%), together 100%.
  * Rule: set pop to 0. If pop_e1 = truth_parent_pop − 1, set parent_pop to truth_parent_pop and pc_pop to 0.
    Otherwise set pc_pop to truth_pc_pop and parent_pop to 0.
  * Assert afterwards: the pop_e1 source test flags 0 rows.
* **Test side.** No driver patch; everything is computed in the V39ag cells from the dump.
  * Source rows: expansion = the dump's `expansion` flag; PubChem = non-expansion and |pop_e1 − POP(cand_key)| > 1e-6,
    with POP from the same own_pool_popularity.csv as the driver.
  * pop = POP(cand_key); parent_pop = pop_e1 + 1 on expansion rows, else 0; pc_pop = pop_e1 on PubChem rows, else 0.
  * `fp_density_gap` and `grp_dmax_max`: over all of a molecule's dump rows, before the top-100 cut.
  * `rep_*`: fragment_contract_v3 (byte-identical, sha 09a9b105) on the top-100 `cand_smiles`, against the
    molecule's spectra from prepare_queries.
  * Check: the medians of the recovered per-molecule PubChem and expansion counts equal the driver log (289.5 and 245 on
    the visible test). Otherwise stop.
* **Reads and gates.** The same as V39ag. Additionally, V39ah must beat V39ag on OOF (paired bootstrap) to replace it
  as the candidate. If it doesn't, V39ag stays the line and V39ah is recorded as a null.
* **GPU.** node2 GPU1 after the current lane job (one job per GPU), or a free Kaggle T4 slot.

### Correction (Claude, after commit 8ef9107)
* V39ba, like V39ag, used V39ac v2 cells 0–5 (the V39s driver and dump), without cell 6 (UMS/Atlas).
* The comparison "V39ba 0.373 against V39ac v2 0.383" in the facts section above should therefore read "against V39s
  0.385", i.e. −0.012.
* The forecast in gate 5 is centred on that same base, 0.385.

## Addendum 18:10 UTC (Claude): V39ah test-side ports built and checked; `fp_density_gap` dropped (before any V39ah training or result)
### 1. Panel definitions, checked on e5full r3_p00 (407,879 rows)
* `pop` = POP(cand_key) on 100% of the rows of every type (expansion, PubChem, catalogue).
* Expansion rows: `parent_pop` = pop_e1 + 1 (100%), `pc_pop` = 0. PubChem rows: `pc_pop` = pop_e1. Catalogue rows:
  `parent_pop` = 0.
* `grp_dmax_max` = the group maximum of `dmax`: 100%.
* `fp_density_gap` = fp_density − group maximum: only 87.1% of rows.
  * 71 of 479 groups differ, always more negative in the panel.
  * Cause: `prepare_e5_full.py` computes the panel features (`prep_panel`) before it drops T2 rows whose parent is
    present. In those 71 groups the reference maximum is one of the dropped rows, so the dump cannot reproduce it.
  * **`fp_density_gap` is therefore excluded from V39ah (78 features, not 79).** The port code has no formula for it:
    a spec that asks for it stops at the presence assert.

### 2. `rep_*`
* The panels' harness (`runs/r3/src/harness_t9.py`) calls `fragment_chunk_v3` from the same file (sha 09a9b105) on
  `[r['smiles'] for r in records]`, in chunks of 128, with the view's spectra (PURIFY None).
* The driver makes the same call with the `prepare_queries` spectra, and dumps `r['smiles']` as `cand_smiles`.
* The submission cells run that call in the driver's isolated runtime (python -S, allowlisted packages, no pandas, the
  pinned RDKit), as a worker in its own directory. The driver's `allowed_packages` and runtime manifest stay untouched.

### 3. Smoke test on the real production dump
Setup: v39aa_v2_out, 400 molecules; the port cells of the built notebook; node2 CPU; feature code only.
* The POP table has 724,680 keys, as in the driver.
* Per-molecule medians: 289.5 PubChem rows and 245 expansion rows, both equal to the driver's report.
* After the cut all 78 features are present. `rep_*` took 47 s for 40,000 rows.
* In the cut: 33,742 PubChem rows and 913 expansion rows out of 40,000.
* `rep_*` medians in the dump's top 100 are higher than in the panels' top 100 (`rep_support_mean` 0.106 against
  0.0135). This is a population difference, not a code difference: the visible test is train copies, and 84% of the cut
  is PubChem rows. Recorded, not acted on.

### 4. Research data preparation on the real panels
The cells up to the folds, on CPU, without training:
* BASE = 78 features, identical to the expected list.
* Class-3 correction: every class-3 truth row is explained through expansion or PubChem; `unexplained_after` = 0 in
  every shard.
* Folds as in V39ag: 1,500 identities, overlap 0.

### 5. Builds and gate
* Research notebook: develuse/v39ah-fx-research, nb b31637f6, 29 cells. EXCLUDE: pc_rank, pc_rank2, fusion, cas9_bi,
  cas9_jepa, fp_density_gap.
* The submission notebook is built with build_v39ag.py from the trained V39ah models. Ported mode switches on from the
  spec by itself. The V39ag notebook stays byte-identical (9ea667b8).
* The gate is unchanged: V39ah replaces V39ag only if it beats V39ag on OOF (paired bootstrap).

## Addendum 18:15 UTC (Claude): correction to §3 of the previous addendum, and a test-side shift criterion for V39ah (before any V39ah training or result)
### Correction
The claim that the `rep_*` gap is "a population difference, not a code difference" does not hold within row type.
Panel = non-truth rows in the top 100 of r3_p00; dump = the production dump's top 100:

| Row type | Rows (panel / dump) | `rep_support_mean` median | Share > 0 | `rep_hit_fraction`: share > 0 |
|---|---|---|---|---|
| PubChem | 21,636 / 33,742 | 0.0226 / 0.1131 | 0.631 / 0.883 | 0.135 / 0.057 |
| Expansion | 10,961 / 913 | 0.0293 / 0.0267 | 0.697 / 0.665 | 0.237 / 0.122 |
| Catalogue | 14,209 / 5,345 | 0.0018 / 0.0712 | 0.519 / 0.783 | 0.212 / 0.067 |

Two causes were tested and ruled out:
* **SMILES form.** `rep_*` recomputed on `output_smiles` instead of `cand_smiles` gives the same numbers, although
  the strings differ on 99.8% of PubChem rows.
* **Number of spectra.** The visible test has median 3 spectra per molecule (mean 3.03), the panel views median 2
  (mean 2.35). That is too small a difference for a 5–40× shift in the median.

The cause is not identified.

### Shift criterion (added to the V39ah gates; applied before training)
* **Scope.** Each of the 13 features V39ah adds: `rep_*` (5), `pop`, `parent_pop`, `pc_pop`, `grp_dmax_max` and
  the 4 margins.
* **Comparison.** Within row type (PubChem, expansion, catalogue; the validated markers), between the panels' top 100
  (non-truth rows, all r3 shards) and the production dump's top 100.
* **Pass.** In every row type with at least 1,000 rows on both sides:
  * the share of rows with a non-zero value differs by at most 0.10 (absolute); and
  * the medians differ by at most a factor of 2, or both are below 0.01.
* **Outcome.** A feature that does not pass is excluded before training. The exception is a cause registered before
  training as a visible-test artifact. The 4 margins have one (addendum 17:23 UTC); `rep_*` does not.
* **On the numbers above,** all five `rep_*` features fail. V39ah therefore trains without them: 73 features, unless
  the cause is found and repaired first.
* **The other 4 ported features** are tested in the same way before training, and the table goes into the AUDIT.
* **Why.** The OOF gate lives entirely inside the panels and cannot see a train/test feature shift. That is how the
  V39af dev gain (+0.122) turned into −0.012 on the LB.
