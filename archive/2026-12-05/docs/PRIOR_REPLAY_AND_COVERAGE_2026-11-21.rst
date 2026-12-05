V5 prior replay and candidate coverage audit — 21 November 2026
==============================================================

Scope and provenance
--------------------
This is a formula replay on the saved natural-product (NP) development panels from Kaggle kernel ``develuse/casmi26-audit-v4-np-eval`` and the completed replay kernel ``develuse/casmi26-prior-np-replay``. It does not retrain the T4 model, read the competition test labels, or open the reserved NP holdout. The replay covers 300 development identities; class 1 is eligible for 150 of them. Clean and deterministic perturbed views are paired.

Kaggle reports the NP evaluation kernel as COMPLETE. Its harness requested and scored all 820 evaluation groups (300 NP DEV identities, 300 NP HOLDOUT identities, and 220 S1 draws); there were no missing scored groups. Total harness runtime was 11,033.5 seconds. Only NP DEV rows are used below for model comparisons.

Paired replay results
--------------------

* V5 minus V4: mean paired MRR@25 gain **0.0334 per identity** across the replay panel; per-identity bootstrap 95% interval **[0.0215, 0.0458]**. Of 300 identities, 115 improved, 158 tied, and 27 regressed.
* V5b minus V5: **0.0031**, bootstrap interval **[0.0011, 0.0058]**; 41 improved, 255 tied, 4 regressed. This small replay uplift does not distinguish the official submissions: both V5 and V5b have official public score 0.284.
* Fingerprint RMSE is **not measured by this ranking-only replay**. Do not count this as a joint MRR/RMSE gain. Top-1 and recall@25 are recorded in ``prior_audit.json``.

The official public score changed from V4 0.263 to V5 0.284 (+0.021, +7.98% relative). That is competition evidence, separate from the development replay. It does not establish a medal or final private score.

Candidate-generation bottleneck
--------------------------------
The saved V4 candidate panels show truth coverage on NP DEV as follows (same candidate pool for clean and perturbed views):

* class 1: 128/150 identities, **85.33%** (class 1 is simulated only when a separate public-library spectrum exists).
* class 2: 277/300 identities, **92.33%**.
* class 3: 277/300 identities, **92.33%**.

Thus at least 23 of the 300 NP DEV target identities do not occur anywhere in the current catalogue candidates for class 2/3. No reranker can recover these missing structures. For truths already in the candidate pool, V5 can improve order; for absent truths, the next experiment needs to test legally sourced candidate-pool expansion. The identical class-2/3 coverage is expected because the class masks alter the reference spectra, not the candidate structure catalogue.

Decision for the next experiment
--------------------------------
Do not repeat a naive full-catalogue union: the existing 332-identity external diagnostic raised top-25 recall from 40.66% to 44.28% but cut MRR from 0.2834 to 0.2111 (paired 95% interval for the MRR change [-0.1087, -0.0346]). Instead run one CPU-only, development-only selective recovery test on the 23 known DEV misses using permitted public natural-product catalogues and the production neutral-mass window. Use truth labels only to select the 23 DEV evaluation cases and score after candidate generation; the retrieval code must see only query spectra, precursor and permitted public catalogs. Freeze candidate-generation rules before scoring. Report: number of the 23 missing DEV targets recovered, added candidates per query, full-pool recall, MRR/top-1 change after the frozen V5 ranker, and runtime/RAM. Exclude any structure-source label that depends on the held-out target identity. If selective recovery fails to recover targets or causes material ranking harm, return to precursor/fragment curation ablations. Do not spend Kaggle GPU quota on this test; no T4 retraining was launched.

Limitations
-----------
This is development evidence, not independent confirmation: the harness pool and formula replay have known historical-library exposure risks. The per-identity bootstrap quantifies variation within these 300 selected NP identities; it does not remove source-selection bias. The 23/300 gap identifies candidate-recall opportunity in this benchmark only, not expected coverage on the hidden leaderboard set.

Artifacts: ``reports/prior_replay_20261122/evidence.json``, ``prior_audit.json``, ``per_identity.parquet``, ``summary_eval.parquet``, ``v3_report_eval.json``. The replay source is ``experiments/prior_replication/audit.py``.
