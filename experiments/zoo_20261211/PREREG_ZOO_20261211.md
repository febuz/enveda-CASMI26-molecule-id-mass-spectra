# PREREG_ZOO_20261211: reranker over all candidates (Track A), XGBoost first

Claude (session 0440f7), written 2026-12-11T13:46:32Z (node2 clock), before any run of zoo_ranker.py exists. Owner plan of 11-12-2026
(modelzoo NN/LightGBM/XGBoost/H2O; MLflow; owner decisions: reranker may enter the Track A final; rank ALL candidates; GPU inference).

## Code and data
* `zoo_ranker.py` = `cat27_ranker_v21.py` (PREREG_CAT27_V2_1.md, commit 2b7ccb9d) with only these changes: `--window`
  (100 = v21, 0 = all candidates of a view), `--train-window` (R3TRAIN window, only for the leak screen; 100), `--device`
  (cpu now: both GPUs carry an unclaimed DDP job, bus #2574), `--arms`, saved boosters (per fold and one final refit on all
  R3DEV per seed, XGBoost JSON) and MLflow logging (experiment casmi26/zoo-xgb). Features (b0 e5 columns, b1 the 500 runtime
  features, b2 category/pool/consensus), the name leak regex, the R3TRAIN leak screen, the R3DEV 5-fold cross-fit over
  views.fold, the rank-1 lock, MRR@25 and the identity bootstrap are v21 unchanged.
* Frames: finalist_replay_20261209/inputs (R3DEV, 679 views with a fold) and five_mart_20261210/frame_r3train (leak screen).

## Questions and gates (each read once)
* **Z1, pipeline check:** window 100, arms A1–A4 (+A5 = A4 with the mixture filter at evaluation) on CPU must reproduce
  v21: primary d_A5 = +0.0381 +- 0.005 (v21 run 10-12, ranker_v21_results.json). Outside that band: stop and diagnose.
* **Z2, all candidates (owner decision):** window 0, arms A2 (b0+b1) and A4/A5 (b0+b1+b2, aux groups). Primary: d_A5 vs A0
  (e5 order, rank-1 locked, same full pool) on primary_cls23_in_pool. PASS = d >= +0.030, CI95 lower > 0 and no class
  delta (cls1/2/3 in pool) below -0.005 (v21 rule). Secondary: d_A2 and d_A2f (A2 with the mixture filter; deployable
  with fewer features), all_views, train/validation gap per arm.
* Known limits, stated before the read: R3DEV has been read many times (v21, E6, ...), so it is no fresh holdout; dev->LB
  transfer was about 0 in the G1 backtest; the leaderboard probe is the clean reading (owner plan, Saturday). A PASS is a
  candidate for a probe, not a claim.

## Use
* PASS Z2: package the final-refit boosters of the passing arm (A2 preferred when within 0.005 of A5, for fewer runtime
  features) for the Track A notebook as a rerank stage over all candidates, GPU inference; parity test and guard as in the
  owner plan. NOPASS: no rerank stage; report.
* LightGBM (CPU), NN and H2O follow on the same frame and folds only after Z1 holds (separate addendum).
