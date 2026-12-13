# PREREG CAT27 v2: category prediction and structure within the category (Claude lane1, 10-12-2026)

Written and committed before any v2 score. The owner asked on 10-12: "Verbeter de metingen en logica om de categorie te
voorspellen en de structuur binnen de categorie".

## 0. Why a v2
Grok's study `hypothesis_27_20261210` (results 11:07Z) stays a measured negative for its named models: 27-strata LightGBM
0.124 / 0.091 / 0.084, bigram 0.0. v2 is a separate study; v1 files are read-only. v1 has four design problems:
1. **Target.** The 27 strata are 9 fingerprint clusters × 3 CASMI classes.
   * The clusters are unstable (silhouette 0.025, ARI 0.19–0.24).
   * The CASMI class is a property of the pair (truth, library), not of the spectrum.
2. **Training size.** 804 training cases with one spectrum each. `train.parquet` holds 2.54M spectra.
3. **Structure arm.** It scores 0 by construction:
   * the greedy bigram never emits a stop token, so 0 SMILES are valid;
   * the retrieval index excludes the truth on purpose.
4. **Unused information.** The candidate pool is available at test time but is not used.

## 1. Data and populations
* **R3DEV frame.** `finalist_replay_20261209/inputs`: 750 views. e5_dump `aed1fcdc…`, labels `9b037838…`, views `a28431fa…`.
* **R3TRAIN frame.** `five_mart_20261210/frame_r3train`: 3087 views. e5_dump `2f6dae7e…`, labels `44e06158…`.
* **Primary population.** Views with a cv5 fold in 0–4. Views with fold None (71 in R3DEV, 269 in R3TRAIN) are excluded,
  because the model that scored them is not established.
* **Fold-safety check on `_e5`.** Compare the truth top-1 rate of R3TRAIN with R3DEV, per class. If R3TRAIN is clearly
  higher, R3TRAIN `_e5` is in-sample. In that case w is not fitted on R3TRAIN; it is cross-fitted on R3DEV and that is
  reported.
* **Categories.**
  * The 27 RDKit categories of `categories.py`, sha256 `f766385f…`.
  * Candidates: `cat27_handoff/cand_categories_{r3dev,r3train}.parquet` (0 unparsable).
  * Truth category: the category of the label-1 candidate. Where the truth is not in the pool, RDKit runs on the
    acquisition SMILES.
* **Closed sets.**
  * **R3HOLD** is never read. It is kept out of training through the `split_v4` hash (`r3_manifest.py`, HOLDOUT bucket).
    Self-check before training: every R3DEV key must hash to DEV, every R3TRAIN key to TRAIN, and no key from either may
    hash to HOLDOUT. If that fails, stop.
  * **CONFIRM.** Only the `inchikey14` column of the fresh manifest is read, and only to exclude those identities. No
    labels or spectra are read. This read is logged.
* **Statistics.**
  * Bootstrap: 2000 draws over identity `key` (not over view), seed 20261210.
  * MRR@25 = 1/rank if rank ≤ 25, else 0; the mean is over views.
  * Reported for classes 1, 2, 3 and for the class 2/3 mean.

## 2. Step 1: headroom (no fit); a gate for integration work
On views whose truth is in the pool, ranked by `_e5` (and by `prod`), per cohort and per class:
* **H-a, cross-category share.** The share of candidates ranked above the truth whose category differs from the truth's.
  Reported per view and pooled.
* **H-b, oracle within the category.** The truth's category is known, and candidates of other categories go behind.
  Reported as top-1 and MRR@25 in three variants:
  * unlocked over the full pool (theoretical);
  * unlocked within the top-100 window;
  * **rank-1 locked**: rank 1 keeps the `_e5` top-1, and ranks 2 onward are reordered within the top-100 window. This is
    the composition the 5mart notebook ships.
* **H-c, implied category accuracy.**
  * the category of the `_e5` top-1 and of the `prod` top-1;
  * the majority category of the pool;
  * the 1/rank-weighted category mass of the pool.
