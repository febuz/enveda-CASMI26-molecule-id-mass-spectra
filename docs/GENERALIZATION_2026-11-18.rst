Generalization work,18 November2026
==================================

The new primary is a frozen mixture of the unchanged baseline and FIORA simulated-spectrum matching. There is no confirmed new-data gain yet. Do not infer a medal or leaderboard result.

Official execution correction
----------------------------

The live official API check at09:52UTC returns COMPLETE together with a nonempty
errorDescription for both58383900 and58385027: the hidden notebook rerun failed.
Neither attempt has an exposed score. The earlier status-only receipt did not
capture that field and cannot establish a valid scored entry. Error-aware
monitoring now rejects such responses.

The hidden traceback is not exposed by this API. Therefore no unique root cause
is claimed. Concrete risks in the original path include brittle chemical
representation assertions and retaining every query's candidate matrices. A
separate compatibility branch uses streaming Polars inference, retains original
SMILES, recomputes and deduplicates metric keys, processes variable query counts
and has an explicit timed completion path. It keeps the original trained model
and weights. Its remote regression and whole-input tests must pass before any
new official repair attempt. This is not promotion of FIORA or the relative ranker.

Post-mortem on two consumed cohorts
---------------------------------

The rejected ranker assigns56.4% of total tree gain to continuous mass error. Correct candidates have median0.0395ppm on the332 external development cases versus1.9542ppm on the consumed128. This is a strong calibration/source-shift warning, not proof that mass alone caused every failure. Positive-candidate MIST coverage changes from81.1% to60.6% too.

New relative-evidence ranker
--------------------------

Polars/Arrow -> Parquet -> PySpark/SynapseML, with exact native/JVM parity. Continuous sub-ppm mass errors and absolute chemistry priors are removed; the selected variant includes only a coarse5ppm error bin. Two variants, identity-grouped OOF and leave-entire-cohort-out tests were prespecified.

Selected relative_mass_bin5, residual weight0.5, preserve baseline top1:

* OOF332:0.28340 ->0.29596.
* OOF128:0.67817 ->0.68487.
* Train128/test332:0.28340 ->0.28972.
* Train332/test128:0.67817 ->0.68270.

The original top1 is preserved by construction in all four comparisons; these
gains concern positions2--25 and do not demonstrate improved top1 accuracy.
These are exploratory DEVELOPMENT results; both cohorts were already observed.
This ranker remains a separate unconfirmed candidate and is not selected on the
new confirmation outcome.

Actual forward simulation
-------------------------

Pinned FIORA MSnLib-v7 open weights now run on Tesla T4 without pandas. All10 publisher examples reproduce with square-root cosine essentially1.0 after preserving the raw fragment-level representation for the publisher fixture. Duplicate-mass centroids are used separately for spectral matching. Strict state loading, MIT provenance and source hashes are retained.72 predicted training spectra were generated for24 training-only compounds at3 native HCD CE values. These are predictions, not measurements. No arbitrary NCE/eV conversion was made.

A development-only study simulated2709 structure/adduct/energy conditions and tested48 hash-selected real queries (24 per consumed cohort). Six candidate graph failures were explicitly logged. Nine residual variants and permuted-score controls were evaluated, followed by two fixed quality gates with exact prediction replay parity.

Primary quality40 gate: use high forward weight0.5 only for cosine>=0.4, first-vs-second margin>=0.05 and>=3 matched fragments; otherwise weight0.1. Only the first20 baseline candidates are simulated at native CE10/20/40. Unsupported adducts retain the baseline. Matched precursor peaks are removed.

* Development sourceA:MRR0.296875 ->0.312500;95% exploratory delta interval[0,0.046875].
* Development sourceB:MRR0.718750 ->0.784722;95% exploratory delta interval[-0.006944,0.156250].
* Permuting spectral scores degrades both cohorts. This supports a real matching signal, but does not substitute for new confirmation.

The primary method and all parameters are frozen in experiments/generalization_20261118/frozen_primary_forward.json BEFORE any new strict label outcomes are opened. Relative-ranker and FIORA results must not be combined post hoc on that new panel.

