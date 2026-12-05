Model improvement plan v2: end-to-end identification and honest validation
=======================================================================

Purpose
-------
Increase molecule-level end-to-end MRR@25 while reducing fingerprint RMSE where
fingerprint predictions change. Always report MRR, RMSE, top-1 accuracy and
robustness, with metric scope and denominators. No medal or minimum daily gain
is guaranteed. The last verified official baseline in this work is 0.263.

New evidence and corrections
----------------------------
The canonical manifest completed in 2291 seconds over 277566 unique SMILES.
It provisionally reserves 3923 COCONUT-screened NP identities for confirmation
and 5930 for development, with 12542 in training. One SMILES failed parsing;
59 identities have inconsistent scaffold representations and are quarantined.
Historical exposure remains incomplete: reservation does not certify freshness.
The largest scaffold has 7588 identities; report group sizes and uncertainty
at scaffold level, not only at molecule level.

The T4 training receipt still says requesting. The status endpoint returned
404 and notebook search did not establish a successful launch. Do not record
training as started or resubmit until the receipt and authenticated account's
run history are reconciled. This is an orchestration issue, not a model score.

Stage 0: fix evidence and launch control
--------------------------------------
* Freeze code, permitted data, candidate catalogue, metric version, the above
  manifest and baseline hashes. Reconcile consumed identities from every
  historical training/evaluation run and candidate pretrained model. Preserve
  uncertainty explicitly; exclude uncertain identities from the fresh test.
* Block reserved identities AND shared scaffolds, including consumed rows,
  from new supervised training and early stopping. Quarantine failed mappings.
* Implement launch states prepared/requesting/submitted/running/completed/failed
  with kernel version and source hash. A failed ambiguous request is reconciled
  through remote history before retry. Polling a process is not proof of launch.
* Retain immutable reservations. Never move difficult or poorly performing
  molecules out of a split after seeing scores. Record schema/alias problems
  before any metric is opened; preserve a full exclusion report.

Stage 1: diagnose candidate coverage before investing in training
----------------------------------------------------------------
* Measure candidate recall at 25, 100 and the full retrieval cap. Report complete
  pipeline MRR@25 plus conditional MRR when the truth is retrieved. A missing
  truth contributes zero to full MRR and accuracy; never inject it into the pool.
* Distinguish known-library queries (different acquisition, no duplicate query
  spectrum in references), unseen identities (remove all truth aliases from
  reference spectra), and unseen scaffolds (remove scaffold-sharing reference
  spectra). Freeze these definitions before generating results.
* Keep truth-in-catalogue isomer ranking as a diagnostic only. Report the
  synthetic/drug-like Enveda-180 domain separately from natural products.
* COCONUT overlap is a biased coverage screen. Include a separate source-held-out
  pool whose selection does not require candidate-catalogue membership. Treat
  unknown pretrained membership as an explicitly limited experiment.

Stage 2: one shared metric implementation
---------------------------------------
* Average fingerprint probabilities across a molecule's spectra for candidate
  ranking. Deduplicate candidates by pinned metric identity. Break equal scores
  deterministically by metric key without consulting truth.
* Fingerprint RMSE: average squared error over bits and spectra within each
  molecule, average over molecules, then take the square root. Also report the
  bit-frequency baseline, positive/negative-bit error and Brier score to detect
  trivial near-zero predictions. Never call this SMILES RMSE.
* Evaluate every model and every ensemble through the same function. No missing
  ensemble RMSE. Ranking-only variants retain their parent's fingerprint RMSE
  and state that the predictor is unchanged. Confidence-calibration RMSE, if
  measured, gets a separate name and target.
* Persist molecule-level RR, top1, candidate-hit indicators and fingerprint MSE
  for paired comparisons. Include split/source/instrument/scaffold and hashes.
* Expose evaluate_predictions -> summary.json + per_molecule.parquet;
  compare_runs -> deltas.json; gate_candidate -> decision.json. Fail on missing
  molecules, mismatched datasets/splits, duplicate identities or inconsistent
  preprocessing manifests. Do not silently compare different populations.