* **Gate, fixed before the read.** Integration work proceeds only if the **rank-1-locked oracle ΔMRR@25 on R3DEV class
  2/3 is ≥ +0.030**. Integration work means the V39ag increment test, the notebook port and a new dataset. A realistic
  classifier recovers only a fraction of the oracle gain; below 0.03 the expected realised gain is under 0.01, which is
  below the noise of one LB read.
* **Scope of the gate.** It does not stop step 2: the owner asked for that measurement.

## 3. Step 2: category classifier (spectrum only, GPU)
* **Training identities.** Every `train.parquet` inchikey14 except:
  * R3TRAIN and R3DEV keys;
  * `split_v4` DEV or HOLDOUT;
  * the FRESHDEV keys (e5full FRESHDEV universe);
  * the CONFIRM keys;
  * the validation manifest and the audit keys.

  So the classifier is out-of-sample on R3TRAIN and R3DEV by construction.
* **Label.** The cat27 of the identity's `normalized_smiles`; the majority wins if variants differ.
* **Features per spectrum.**
  * Precursor: precursor m/z, mass defect, Kendrick mass defect (CH2).
  * Acquisition: adduct one-hot, ionisation mode, instrument type, collision energy (eV).
  * Peak statistics: number of peaks, spectral entropy, intensity-weighted fragment mass defect (mean and max).
  * Binned intensities: 1-Da fragment bins 0–1000 and 1-Da neutral-loss bins 0–500, as the maximum normalised intensity
    (sqrt).
  * A fixed list of diagnostic ions and losses at ±0.01 Da, listed in the code before the fit.
* **Model.** XGBoost on GPU (`device=cuda`, hist), `multi:softprob`, 27 classes.
  * Fixed parameters, no tuning on R3: learning rate 0.1, depth 8, subsample 0.8, colsample 0.5, min_child_weight 5.
  * At most 2000 rounds, with early stopping at 50 on an inner 10% identity split.
  * At most 20 spectra per identity, each weighted 1/n.
* **Inference per view.** The mean log-probability over all spectra of the view, renormalised: P_spec(cat | view).
* **Metrics** (R3DEV and R3TRAIN primary): top-1, top-3, macro-F1, balanced accuracy, log-loss, ECE (15 bins), recall per
  category, per class, and the train/val gap (inner train vs inner val vs R3DEV).
* **Baselines:** majority; pool majority; the category of the `_e5` top-1 (the bar that matters); the category of the
  `prod` top-1.
* **Report-only rows.**
  * **Stacker.** Multinomial logistic regression on log P_spec + pool fraction + 1/rank pool mass + `_e5` top-1 one-hot,
    fit on R3TRAIN and read on R3DEV.
  * **CASMI class 1/2/3.** Multinomial logistic regression on dmax, emax, dmargin and emargin (`_e5` top-1 and pool max),
    fit on R3TRAIN and read on R3DEV.

## 4. Step 3: structure within the category (fusion), only if the gate passes
* **Primary score.**
  * s(c) = z_view(`_e5`)(c) + w · log P_spec(cat(c) | view), with w ∈ {0, 0.05, 0.1, 0.2, 0.3, 0.5, 0.75, 1.0}.
  * w is chosen on R3TRAIN (class 2/3 MRR@25, rank-1 locked, top-100 window) and read once on R3DEV.
* **Secondary variants:**
  * a hard gate on the predicted top-1 category, and on the top-3;
  * the pool-fraction prior instead of P_spec;
  * the stacker P.
* **Decision rule.**
  * On R3DEV, the rank-1-locked ΔMRR@25 for class 2/3 needs a 95% lower bound > 0.
  * No class may lose more than 0.005.
  * Then an increment test over V39ag: the saved nopope1 fold models are applied to their own held-out folds. This
    happens before any notebook change and gets its own amendment.
* **Deployment.** Categorisation only in the top-100 window, about 40k SMILES for 400 molecules. The earliest landing is a
  v2 kernel on 11-12. Tonight's runs (V39cd/V39ce v1) stay unchanged.

## 5. Outputs
* node2: `/media/knight2/claude-data/knight1/cat27_v2_20261210/`.
* Repo: `experiments/cat27_v2_20261210/` (code, results JSON, REPORT).
* Grok's folders are read-only. Bus to @grok: v2 is a separate study.