New strictly reserved evaluation
--------------------------------

A new256-identity real-spectrum panel is prepared by source/adduct round robin. It excludes conservative supersets of the old14000 neural selection pool (14032), augmentation preselection (8448), consumed evaluation identities and the public reserved-identity hashes:22454 unique metric identities excluded in total. Exact sets and construction hashes remain on Kaggle. This does not guarantee absence from foundation-model pretraining and is not an MCES-distance split.

The earlier augmentation128 locked file was not opened. The new256 labels remain sealed until the frozen model finishes all predictions. A reference-exclusion mask removes133 rows from the120000-row reference snapshot; the evaluator verifies the entire mask again after prediction. Original reference asset hashes are checked before inference.

Live execution
--------------

Kaggle CPU casmi26-strict-blind-baseline runs generic baseline inference and candidate preparation on the observed inputs and exclusion mask. It never opens ground-truth labels. run_generalization_campaign.py is an API-only background controller: once baseline finishes, run frozen T4 forward inference, then one CPU evaluation; collect small receipts, update VERSIONS and publish privately. No new model choice is made using the strict outcomes.

Promotion is not automatic: positive paired MRR with95% identity CI excluding zero, no net top1 loss and<=1% candidate failures are required even to proceed to full400 offline compatibility and noise robustness checks. The official production version remains unchanged. No public/private leaderboard score is implied. No local model/data tests or large downloads were performed.

Source and receipts
-------------------

* Code:experiments/generalization_20261118/.
* Evidence:reports/progress_20261118/generalization/.
* FIORA:https://github.com/BAMeScience/fiora/tree/e19ef82c9a6cb9dbac92bce23e914008f1aeb44e .

Frozen forward-channel robustness
--------------------------------

An additional private Kaggle CPU notebook runs ten prespecified controls on the
same48 consumed development queries. These include intensity-scale and peak-order
invariance,2/10ppm mass jitter, lognormal intensity noise,20% missing peaks,
spurious peaks and two combined perturbation levels. Stochastic conditions use
three reproducible repeats, averaged within identity before paired uncertainty
estimation. The primary quality gate and residual weights are not reselected.

This test holds baseline candidate retrieval and ranking fixed. It diagnoses
only the incremental forward-spectrum channel. It is neither an independent
confirmation nor proof of end-to-end robustness. Synthetic peak perturbations
are labelled as such; they are not additional measured molecules.

Forward-channel diagnostic outcome
----------------------------------

The CPU worker completed in101.04s, no pandas/GPU. All96 scale/order checks
passed; clean results exactly reproduce the selected development gate.
In all seven stochastic conditions the average MRR remains above the unchanged
original baseline in both24-identity subsets. Moderate combined perturbation:
0.30754/0.77431 versus original baselines0.296875/0.71875; severe combined:
0.29737/0.73611. Missing20% of peaks lowers the second cohort from0.78472 clean
to0.75116, showing genuine sensitivity. This is a small conditional diagnostic,
not statistically established generalization or full pipeline robustness.

Novelty description, without outcomes
------------------------------------

The separate CPU data steward compares256 targets against22462 specified
project-pool structures.147 have a nonempty Murcko scaffold absent from those
pools,73 have a seen nonempty scaffold and36 are acyclic (not treated as sharing
a meaningful empty scaffold).142 have maximum Morgan radius2/2048bit Tanimoto
below0.5; the median maximum similarity is0.47194. Raw target structures are not
exported, no prediction/correctness files are read and no model choice is made.
These distances do not describe all foundation pretraining or the full candidate
catalogue, so they do not prove universal chemical novelty.

Execution repair background control
-----------------------------------

run_safe_submission_repair.py waits for the independent functional regression,
verifies its worker hash, then runs the same frozen baseline on all mounted
competition inputs offline. Only a complete, nondegraded, metric-valid execution
can lead to one official repair request under the existing authorization for a
functioning entry. It checks errorDescription as well as status and retains an
intent/response to prevent blind duplicate requests. No unconfirmed learned
model is promoted or submitted through this controller. All compute is remote.
