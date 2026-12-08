**What the review is**
* *Alexander* is the node2 council model (`alexander-council-llm.service`, council-27b, model file
  `Qwen3.8-27B-UD-Q4_K_M.gguf`). On 8 December it gave an advisory review of 45 anonymised R3DEV cases: 15 per class,
  seed `casmi26-paper-r3dev-cases-20261208`.
* Codex added a deterministic readback (PR #145, `docs/paper_review_20261208/`).
* Evidence class: advisory model responses plus that readback. Status of the follow-up experiment: *design only*.
* A second council run (0908Z; judge claude-opus-5-5, 6 of 6 reviewers valid, verdict "revise") wrote `plan.md`. Its
  recommendations are included in the table below.

**Verified facts** (from `case_evidence.json`; recomputed in 9.1–9.3)
* 41 of the 45 truths are in the earliest stored pool, and none is lost during preparation.
* Four are absent: C1-01, C1-08, C2-07 and C3-06. The review left the cause open.
* Truth ranking, E0 → E1U on the same pool:

  | class | MRR@25 E0 | MRR@25 E1U |
  |---|---|---|
  | class 1 | 0.5957 | 0.5779 |
  | class 2 | 0.6911 | 0.6284 |
  | class 3 | 0.2318 | 0.4400 |

**Codex's corrections (adopted)**
1. The four references were already absent at both stored checkpoints. They were not removed during preparation.
2. RMSE is the square root of the mean squared error. Here it only measures mass compatibility.
3. Class-1 regression is measured on paired top-1 correctness and MRR@25. The proposed 0.5 ppm threshold has no support.
4. The labelled panel supplies evaluation truth only. The adopted design crosses two source configurations with two
   fixed rankers on the same queries.

**New in this notebook: the cause of the four absent references** (computed in 9.3)

The truth is absent **exactly when the median precursor residual over the view's spectra exceeds 30 ppm**:
* the four absent cases sit at −221, −241, −518 and −427 ppm;
* every present case is within 15.3 ppm.

This is the harness rule at work. It takes the `nanmedian` of the neutral masses and searches the catalogue within
±30 ppm (`harness_t9.py:326-329`, `candidates(ppm=30)`). For example, C1-01 has one good [M+H]+ spectrum (−0.10 ppm)
and three [M−H]− spectra at −221 ppm, so the median is −221 ppm and the truth cannot enter the pool. Section 6 shows
the same mechanism over all 4,437 views.

**Recommendations, and what this notebook does with them**

| # | Recommendation (source) | In this notebook |
|---|---|---|
| 1 | Log where the truth is at three checkpoints: source union, after the top-100 cut, exported top 25 (review MD:51-58; ch. 6) | Sections 4 and 6 give pool / @100 / @25 / @1 per view and the reason for every loss. The source-union checkpoint needs harness logging (route, step 3). |
| 2 | Build the ladder as MRR@25 = Rpool × S25 × C25 (ch. 9) | Section 4.2 computes the three factors per class. |
| 3 | Log the raw truth rank, not only @k flags | `truth_rank` is kept per view (VIEWS, `view_truths_v2.parquet`). |
| 4 | Compare each new ranker with E0 on the same pool; check class-1 regression on paired top-1 and MRR@25 | 9.2 (45 cases, paired); section 8 (V39ag against the incumbent, per class). |
| 5 | Use top-1 RMSE only as a mass-compatibility check | Not used as a score here. |
| 6 | Every read reports train, val and gap % = (train − val) / train | Section 8 prints the V39ag per-fold gaps. The H2O Sparkling Water notebook reports train/val/gap per fold. |
| 7 | A third seed for the noise band | Training work; not in scope here. |
| 8 | InChIKey-14 overlap between train and validation truths must be 0 | The folds here are identity folds (sha256 of the key), so no key is in two folds. |
| 9 | Library dependence per scorer (library-match vs no-match strata) | Next step. |
| 10 | A pre-registered recall experiment for the weak stratum | Section 10 sizes each recall lever. |
| 11 | A stage manifest per run | Provenance prints the runtime and dataset hashes. A full stage manifest is a harness change. |
| 12 | Memo proposals: NaN guards, spawn pools, a frozen notebook core | Engineering backlog, not notebook work. |
