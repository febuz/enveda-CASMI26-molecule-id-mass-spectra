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

One-time strict256 confirmation
--------------------------------

{
  "utc": "2026-11-18T10:13:39.295822+00:00",
  "status": "fresh_positive_candidate_pending_full_validation",
  "metrics": {
    "status": "completed_once_frozen_primary_confirmation",
    "primary_method": "FIORA_quality40",
    "baseline": {
      "mrr25": 0.4047845203968825,
      "top1": 0.3125,
      "top5": 0.50390625,
      "top25": 0.71484375,
      "molecules": 256
    },
    "selected": {
      "mrr25": 0.41575663045849165,
      "top1": 0.328125,
      "top5": 0.51171875,
      "top25": 0.71484375,
      "molecules": 256
    },
    "mrr_delta": 0.010972110061609143,
    "relative_mrr_change": 0.02710605151316366,
    "paired_identity_ci95": [
      0.0026617132229494363,
      0.021153152435034323
    ],
    "improved_identities": 10,
    "worsened_identities": 2,
    "subgroups": {
      "enveda-180": {
        "baseline": {
          "mrr25": 0.3810934980052627,
          "top1": 0.2727272727272727,
          "top5": 0.5151515151515151,
          "top25": 0.6666666666666666,
          "molecules": 33
        },
        "selected": {
          "mrr25": 0.39624501315677785,
          "top1": 0.30303030303030304,
          "top5": 0.5151515151515151,
          "top25": 0.6666666666666666,
          "molecules": 33
        },
        "delta": 0.015151515151515152
      },
      "pluskal_ms2": {
        "baseline": {
          "mrr25": 0.4346350078492936,
          "top1": 0.35714285714285715,
          "top5": 0.5,
          "top25": 0.7142857142857143,
          "molecules": 28
        },
        "selected": {
          "mrr25": 0.47451596023024595,
          "top1": 0.42857142857142855,
          "top5": 0.5357142857142857,
          "top25": 0.7142857142857143,
          "molecules": 28
        },
        "delta": 0.03988095238095237
      },
      "gnps": {
        "baseline": {
          "mrr25": 0.4190327380952381,
          "top1": 0.34375,
          "top5": 0.53125,
          "top25": 0.75,
          "molecules": 32
        },
        "selected": {
          "mrr25": 0.4432142857142857,
          "top1": 0.375,
          "top5": 0.53125,
          "top25": 0.75,
          "molecules": 32
        },
        "delta": 0.02418154761904762
      },
      "spectraverse": {
        "baseline": {
          "mrr25": 0.49004329004329006,
          "top1": 0.375,
          "top5": 0.5625,
          "top25": 0.90625,
          "molecules": 32
        },
        "selected": {
          "mrr25": 0.5028273809523809,
          "top1": 0.375,
          "top5": 0.59375,
          "top25": 0.90625,
          "molecules": 32
        },
        "delta": 0.012784090909090908
      },
      "riken": {
        "baseline": {
          "mrr25": 0.3151564973815613,
          "top1": 0.21739130434782608,
          "top5": 0.43478260869565216,
          "top25": 0.6521739130434783,
          "molecules": 23
        },
        "selected": {
          "mrr25": 0.31549750334916576,
          "top1": 0.21739130434782608,
          "top5": 0.43478260869565216,
          "top25": 0.6521739130434783,
          "molecules": 23
        },
        "delta": 0.00034100596760443307
      },
      "massbank": {
        "baseline": {
          "mrr25": 0.3421829836829836,
          "top1": 0.2,
          "top5": 0.52,
          "top25": 0.68,
          "molecules": 25
        },
        "selected": {
          "mrr25": 0.3419052059052059,
          "top1": 0.2,
          "top5": 0.52,
          "top25": 0.68,
          "molecules": 25
        },
        "delta": -0.0002777777777777779
      },
      "mona": {
        "baseline": {
          "mrr25": 0.2614450961225155,
          "top1": 0.16129032258064516,
          "top5": 0.3548387096774194,
          "top25": 0.5161290322580645,
          "molecules": 31
        },
        "selected": {
          "mrr25": 0.2614450961225155,
          "top1": 0.16129032258064516,
          "top5": 0.3548387096774194,
          "top25": 0.5161290322580645,
          "molecules": 31
        },
        "delta": 0.0
      },
      "drug_plus": {
        "baseline": {
          "mrr25": 0.7645454545454544,
          "top1": 0.7,
          "top5": 0.85,
          "top25": 0.9,
          "molecules": 20
        },
        "selected": {
          "mrr25": 0.7645454545454544,
          "top1": 0.7,
          "top5": 0.85,
          "top25": 0.9,
          "molecules": 20
        },
        "delta": 0.0
      },
      "msdial": {
        "baseline": {
          "mrr25": 0.37708861651169345,
          "top1": 0.34615384615384615,
          "top5": 0.38461538461538464,
          "top25": 0.6923076923076923,
          "molecules": 26
        },
        "selected": {
          "mrr25": 0.37687728937728937,
          "top1": 0.34615384615384615,
          "top5": 0.38461538461538464,
          "top25": 0.6923076923076923,
          "molecules": 26
        },
        "delta": -0.0002113271344040578
      },
      "enveda-np-examples": {
        "baseline": {
          "mrr25": 0.1111111111111111,
          "top1": 0.0,
          "top5": 0.0,
          "top25": 1.0,
          "molecules": 1
        },
        "selected": {
          "mrr25": 0.125,
          "top1": 0.0,
          "top5": 0.0,
          "top25": 1.0,
          "molecules": 1
        },
        "delta": 0.013888888888888895
      },
      "masaryk": {
        "baseline": {
          "mrr25": 0.13484848484848483,
          "top1": 0.0,
          "top5": 0.4,
          "top25": 0.6,
          "molecules": 5
        },
        "selected": {
          "mrr25": 0.13484848484848483,
          "top1": 0.0,
          "top5": 0.4,
          "top25": 0.6,
          "molecules": 5
        },
        "delta": 0.0
      }
    },
    "reference_exclusion_mask_verified": true,
    "candidate_failure_fraction": 0.0034653465346534654,
    "eligible_for_full_competition_test": true,
    "full_400_offline_inference_tested": false,
    "new_method_noise_robustness_tested": false,
    "production_promoted": false,
    "foundation_pretraining_overlap": "Unknown; project selection/training pools excluded, target structures preexist in catalogue",
    "selected_configuration_changed": false,
    "pandas_imported": false,
    "selection_sha256": "6b523be803136eac9ff3511b7a9403bdbd7d74d810969682e3486f59aff2517c",
    "new_locked_labels_now_consumed": true,
    "old_augmentation_locked128_opened": false,
    "official_score": null,
    "seconds": 354.81942322199995
  },
  "production_promoted": false,
  "official_submission_requested": false
}

Official execution-repair outcome
---------------------------------

{
  "utc": "2026-11-18T14:18:19.471652+00:00",
  "status": "official_scored",
  "submission_ref": 58510393,
  "submission": {
    "ref": 58510393,
    "totalBytes": 619339,
    "date": "2026-11-18T13:01:26.910Z",
    "description": "Frozen fragment execution repair 2026-11-18 v1: Polars streaming, dynamic input IDs and metric-safe source SMILES. Original trained weights; no quality or medal claim.",
    "errorDescription": null,
    "fileName": "submission.csv",
    "publicScore": "0.177",
    "privateScore": null,
    "status": "COMPLETE",
    "submittedBy": "develuse",
    "submittedByRef": "develuse",
    "teamName": "Edwin Hauwert M.Sc.",
    "url": "/submissions/58510393/58510393.raw"
  },
  "public_score": "0.177",
  "award_claim": false,
  "hidden_traceback_exposed": false
}
