# PREREG CAT27 v2.1: category ranker with structure within the category (Claude, 10-12-2026, before any score)

**Owner requests**
- 10-12: "Bouw door zodat de drempel wel gehaald wordt; er zijn nog vele verbeteringen uit de map." The map is
  `case500_plan_20261210/out455/PLAN.md`.
- 10-12: "Ga met onze winst op unieke datasets en unieke categorie modellen door naar de volgende categorie 0,40+."

**Relation to v2 (PREREG_CAT27_V2.md, commit 8bd1d2a7).**
- The v2 gate measured the oracle of category-only reranking: +0.0209 [0.0150, 0.0273] on R3DEV class 2/3, rank-1 locked.
  It stays recorded as a FAIL.
- A category signal alone can never beat that oracle. The arithmetic: 78% of the competitors above a truth at rank 2–25 share
  its category.
- v2.1 therefore measures a realised ranker that also discriminates within the category. This is a new pre-registered study.
  It does not redefine the v2 gate.

## Data
- **Evaluation.** R3DEV frame (`finalist_replay_20261209/inputs`): views with fold 0–4.
  - Primary: truth in pool, class 2/3.
  - Also reported: class 1/2/3 separately, and all views.
- **Leak screen and secondary training data.** R3TRAIN frame (`five_mart_20261210/frame_r3train`). Its `_e5` may be in-sample,
  so R3TRAIN is never used for tuning and only enters a declared secondary arm.
- **Window.** Rows with rank_e5 ≤ 100. Truths outside the window keep their rank. Base order = rank_e5.
- No R3 identity from a hash-holdout cohort is read. That cohort is filtered on the key column.

## Leak hygiene (#2170)
- **Dropped by name.** Every column or feature whose name matches
  `expansion|coconut|(^|_)nat($|_)|pop|(^|_)pc_|(^|_)rep_`.
- **Data-driven screen, computed on R3TRAIN only.** A feature is also dropped when the mean within-view percentile of the truth
  in class 3 is > 0.85, and exceeds the class-2 value by more than 0.15. Both directions are checked. The list is written out.

## Feature blocks
| Block | Content | PLAN.md levers |
|---|---|---|
| B0 | e5_dump numeric columns after the leak drop | – |
| B1 | the 500 features of `feature_factory_500.build`, after the leak drop | K1, D-family, N5-scaffold, K5, K6 |
| B2 | **Category.** G27 one-hot (27); cat27zacht weight and score.<br>**Pool posterior.** P_pool(cat) from the softmax of z(_e5) over the window; log P_pool; rank of the category by mass; n and share of the category in the window.<br>**Within the category.** Rank of the candidate within its category, gap and z to the category leader.<br>**27cat hierarchy.** The same pool-mass, rank and gap features at L2 and L3, plus cos_to_leaf.<br>**Structural consensus.** Morgan-r2 and atom-pair Tanimoto to the top-10 (softmax-weighted, self excluded) and the max to the top-3. | S2, K2 (soft), N5 (atom-pair), K1 |
| D1 | **Hard negatives in training.** Per training view, extra groups: truth + same-formula candidates, and truth + same-G27 candidates, group weight 0.5 | D1 |

## Model (fixed, no tuning)
- XGBoost `rank:ndcg` on GPU. Parameters:
  - eta 0.05, max_depth 6, min_child_weight 10, subsample 0.8, colsample_bytree 0.5, lambda 5, 500 rounds;
  - lambdarank_pair_method topk, lambdarank_num_pair_per_sample 25, ndcg_exp_gain false.
- 3 seeds (20261210–12), with the scores averaged.
- Training only on views that have a truth in the window.
- **Cross-fit.** For each R3DEV fold k: train on the other R3DEV folds, test on fold k.

## Arms
| Arm | Definition |
|---|---|
| A0 | E5 order |
| A0f | E5 order + mixture filter (provable; V39cf/cg) |
| A1 | B0 (retrain control) |
| A2 | B0 + B1 |
| A3 | B0 + B1 + B2 |
| A4 | A3 + D1 |
| **A5 (primary)** | A4 + mixture filter |
| A5t (secondary) | A5 with R3TRAIN added to every training fold |

**Rank-1 lock** (as in the notebook): rank 1 = E5 rank 1, except when it is a mixture (A0f/A5). Ranks 2+ follow the arm's
scores within the window; rows outside the window follow in E5 order.

## Decision rule (primary contrast A5 − A0, R3DEV class 2/3, locked)
- **Threshold reached** when Δ MRR@25 ≥ +0.030, the lower bound of the 95% interval is > 0, and no class (1/2/3) loses more than
  0.005.
- Bootstrap over identity key, 2000 draws, seed 20261210.
- **Attribution, always reported:**
  - A1−A0: retrain;
  - A2−A1: 500 features;
  - A3−A2: category block;
  - A4−A3: D1;
  - A5−A4: mixture filter.
- Also always reported: the train/val gap per arm (in-fold MRR against out-of-fold).
- **Caveats, stated now:**
  - R3 has no timsTOF and a different category mix than the test-like np-examples.
  - DEV→LB transfer has historically been about 0.
  - V39ag (already shipped) captures part of the retrain effect. A notebook integration therefore needs a comparison against the
    V39ag tail when its OOF scores can be found, and the owner's GO.