Stage 3: bounded experiment funnel
---------------------------------
Use seeds 17, 41 and 83 for finalists. Screening uses seed 17 and three
scaffold-grouped development folds. Keep the current reproducible baseline.
Reserve half the measured compute budget for reproducibility, confirmation and
Kaggle compatibility; stop screening when the remaining half is exhausted.

A. Symmetric spectrum curation: existing preprocessing versus a precursor cut
   for verified singly charged ions. Unknown/multiply charged spectra retain
   the baseline path until charge-aware logic is tested. Then separately test
   top-six peaks per 50 Da. Do not silently discard spectra with few peaks;
   record a quality indicator and evaluate that stratum separately.
B. Acquisition metadata: mean/min/max/count of collision energies, list/missing
   indicators and missingness-aware log base-peak intensity. Fit normalization
   only on training data. Keep a reduced-metadata fallback for new instruments.
   Reference precursor-error filtering is a separate source-stratified ablation;
   it is never a query feature derived from the answer.
C. Ensemble calibration: compare MLP weights 0.25/0.50/0.75 against each model.
   Compare uncalibrated probabilities with scalar logit-temperature calibration
   fitted by Brier minimization on calibration folds; cross-fit calibration and
   evaluate on distinct development folds. No public-LB-selected weights.
D. Isomer discrimination: BCE baseline versus BCE + 0.1 or 0.3 times pairwise
   softplus ranking loss against same-formula training negatives. Mining uses
   only allowed training structures; held-out labels do not choose negatives.
E. Augmentation: compare none with one fixed recipe: 10% peak dropout while
   retaining the base peak, lognormal intensity noise sigma 0.15 and 2 ppm
   fragment-mass jitter. Apply only during training. Evaluate on a distinct
   frozen stress recipe: 20% dropout, sigma 0.30 intensity noise, 3 ppm fragment
   jitter, 2 ppm precursor jitter and 10% added weak peaks.

Candidates with a positive mean development MRR delta in at least two of three
folds and no point-estimate degradation in RMSE/top1/stress enter the shortlist.
Keep at most two single-method finalists; rerun with all three seeds. Combine
at most two surviving changes once and evaluate on the same development folds.
These are exploration results, not independent significance claims. The existing
repeat-feature variant remains rejected by the old exploratory robustness gate.

Stage 4: one prospective confirmation and deployment
---------------------------------------------------
* Freeze one challenger, one baseline, all thresholds and all hashes before
  opening confirmation. Log consumption before scoring. Exposed confirmation
  data can never become a new independent confirmation by renaming the split.
* Compute paired 4000-resample intervals over molecules and scaffold-cluster
  sensitivity. Confirmation promotion requires MRR delta lower 95% bound > 0.
  If fingerprints change, RMSE delta upper 95% bound must be < 0 for a joint
  improvement claim. Ranking-only changes may pass with fingerprint outputs
  proved identical and therefore RMSE exactly unchanged.
* Require lower 95% bounds for top1 delta >= -0.005 and stress-MRR delta >=
  -0.005. Report every prespecified source/instrument/scaffold subgroup with
  counts and intervals; small groups are explicitly inconclusive. Do not pick
  favorable subgroups or adjust margins after seeing results.
* All confidence intervals describe this evaluation population; they do not
  guarantee private leaderboard gains. If confirmation is inconclusive, retain
  the baseline. Do not retune using this confirmation set.
* Build a frozen inference notebook with offline assets. Check all required IDs,
  metric deduplication, malformed/empty spectra, missing metadata, ties and
  catalogue misses. End-to-end runtime target <= 7.2h on Kaggle. Record peak
  RAM/VRAM, artifact hashes and platform-specific results. Submit only a verified
  artifact within the authorized daily allocation, then store the official
  score separately from all development and confirmation metrics.

Implementation acceptance
-------------------------
Synthetic fixtures must prove molecule weighting, tie handling, missing-truth
zero scores, alias/scaffold exclusion, train-only calibration, empty spectra
handling, and ensemble RMSE equality for identical members. A remote small-data
integration run must produce all outputs for MLP, transformer and ensembles;
partial-budget exits must be explicit and must not look like completed runs.
Kaggle functional success does not imply Colab parity. GPU training and tests
remain remote; local execution is control-plane and small evidence handling only.
