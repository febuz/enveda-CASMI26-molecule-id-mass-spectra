Ring-family specialists for CASMI26
==================================

Status: experimental branch requested by Edwin,18 November2026. The frozen
FIORA confirmation and execution-repair submission are separate. A class
classifier alone is not an identification model or evidence of higher MRR.

What the measurements justify
-----------------------------

The new256-identity panel contains147 previously unseen nonempty Murcko cores
relative to the specified22462 project-pool structures;36 targets are acyclic.
This supports testing a hierarchy of broad families, rather than an exact-core
softmax that cannot name a previously unseen class. External foundation-model
pretraining overlap remains unknown.

Separately, the frozen FIORA mixture passed its one-time confirmation:
MRR0.40478452 ->0.41575663 (+2.7106% relative), top1 80 ->84/256,
paired95% MRR delta interval[0.0026617,0.0211532]. No ring router contributed to
that result. No official leaderboard or medal inference follows from it.

How to route an unknown spectrum
--------------------------------

1. Encode measured fragment peaks, neutral-loss patterns, precursor and adduct.
   A supervised classifier estimates p(family | spectrum), with calibration
   learned on development data. No target SMILES, true class or source name
   enters the query features.
2. Known TRAINING structures and enumerated CANDIDATE structures receive a
   deterministic RDKit label. These structural labels can train the classifier
   or check a candidate's compatibility with its predicted query family.
3. Combine specialist scores softly. Uncertain or unsupported domains keep the
   global model; an erroneous family prediction must not delete the true
   candidate. Exact specialist mixture weights still require development MRR
   tests and a new confirmation before deployment.
4. Evaluate classification, calibration and final identification separately.
   Better family AUC is insufficient if MRR@25 falls after routing.

NPClassifier is a useful reference for classifying known structures into a
biosynthetic hierarchy, but its inputs are structural fingerprints. It is not
an MS-only oracle for unknown query structures:
https://pubs.acs.org/doi/10.1021/acs.jnatprod.1c00399 .

Operational ontology and model hypotheses
-----------------------------------------

The first mutually exclusive ontology uses the following priority: acyclic;
macrocycle (an RDKit atom ring of size>=12); spiro/bridged; fused; remaining
single rings; remaining multiple unfused rings. It is an operational partition,
not a complete natural-product taxonomy or a unique chemical ring decomposition.

=============================== ===========================================
Family                          First hypothesis to test
=============================== ===========================================
Acyclic                         Global baseline and local FIORA evidence
Macrocycle                      GLACIER-MSG subgraphs; extra cyclic standards
Spiro or bridged                 GLACIER-MSG and MIST connectivity evidence
Fused aromatic                  MIST fingerprint and ring-fragment evidence
Fused mixed/saturated           FIORA versus GLACIER-MSG, measured CE variation
Single aromatic                 MIST plus global analogue evidence
Single nonaromatic heterocycle  Charge/adduct-aware local fragmentation
Single nonaromatic carbocycle   Global and predicted-fragment evidence
Multiple unfused rings          Local cleavage and cross-ring connectivity
=============================== ===========================================

These are competing hypotheses, not established per-family winners. Fragment
mass conservation and charge retention apply across families. A connected ring
fragment often requires more than one bond cleavage, motivating a comparison of
local cleavage with subgraph models. Rearrangement and ionization chemistry
mean simple graph cuts are incomplete physical models.

An oxygen-rich5/6-member ring is stored as an additional structural proxy. It is
not called a confirmed sugar or glycoside. Exact neutral-loss hypotheses can
support a candidate, but a mass loss is not a unique structural identification.

Use only permissible model variants. The publisher repository describes
GLACIER and ICEBERG and distinguishes its MassSpecGym and NIST workflows:
https://github.com/coleygroup/ms-pred . Existing host permissions are pinned in
reports/research/host_permissions.json. NIST-derived weights are excluded.

First executable classifier pilot
---------------------------------

Data preparation and fitting are separate private Kaggle notebooks. All
processing is remote: Polars/Arrow/native Parquet -> PySpark/SynapseML -> a
native LightGBM export, with JVM/native probability parity. No pandas is used.

Parents are selected from the previously excluded14032-identity preselection
pool, and the entire8448 augmentation preselection superset is excluded without
opening its older locked128 file. Consumed/public reserved identities are
excluded too. The new strict256 inputs are not mounted. Positive mode only is
the initial scope. Per-class quotas cap train/development/validation at384/96/96.

All identities, acquisitions and synthetic measurement noise stay in the same
role. Nonempty atom-specific Murcko cores define groups. Acyclic compounds use
their full generic graph topology, rather than pretending every empty Murcko
core is the same informative scaffold. Group intersections are asserted empty.

Two fixed models share100 iterations,15 leaves and depth5:

* Metadata/spectrum-shape control:12 query-observable features.
* Spectral model:the same12 plus128 relative-fragment,128 neutral-loss and128
  absolute-fragment intensity bins. No mass-error-to-truth feature is used.

Training receives one marked noise variant per parent. Temperature selection
uses development logloss over[0.7,1,1.5,2,3]. One separate scaffold validation
reports class accuracy, top2, macro-F1, supported-class AUC, logloss, multiclass
Brier and ECE, together with a class-prior control. A scaffold-cluster bootstrap
compares spectral and simpler models. Calibration applies to this class-capped
pilot distribution; the unknown competition class prevalence may differ.

Extra data: traceable measured spectra first
-------------------------------------------

The MSnLib paper provides open annotated MS2/MSn spectra, and explicitly links
the deposited libraries and licenses:
https://www.nature.com/articles/s41592-025-02813-0 . The pinned additional source
is Zenodo21105617, the positive and negative TargetMol natural-product MS2 JSON
files, total43,855,344 bytes, CC BY4.0. Original size/MD5 and metadata SHA are in
reports/research/ring_family_20261118/msnlib_targetmol_source.json.

The curator must retain source IDs, instrument/energy where supplied, SMILES,
metric identity, numeric peaks and family assignment. Existing training-parent
identities can supply extra acquisitions. Development/validation identities
stay outside training. Newly encountered identities remain separately indexed
until all held-out identity/scaffold exclusions are verified. More acquisitions
of one molecule are not more independent molecules.

MassSpecGym is another permitted measured-source option, with source/split
metadata and public documentation:
https://huggingface.co/datasets/roman-bushuiev/MassSpecGym . Reuse the staged
compact artifacts before downloading a full corpus. Respect per-record rights
when adding MassBank; its records do not all share one universal license.

FIORA-generated spectra may later supplement TRAINING-only structures with
explicit simulated provenance and weights. Simulations, perturbed peaks and
rendered spectrum pictures never become measured validation evidence. Source
scaffold coverage, duplicate rate and gain on a reserved real-spectrum test
determine whether each data addition is retained.

Artifacts and promotion gates
------------------------------

Code:experiments/generalization_20261118/ring_ontology.py,
prepare_ring_router.py,train_ring_router.py,ring_router_plan.json.
Control:run_ring_router_campaign.py. Evidence is captured under
reports/progress_20261118/generalization/ring_control/.

Classification must first outperform the simple control on unseen scaffold
groups. Then compare global, soft-family consistency, learned specialists and
a permuted-family placebo on development identification panels. Freeze any
winner before a new real-spectrum confirmation. Classify unknown families
conservatively, measure runtime, and complete offline/hidden-input checks.
No automatic deployment follows from the classifier pilot.

Readable results of the first pilot
-----------------------------------

Actual split:2300 training parents,509 development parents,446 validation
parents in408 scaffold groups. The9-family spectral model was selected on
development logloss before this validation.

=============================== =============== ================
Scaffold validation metric      Metadata/shape  Spectral bins
=============================== =============== ================
Family accuracy                 26.46%          34.75%
Top2 family accuracy            50.22%          55.83%
Macro-F1                        0.1745          0.2605
Supported-class macro AUC       0.6902          0.7268
Logloss                         1.7826          1.7041
Multiclass Brier                 0.8047          0.7739
ECE,5 bins                      0.0072          0.0585
=============================== =============== ================

Accuracy gain:+8.30 percentage points; scaffold-cluster95% interval
[+3.52,+12.96] points. Native/JVM probability parity passed; no pandas was
imported. The47.42s worker time excludes downloading/starting the Spark runtime.

This is useful but uncertain family information. Calibration ECE is worse,
despite better logloss/Brier, so do not call its confidence universally reliable.
Several rare validation families have1--4 examples; per-family model superiority
cannot be inferred from them. Under the fixed noise perturbation, spectral
family accuracy is35.43%, macro-F1 is0.2338 and AUC is0.7252. This is one
perturbation diagnostic, not additional independent molecules or proven gain.

The measured-source curator accepts16734 MS2 spectra for1420 metric identities.
Its checksummed source files contain JSON Lines despite the .json extension;
the parser now records that representation explicitly.269 acquisitions of25
existing training identities are eligible;21 acquisitions of1 held-out identity
and1026 acquisitions of101 held-out scaffold identities are excluded.15418
spectra for1293 outside-pilot identities remain separately indexed for split
review. No extra-data model was fitted in this curation step.

The fixed identification ablation is8 soft consistency variants (raw/prior-
corrected probabilities,2 weights,0/1 protected original guesses), each with a
paired permuted-family control. Equal candidate-family scores use average ranks
to avoid arbitrary tie advantages. Query families are inferred from MS; only
candidate structures are labelled directly. Its460 identities are consumed
development data, and the result is not a new confirmation. A protected original
top1 cannot itself demonstrate improved top1 identification.

Decision after the identification ablation
------------------------------------------

No routing variant passed the prespecified gate on both development sources.
The largest external332 gain was only0.00004344 MRR; the corresponding128-case
delta was-0.00001691. No variant increased top1. These conservative
entropy-weighted consistency scores barely reorder candidates, so this is not
evidence that every learned family specialist would fail. It does establish
that this specific addition has no demonstrated useful identification gain.
It is not promoted, and its tiny development differences are not rounded into
a claimed improvement.

Next evidence-gated comparison: stronger spectrum embeddings for family
prediction, and learned per-family ranking experts with sufficient independent
training support. Compare them with the global model using predicted query
family probabilities, a shuffled-family control and a new frozen confirmation.
Extra measured acquisitions can expand the eligible training identities;
outside-pilot structures require protected split construction first. The
separately confirmed FIORA gain is retained as its own result, not attributed
to this ring classifier.

Measured classification outcome
-------------------------------

{
  "status": "completed_ring_family_classification_pilot",
  "chosen_by_development": "spectral_histograms",
  "variants": {
    "metadata_shape": {
      "temperature_selected_on_development": 1.5,
      "development": {
        "accuracy": 0.2593320235756385,
        "top2_accuracy": 0.4636542239685658,
        "macro_f1_present_classes": 0.17685737910009044,
        "balanced_accuracy_present_classes": 0.22455935926283083,
        "log_loss": 1.8338404842342464,
        "brier_multiclass": 0.8169226556227676,
        "ece_5bins": 0.01421889352973935,
        "macro_ovr_auc_supported_classes": 0.738916116087485,
        "identities": 509,
        "per_class": {
          "0": {
            "support": 61,
            "precision": 0.3958333333333333,
            "recall": 0.3114754098360656
          },
          "1": {
            "support": 6,
            "precision": 0.0,
            "recall": 0.0
          },
          "2": {
            "support": 96,
            "precision": 0.2777777777777778,
            "recall": 0.2604166666666667
          },
          "3": {
            "support": 96,
            "precision": 0.3235294117647059,
            "recall": 0.34375
          },
          "4": {
            "support": 96,
            "precision": 0.22727272727272727,
            "recall": 0.10416666666666667
          },
          "5": {
            "support": 17,
            "precision": 0.10476190476190476,
            "recall": 0.6470588235294118
          },
          "6": {
            "support": 28,
            "precision": 0.0,
            "recall": 0.0
          },
          "7": {
            "support": 13,
            "precision": 0.0,
            "recall": 0.0
          },
          "8": {
            "support": 96,
            "precision": 0.288135593220339,
            "recall": 0.3541666666666667
          }
        }
      },
      "scaffold_validation": {
        "accuracy": 0.2645739910313901,
        "top2_accuracy": 0.5022421524663677,
        "macro_f1_present_classes": 0.17447562697768706,
        "balanced_accuracy_present_classes": 0.26650098872321093,
        "log_loss": 1.782639307202608,
        "brier_multiclass": 0.8047404598442638,
        "ece_5bins": 0.007225999797650318,
        "macro_ovr_auc_supported_classes": 0.6902092246831075,
        "identities": 446,
        "per_class": {
          "0": {
            "support": 54,
            "precision": 0.46511627906976744,
            "recall": 0.37037037037037035
          },
          "1": {
            "support": 4,
            "precision": 0.0,
            "recall": 0.0
          },
          "2": {
            "support": 77,
            "precision": 0.17857142857142858,
            "recall": 0.19480519480519481
          },
          "3": {
            "support": 96,
            "precision": 0.29,
            "recall": 0.3020833333333333
          },
          "4": {
            "support": 96,
            "precision": 0.3333333333333333,
            "recall": 0.1875
          },
          "5": {
            "support": 3,
            "precision": 0.03896103896103896,
            "recall": 1.0
          },
          "6": {
            "support": 19,
            "precision": 0.0,
            "recall": 0.0
          },
          "7": {
            "support": 1,
            "precision": 0.0,
            "recall": 0.0
          },
          "8": {
            "support": 96,
            "precision": 0.3793103448275862,
            "recall": 0.34375
          }
        }
      },
      "noise_validation": {
        "accuracy": 0.2645739910313901,
        "top2_accuracy": 0.5067264573991032,
        "macro_f1_present_classes": 0.17157270342453257,
        "balanced_accuracy_present_classes": 0.2647005772005772,
        "log_loss": 1.7810094314371023,
        "brier_multiclass": 0.8045000726310346,
        "ece_5bins": 0.018366737489360286,
        "macro_ovr_auc_supported_classes": 0.7074063837632918,
        "identities": 446,
        "per_class": {
          "0": {
            "support": 54,
            "precision": 0.4186046511627907,
            "recall": 0.3333333333333333
          },
          "1": {
            "support": 4,
            "precision": 0.0,
            "recall": 0.0
          },
          "2": {
            "support": 77,
            "precision": 0.1744186046511628,
            "recall": 0.19480519480519481
          },
          "3": {
            "support": 96,
            "precision": 0.27835051546391754,
            "recall": 0.28125
          },
          "4": {
            "support": 96,
            "precision": 0.32727272727272727,
            "recall": 0.1875
          },
          "5": {
            "support": 3,
            "precision": 0.043478260869565216,
            "recall": 1.0
          },
          "6": {
            "support": 19,
            "precision": 0.0,
            "recall": 0.0
          },
          "7": {
            "support": 1,
            "precision": 0.0,
            "recall": 0.0
          },
          "8": {
            "support": 96,
            "precision": 0.3894736842105263,
            "recall": 0.3854166666666667
          }
        }
      },
      "native_jvm_parity_max_error": 0.0
    },
    "spectral_histograms": {
      "temperature_selected_on_development": 1.5,
      "development": {
        "accuracy": 0.3300589390962672,
        "top2_accuracy": 0.5363457760314342,
        "macro_f1_present_classes": 0.22620776129960607,
        "balanced_accuracy_present_classes": 0.25739535340547876,
        "log_loss": 1.775407598822923,
        "brier_multiclass": 0.7929698294776052,
        "ece_5bins": 0.04248246335709511,
        "macro_ovr_auc_supported_classes": 0.7522361662892495,
        "identities": 509,
        "per_class": {
          "0": {
            "support": 61,
            "precision": 0.5454545454545454,
            "recall": 0.4918032786885246
          },
          "1": {
            "support": 6,
            "precision": 0.0,
            "recall": 0.0
          },
          "2": {
            "support": 96,
            "precision": 0.3711340206185567,
            "recall": 0.375
          },
          "3": {
            "support": 96,
            "precision": 0.3763440860215054,
            "recall": 0.3645833333333333
          },
          "4": {
            "support": 96,
            "precision": 0.27692307692307694,
            "recall": 0.1875
          },
          "5": {
            "support": 17,
            "precision": 0.10256410256410256,
            "recall": 0.47058823529411764
          },
          "6": {
            "support": 28,
            "precision": 0.0,
            "recall": 0.0
          },
          "7": {
            "support": 13,
            "precision": 0.0,
            "recall": 0.0
          },
          "8": {
            "support": 96,
            "precision": 0.3474576271186441,
            "recall": 0.4270833333333333
          }
        }
      },
      "scaffold_validation": {
        "accuracy": 0.3475336322869955,
        "top2_accuracy": 0.5582959641255605,
        "macro_f1_present_classes": 0.2605368890906665,
        "balanced_accuracy_present_classes": 0.34604644326866546,
        "log_loss": 1.7041087098026801,
        "brier_multiclass": 0.7739282517890375,
        "ece_5bins": 0.05851106659162844,
        "macro_ovr_auc_supported_classes": 0.7267977853274618,
        "identities": 446,
        "per_class": {
          "0": {
            "support": 54,
            "precision": 0.6304347826086957,
            "recall": 0.5370370370370371
          },
          "1": {
            "support": 4,
            "precision": 0.3333333333333333,
            "recall": 0.25
          },
          "2": {
            "support": 77,
            "precision": 0.3384615384615385,
            "recall": 0.2857142857142857
          },
          "3": {
            "support": 96,
            "precision": 0.38461538461538464,
            "recall": 0.3645833333333333
          },
          "4": {
            "support": 96,
            "precision": 0.4444444444444444,
            "recall": 0.2916666666666667
          },
          "5": {
            "support": 3,
            "precision": 0.045454545454545456,
            "recall": 1.0
          },
          "6": {
            "support": 19,
            "precision": 0.0,
            "recall": 0.0
          },
          "7": {
            "support": 1,
            "precision": 0.0,
            "recall": 0.0
          },
          "8": {
            "support": 96,
            "precision": 0.33035714285714285,
            "recall": 0.3854166666666667
          }
        }
      },
      "noise_validation": {
        "accuracy": 0.3542600896860987,
        "top2_accuracy": 0.5493273542600897,
        "macro_f1_present_classes": 0.23381159626574816,
        "balanced_accuracy_present_classes": 0.3235129068462401,
        "log_loss": 1.711275654515511,
        "brier_multiclass": 0.7766972071639907,
        "ece_5bins": 0.06486561267862084,
        "macro_ovr_auc_supported_classes": 0.7251830026997912,
        "identities": 446,
        "per_class": {
          "0": {
            "support": 54,
            "precision": 0.6382978723404256,
            "recall": 0.5555555555555556
          },
          "1": {
            "support": 4,
            "precision": 0.0,
            "recall": 0.0
          },
          "2": {
            "support": 77,
            "precision": 0.3230769230769231,
            "recall": 0.2727272727272727
          },
          "3": {
            "support": 96,
            "precision": 0.391304347826087,
            "recall": 0.375
          },
          "4": {
            "support": 96,
            "precision": 0.4696969696969697,
            "recall": 0.3229166666666667
          },
          "5": {
            "support": 3,
            "precision": 0.046875,
            "recall": 1.0
          },
          "6": {
            "support": 19,
            "precision": 0.0,
            "recall": 0.0
          },
          "7": {
            "support": 1,
            "precision": 0.0,
            "recall": 0.0
          },
          "8": {
            "support": 96,
            "precision": 0.33636363636363636,
            "recall": 0.3854166666666667
          }
        }
      },
      "native_jvm_parity_max_error": 0.0
    }
  },
  "class_prior_validation": {
    "accuracy": 0.21524663677130046,
    "top2_accuracy": 0.4304932735426009,
    "macro_f1_present_classes": 0.03936039360393604,
    "balanced_accuracy_present_classes": 0.1111111111111111,
    "log_loss": 1.9511544722470984,
    "brier_multiclass": 0.8480353709088132,
    "ece_5bins": 0.04829011503217001,
    "macro_ovr_auc_supported_classes": 0.5,
    "identities": 446,
    "per_class": {
      "0": {
        "support": 54,
        "precision": 0.0,
        "recall": 0.0
      },
      "1": {
        "support": 4,
        "precision": 0.0,
        "recall": 0.0
      },
      "2": {
        "support": 77,
        "precision": 0.0,
        "recall": 0.0
      },
      "3": {
        "support": 96,
        "precision": 0.21524663677130046,
        "recall": 1.0
      },
      "4": {
        "support": 96,
        "precision": 0.0,
        "recall": 0.0
      },
      "5": {
        "support": 3,
        "precision": 0.0,
        "recall": 0.0
      },
      "6": {
        "support": 19,
        "precision": 0.0,
        "recall": 0.0
      },
      "7": {
        "support": 1,
        "precision": 0.0,
        "recall": 0.0
      },
      "8": {
        "support": 96,
        "precision": 0.0,
        "recall": 0.0
      }
    }
  },
  "spectral_minus_metadata_validation_accuracy": 0.08295964125560538,
  "scaffold_cluster_bootstrap_ci95": [
    0.035162907268170424,
    0.12963778756730301
  ],
  "validation_scaffold_groups": 408,
  "parents": 3255,
  "role_family_counts": {
    "train": {
      "acyclic": 277,
      "macrocycle": 38,
      "spiro_or_bridged": 376,
      "fused_aromatic": 384,
      "fused_mixed_or_saturated": 384,
      "single_aromatic_ring": 384,
      "single_nonaromatic_heterocycle": 45,
      "single_nonaromatic_carbocycle": 28,
      "multiple_unfused_rings": 384
    },
    "development": {
      "acyclic": 61,
      "macrocycle": 6,
      "spiro_or_bridged": 96,
      "fused_aromatic": 96,
      "fused_mixed_or_saturated": 96,
      "single_aromatic_ring": 17,
      "single_nonaromatic_heterocycle": 28,
      "single_nonaromatic_carbocycle": 13,
      "multiple_unfused_rings": 96
    },
    "validation": {
      "acyclic": 54,
      "macrocycle": 4,
      "spiro_or_bridged": 77,
      "fused_aromatic": 96,
      "fused_mixed_or_saturated": 96,
      "single_aromatic_ring": 3,
      "single_nonaromatic_heterocycle": 19,
      "single_nonaromatic_carbocycle": 1,
      "multiple_unfused_rings": 96
    }
  },
  "identity_overlap": 0,
  "scaffold_group_overlap": 0,
  "query_structure_used_for_prediction": false,
  "old_locked_panels_opened": false,
  "new_strict256_outcomes_used": false,
  "ranking_mrr_measured": false,
  "production_promoted": false,
  "gpu_used": false,
  "colab_tested": false,
  "calibration_scope": "Scaffold-separated class-capped pilot; not the unknown competition class prevalence or universal confidence.",
  "pandas_imported": false,
  "seconds": 47.41876891999999
}

Measured classification outcome
-------------------------------

{
  "status": "completed_ring_family_classification_pilot",
  "chosen_by_development": "spectral_histograms",
  "variants": {
    "metadata_shape": {
      "temperature_selected_on_development": 1.5,
      "development": {
        "accuracy": 0.2593320235756385,
        "top2_accuracy": 0.4636542239685658,
        "macro_f1_present_classes": 0.17685737910009044,
        "balanced_accuracy_present_classes": 0.22455935926283083,
        "log_loss": 1.8338404842342464,
        "brier_multiclass": 0.8169226556227676,
        "ece_5bins": 0.01421889352973935,
        "macro_ovr_auc_supported_classes": 0.738916116087485,
        "identities": 509,
        "per_class": {
          "0": {
            "support": 61,
            "precision": 0.3958333333333333,
            "recall": 0.3114754098360656
          },
          "1": {
            "support": 6,
            "precision": 0.0,
            "recall": 0.0
          },
          "2": {
            "support": 96,
            "precision": 0.2777777777777778,
            "recall": 0.2604166666666667
          },
          "3": {
            "support": 96,
            "precision": 0.3235294117647059,
            "recall": 0.34375
          },
          "4": {
            "support": 96,
            "precision": 0.22727272727272727,
            "recall": 0.10416666666666667
          },
          "5": {
            "support": 17,
            "precision": 0.10476190476190476,
            "recall": 0.6470588235294118
          },
          "6": {
            "support": 28,
            "precision": 0.0,
            "recall": 0.0
          },
          "7": {
            "support": 13,
            "precision": 0.0,
            "recall": 0.0
          },
          "8": {
            "support": 96,
            "precision": 0.288135593220339,
            "recall": 0.3541666666666667
          }
        }
      },
      "scaffold_validation": {
        "accuracy": 0.2645739910313901,
        "top2_accuracy": 0.5022421524663677,
        "macro_f1_present_classes": 0.17447562697768706,
        "balanced_accuracy_present_classes": 0.26650098872321093,
        "log_loss": 1.782639307202608,
        "brier_multiclass": 0.8047404598442638,
        "ece_5bins": 0.007225999797650318,
        "macro_ovr_auc_supported_classes": 0.6902092246831075,
        "identities": 446,
        "per_class": {
          "0": {
            "support": 54,
            "precision": 0.46511627906976744,
            "recall": 0.37037037037037035
          },
          "1": {
            "support": 4,
            "precision": 0.0,
            "recall": 0.0
          },
          "2": {
            "support": 77,
            "precision": 0.17857142857142858,
            "recall": 0.19480519480519481
          },
          "3": {
            "support": 96,
            "precision": 0.29,
            "recall": 0.3020833333333333
          },
          "4": {
            "support": 96,
            "precision": 0.3333333333333333,
            "recall": 0.1875
          },
          "5": {
            "support": 3,
            "precision": 0.03896103896103896,
            "recall": 1.0
          },
          "6": {
            "support": 19,
            "precision": 0.0,
            "recall": 0.0
          },
          "7": {
            "support": 1,
            "precision": 0.0,
            "recall": 0.0
          },
          "8": {
            "support": 96,
            "precision": 0.3793103448275862,
            "recall": 0.34375
          }
        }
      },
      "noise_validation": {
        "accuracy": 0.2645739910313901,
        "top2_accuracy": 0.5067264573991032,
        "macro_f1_present_classes": 0.17157270342453257,
        "balanced_accuracy_present_classes": 0.2647005772005772,
        "log_loss": 1.7810094314371023,
        "brier_multiclass": 0.8045000726310346,
        "ece_5bins": 0.018366737489360286,
        "macro_ovr_auc_supported_classes": 0.7074063837632918,
        "identities": 446,
        "per_class": {
          "0": {
            "support": 54,
            "precision": 0.4186046511627907,
            "recall": 0.3333333333333333
          },
          "1": {
            "support": 4,
            "precision": 0.0,
            "recall": 0.0
          },
          "2": {
            "support": 77,
            "precision": 0.1744186046511628,
            "recall": 0.19480519480519481
          },
          "3": {
            "support": 96,
            "precision": 0.27835051546391754,
            "recall": 0.28125
          },
          "4": {
            "support": 96,
            "precision": 0.32727272727272727,
            "recall": 0.1875
          },
          "5": {
            "support": 3,
            "precision": 0.043478260869565216,
            "recall": 1.0
          },
          "6": {
            "support": 19,
            "precision": 0.0,
            "recall": 0.0
          },
          "7": {
            "support": 1,
            "precision": 0.0,
            "recall": 0.0
          },
          "8": {
            "support": 96,
            "precision": 0.3894736842105263,
            "recall": 0.3854166666666667
          }
        }
      },
      "native_jvm_parity_max_error": 0.0
    },
    "spectral_histograms": {
      "temperature_selected_on_development": 1.5,
      "development": {
        "accuracy": 0.3300589390962672,
        "top2_accuracy": 0.5363457760314342,
        "macro_f1_present_classes": 0.22620776129960607,
        "balanced_accuracy_present_classes": 0.25739535340547876,
        "log_loss": 1.775407598822923,
        "brier_multiclass": 0.7929698294776052,
        "ece_5bins": 0.04248246335709511,
        "macro_ovr_auc_supported_classes": 0.7522361662892495,
        "identities": 509,
        "per_class": {
          "0": {
            "support": 61,
            "precision": 0.5454545454545454,
            "recall": 0.4918032786885246
          },
          "1": {
            "support": 6,
            "precision": 0.0,
            "recall": 0.0
          },
          "2": {
            "support": 96,
            "precision": 0.3711340206185567,
            "recall": 0.375
          },
          "3": {
            "support": 96,
            "precision": 0.3763440860215054,
            "recall": 0.3645833333333333
          },
          "4": {
            "support": 96,
            "precision": 0.27692307692307694,
            "recall": 0.1875
          },
          "5": {
            "support": 17,
            "precision": 0.10256410256410256,
            "recall": 0.47058823529411764
          },
          "6": {
            "support": 28,
            "precision": 0.0,
            "recall": 0.0
          },
          "7": {
            "support": 13,
            "precision": 0.0,
            "recall": 0.0
          },
          "8": {
            "support": 96,
            "precision": 0.3474576271186441,
            "recall": 0.4270833333333333
          }
        }
      },
      "scaffold_validation": {
        "accuracy": 0.3475336322869955,
        "top2_accuracy": 0.5582959641255605,
        "macro_f1_present_classes": 0.2605368890906665,
        "balanced_accuracy_present_classes": 0.34604644326866546,
        "log_loss": 1.7041087098026801,
        "brier_multiclass": 0.7739282517890375,
        "ece_5bins": 0.05851106659162844,
        "macro_ovr_auc_supported_classes": 0.7267977853274618,
        "identities": 446,
        "per_class": {
          "0": {
            "support": 54,
            "precision": 0.6304347826086957,
            "recall": 0.5370370370370371
          },
          "1": {
            "support": 4,
            "precision": 0.3333333333333333,
            "recall": 0.25
          },
          "2": {
            "support": 77,
            "precision": 0.3384615384615385,
            "recall": 0.2857142857142857
          },
          "3": {
            "support": 96,
            "precision": 0.38461538461538464,
            "recall": 0.3645833333333333
          },
          "4": {
            "support": 96,
            "precision": 0.4444444444444444,
            "recall": 0.2916666666666667
          },
          "5": {
            "support": 3,
            "precision": 0.045454545454545456,
            "recall": 1.0
          },
          "6": {
            "support": 19,
            "precision": 0.0,
            "recall": 0.0
          },
          "7": {
            "support": 1,
            "precision": 0.0,
            "recall": 0.0
          },
          "8": {
            "support": 96,
            "precision": 0.33035714285714285,
            "recall": 0.3854166666666667
          }
        }
      },
      "noise_validation": {
        "accuracy": 0.3542600896860987,
        "top2_accuracy": 0.5493273542600897,
        "macro_f1_present_classes": 0.23381159626574816,
        "balanced_accuracy_present_classes": 0.3235129068462401,
        "log_loss": 1.711275654515511,
        "brier_multiclass": 0.7766972071639907,
        "ece_5bins": 0.06486561267862084,
        "macro_ovr_auc_supported_classes": 0.7251830026997912,
        "identities": 446,
        "per_class": {
          "0": {
            "support": 54,
            "precision": 0.6382978723404256,
            "recall": 0.5555555555555556
          },
          "1": {
            "support": 4,
            "precision": 0.0,
            "recall": 0.0
          },
          "2": {
            "support": 77,
            "precision": 0.3230769230769231,
            "recall": 0.2727272727272727
          },
          "3": {
            "support": 96,
            "precision": 0.391304347826087,
            "recall": 0.375
          },
          "4": {
            "support": 96,
            "precision": 0.4696969696969697,
            "recall": 0.3229166666666667
          },
          "5": {
            "support": 3,
            "precision": 0.046875,
            "recall": 1.0
          },
          "6": {
            "support": 19,
            "precision": 0.0,
            "recall": 0.0
          },
          "7": {
            "support": 1,
            "precision": 0.0,
            "recall": 0.0
          },
          "8": {
            "support": 96,
            "precision": 0.33636363636363636,
            "recall": 0.3854166666666667
          }
        }
      },
      "native_jvm_parity_max_error": 0.0
    }
  },
  "class_prior_validation": {
    "accuracy": 0.21524663677130046,
    "top2_accuracy": 0.4304932735426009,
    "macro_f1_present_classes": 0.03936039360393604,
    "balanced_accuracy_present_classes": 0.1111111111111111,
    "log_loss": 1.9511544722470984,
    "brier_multiclass": 0.8480353709088132,
    "ece_5bins": 0.04829011503217001,
    "macro_ovr_auc_supported_classes": 0.5,
    "identities": 446,
    "per_class": {
      "0": {
        "support": 54,
        "precision": 0.0,
        "recall": 0.0
      },
      "1": {
        "support": 4,
        "precision": 0.0,
        "recall": 0.0
      },
      "2": {
        "support": 77,
        "precision": 0.0,
        "recall": 0.0
      },
      "3": {
        "support": 96,
        "precision": 0.21524663677130046,
        "recall": 1.0
      },
      "4": {
        "support": 96,
        "precision": 0.0,
        "recall": 0.0
      },
      "5": {
        "support": 3,
        "precision": 0.0,
        "recall": 0.0
      },
      "6": {
        "support": 19,
        "precision": 0.0,
        "recall": 0.0
      },
      "7": {
        "support": 1,
        "precision": 0.0,
        "recall": 0.0
      },
      "8": {
        "support": 96,
        "precision": 0.0,
        "recall": 0.0
      }
    }
  },
  "spectral_minus_metadata_validation_accuracy": 0.08295964125560538,
  "scaffold_cluster_bootstrap_ci95": [
    0.035162907268170424,
    0.12963778756730301
  ],
  "validation_scaffold_groups": 408,
  "parents": 3255,
  "role_family_counts": {
    "train": {
      "acyclic": 277,
      "macrocycle": 38,
      "spiro_or_bridged": 376,
      "fused_aromatic": 384,
      "fused_mixed_or_saturated": 384,
      "single_aromatic_ring": 384,
      "single_nonaromatic_heterocycle": 45,
      "single_nonaromatic_carbocycle": 28,
      "multiple_unfused_rings": 384
    },
    "development": {
      "acyclic": 61,
      "macrocycle": 6,
      "spiro_or_bridged": 96,
      "fused_aromatic": 96,
      "fused_mixed_or_saturated": 96,
      "single_aromatic_ring": 17,
      "single_nonaromatic_heterocycle": 28,
      "single_nonaromatic_carbocycle": 13,
      "multiple_unfused_rings": 96
    },
    "validation": {
      "acyclic": 54,
      "macrocycle": 4,
      "spiro_or_bridged": 77,
      "fused_aromatic": 96,
      "fused_mixed_or_saturated": 96,
      "single_aromatic_ring": 3,
      "single_nonaromatic_heterocycle": 19,
      "single_nonaromatic_carbocycle": 1,
      "multiple_unfused_rings": 96
    }
  },
  "identity_overlap": 0,
  "scaffold_group_overlap": 0,
  "query_structure_used_for_prediction": false,
  "old_locked_panels_opened": false,
  "new_strict256_outcomes_used": false,
  "ranking_mrr_measured": false,
  "production_promoted": false,
  "gpu_used": false,
  "colab_tested": false,
  "calibration_scope": "Scaffold-separated class-capped pilot; not the unknown competition class prevalence or universal confidence.",
  "pandas_imported": false,
  "seconds": 47.41876891999999
}

Extra measured data outcome
----------------------------

{
  "status": "curated_measured_ring_index",
  "source": "https://zenodo.org/api/records/21105617",
  "license": "CC BY4.0",
  "files": [
    {
      "file": "20250828_targetmol_hts_np_neg_ms2.json",
      "bytes": 20978224,
      "md5": "40319ec152c79dc1686eaf2deffa0dbf",
      "sha256": "e7cdce15abc933ff440fdb1390ccedc4597d19120b828b9add17ecef54753cfe"
    },
    {
      "file": "20250828_targetmol_hts_np_pos_ms2.json",
      "bytes": 22877120,
      "md5": "85ef1e2acfff3c4af019a0bacfddd65d",
      "sha256": "9c99714d6b73affe9ccdeca97d59c3212557e336c8560f9f7fb79c98d98d9008"
    }
  ],
  "schema": [
    {
      "file": "20250828_targetmol_hts_np_neg_ms2.json",
      "storage_format": "jsonl_in_json_extension",
      "root_type": "NoneType",
      "root_keys": [],
      "first_record_field_types": {
        "softwaresource": "str",
        "featurelist_feature_id": "str",
        "adduct": "str",
        "ms_level": "int",
        "scan_number": "list",
        "isolation_window": "float",
        "rt": "float",
        "source_scan_usi": "list",
        "lib_id": "int",
        "compound_name": "str",
        "exact_mass": "float",
        "raw_file_name": "str",
        "precursor_purity": "float",
        "dataset_id": "str",
        "polarity": "str",
        "ion_source": "str",
        "feature_id": "int",
        "formula": "str",
        "instrument_type": "str",
        "investigator": "str",
        "instrument": "str",
        "merge_type": "str",
        "precursor_mz": "float",
        "datacollector": "str",
        "inchikey": "str",
        "ims_type": "str",
        "collision_energy": "list",
        "feature_ms1_height": "float",
        "inchi": "str",
        "acquisition": "str",
        "fragmenation_method": "str",
        "charge": "int",
        "merged_across_n_samples": "int",
        "num_peaks": "int",
        "feature_full_id": "str",
        "quality_explained_intensity": "float",
        "quality_explained_signals": "float",
        "smiles": "str",
        "usi": "str",
        "description": "str",
        "quality_chimeric": "str",
        "peaks": "list"
      },
      "source_records": 8331
    },
    {
      "file": "20250828_targetmol_hts_np_pos_ms2.json",
      "storage_format": "jsonl_in_json_extension",
      "root_type": "NoneType",
      "root_keys": [],
      "first_record_field_types": {
        "softwaresource": "str",
        "featurelist_feature_id": "str",
        "adduct": "str",
        "ms_level": "int",
        "scan_number": "list",
        "isolation_window": "float",
        "rt": "float",
        "source_scan_usi": "list",
        "lib_id": "int",
        "compound_name": "str",
        "exact_mass": "float",
        "raw_file_name": "str",
        "precursor_purity": "float",
        "dataset_id": "str",
        "polarity": "str",
        "ion_source": "str",
        "feature_id": "int",
        "formula": "str",
        "instrument_type": "str",
        "investigator": "str",
        "instrument": "str",
        "merge_type": "str",
        "precursor_mz": "float",
        "datacollector": "str",
        "inchikey": "str",
        "ims_type": "str",
        "collision_energy": "list",
        "feature_ms1_height": "int",
        "inchi": "str",
        "acquisition": "str",
        "fragmenation_method": "str",
        "charge": "int",
        "merged_across_n_samples": "int",
        "num_peaks": "int",
        "feature_full_id": "str",
        "quality_explained_intensity": "float",
        "quality_explained_signals": "float",
        "smiles": "str",
        "usi": "str",
        "description": "str",
        "quality_chimeric": "str",
        "peaks": "list"
      },
      "source_records": 8403
    }
  ],
  "accepted_spectra": 16734,
  "accepted_metric_identities": 1420,
  "skipped": {},
  "families": {
    "fused_aromatic": {
      "spectra": 6442,
      "identities": 523
    },
    "fused_mixed_or_saturated": {
      "spectra": 3297,
      "identities": 258
    },
    "acyclic": {
      "spectra": 531,
      "identities": 68
    },
    "single_nonaromatic_heterocycle": {
      "spectra": 189,
      "identities": 23
    },
    "macrocycle": {
      "spectra": 392,
      "identities": 32
    },
    "multiple_unfused_rings": {
      "spectra": 2875,
      "identities": 220
    },
    "single_nonaromatic_carbocycle": {
      "spectra": 103,
      "identities": 15
    },
    "spiro_or_bridged": {
      "spectra": 2202,
      "identities": 185
    },
    "single_aromatic_ring": {
      "spectra": 703,
      "identities": 96
    }
  },
  "roles": {
    "outside_pilot_requires_split_review": {
      "spectra": 15418,
      "identities": 1293
    },
    "held_out_pilot_identity": {
      "spectra": 21,
      "identities": 1
    },
    "held_out_pilot_scaffold": {
      "spectra": 1026,
      "identities": 101
    },
    "extra_acquisition_training_identity": {
      "spectra": 269,
      "identities": 25
    }
  },
  "new_identity_training_allowed": false,
  "models_fitted": false,
  "classification_or_identification_gain_measured": false,
  "heldout_acquisitions_excluded_from_eligible_training_file": true,
  "source_structures_are_labels_for_training_or_curation_only": true,
  "foundation_pretraining_overlap": "Unresolved; FIORA uses MSnLib, so this source is not treated as independent validation",
  "pandas_imported": false,
  "seconds": 111.17498637400001
}

Identification development outcome
-----------------------------------

{
  "status": "completed_ring_routing_development_ablation",
  "cohorts": {
    "external332": {
      "baseline": {
        "mrr25": 0.283400790140248,
        "top1": 0.21686746987951808,
        "top25": 0.4066265060240964,
        "molecules": 332
      },
      "variants": {
        "raw_w0.25_protect0": {
          "mrr25": 0.28341513322688017,
          "top1": 0.21686746987951808,
          "top25": 0.4066265060240964,
          "molecules": 332,
          "mrr_delta": 1.4343086632243249e-05,
          "exploratory_ci95": [
            0.0,
            4.302925989672975e-05
          ],
          "placebo_mrr25": 0.283400790140248,
          "top1_losses_net": 0
        },
        "raw_w0.25_protect1": {
          "mrr25": 0.28341513322688017,
          "top1": 0.21686746987951808,
          "top25": 0.4066265060240964,
          "molecules": 332,
          "mrr_delta": 1.4343086632243249e-05,
          "exploratory_ci95": [
            0.0,
            4.302925989672975e-05
          ],
          "placebo_mrr25": 0.283400790140248,
          "top1_losses_net": 0
        },
        "raw_w0.5_protect0": {
          "mrr25": 0.28343771355819547,
          "top1": 0.21686746987951808,
          "top25": 0.4066265060240964,
          "molecules": 332,
          "mrr_delta": 3.692341794751436e-05,
          "exploratory_ci95": [
            -1.3039169665675665e-05,
            0.00011705162307571953
          ],
          "placebo_mrr25": 0.283400790140248,
          "top1_losses_net": 0
        },
        "raw_w0.5_protect1": {
          "mrr25": 0.28343771355819547,
          "top1": 0.21686746987951808,
          "top25": 0.4066265060240964,
          "molecules": 332,
          "mrr_delta": 3.692341794751436e-05,
          "exploratory_ci95": [
            -1.3039169665675665e-05,
            0.00011705162307571953
          ],
          "placebo_mrr25": 0.283400790140248,
          "top1_losses_net": 0
        },
        "prior_corrected_w0.25_protect0": {
          "mrr25": 0.28341513322688017,
          "top1": 0.21686746987951808,
          "top25": 0.4066265060240964,
          "molecules": 332,
          "mrr_delta": 1.4343086632243249e-05,
          "exploratory_ci95": [
            0.0,
            4.302925989672975e-05
          ],
          "placebo_mrr25": 0.283400790140248,
          "top1_losses_net": 0
        },
        "prior_corrected_w0.25_protect1": {
          "mrr25": 0.28341513322688017,
          "top1": 0.21686746987951808,
          "top25": 0.4066265060240964,
          "molecules": 332,
          "mrr_delta": 1.4343086632243249e-05,
          "exploratory_ci95": [
            0.0,
            4.302925989672975e-05
          ],
          "placebo_mrr25": 0.283400790140248,
          "top1_losses_net": 0
        },
        "prior_corrected_w0.5_protect0": {
          "mrr25": 0.2834442331430283,
          "top1": 0.21686746987951808,
          "top25": 0.4066265060240964,
          "molecules": 332,
          "mrr_delta": 4.344300278035219e-05,
          "exploratory_ci95": [
            0.0,
            0.00011792361754711208
          ],
          "placebo_mrr25": 0.283400790140248,
          "top1_losses_net": 0
        },
        "prior_corrected_w0.5_protect1": {
          "mrr25": 0.2834442331430283,
          "top1": 0.21686746987951808,
          "top25": 0.4066265060240964,
          "molecules": 332,
          "mrr_delta": 4.344300278035219e-05,
          "exploratory_ci95": [
            0.0,
            0.00011792361754711208
          ],
          "placebo_mrr25": 0.283400790140248,
          "top1_losses_net": 0
        }
      }
    },
    "consumed128": {
      "baseline": {
        "mrr25": 0.6781711647727273,
        "top1": 0.5625,
        "top25": 0.9609375,
        "molecules": 128
      },
      "variants": {
        "raw_w0.25_protect0": {
          "mrr25": 0.6781711647727273,
          "top1": 0.5625,
          "top25": 0.9609375,
          "molecules": 128,
          "mrr_delta": 0.0,
          "exploratory_ci95": [
            0.0,
            0.0
          ],
          "placebo_mrr25": 0.6781711647727272,
          "top1_losses_net": 0
        },
        "raw_w0.25_protect1": {
          "mrr25": 0.6781711647727273,
          "top1": 0.5625,
          "top25": 0.9609375,
          "molecules": 128,
          "mrr_delta": 0.0,
          "exploratory_ci95": [
            0.0,
            0.0
          ],
          "placebo_mrr25": 0.6781711647727272,
          "top1_losses_net": 0
        },
        "raw_w0.5_protect0": {
          "mrr25": 0.6781542545995671,
          "top1": 0.5625,
          "top25": 0.9609375,
          "molecules": 128,
          "mrr_delta": -1.691017316017313e-05,
          "exploratory_ci95": [
            -5.073051948051939e-05,
            0.0
          ],
          "placebo_mrr25": 0.678154254599567,
          "top1_losses_net": 0
        },
        "raw_w0.5_protect1": {
          "mrr25": 0.6781542545995671,
          "top1": 0.5625,
          "top25": 0.9609375,
          "molecules": 128,
          "mrr_delta": -1.691017316017313e-05,
          "exploratory_ci95": [
            -5.073051948051939e-05,
            0.0
          ],
          "placebo_mrr25": 0.678154254599567,
          "top1_losses_net": 0
        },
        "prior_corrected_w0.25_protect0": {
          "mrr25": 0.6781711647727273,
          "top1": 0.5625,
          "top25": 0.9609375,
          "molecules": 128,
          "mrr_delta": 0.0,
          "exploratory_ci95": [
            0.0,
            0.0
          ],
          "placebo_mrr25": 0.6781711647727272,
          "top1_losses_net": 0
        },
        "prior_corrected_w0.25_protect1": {
          "mrr25": 0.6781711647727273,
          "top1": 0.5625,
          "top25": 0.9609375,
          "molecules": 128,
          "mrr_delta": 0.0,
          "exploratory_ci95": [
            0.0,
            0.0
          ],
          "placebo_mrr25": 0.6781711647727272,
          "top1_losses_net": 0
        },
        "prior_corrected_w0.5_protect0": {
          "mrr25": 0.6781542545995671,
          "top1": 0.5625,
          "top25": 0.9609375,
          "molecules": 128,
          "mrr_delta": -1.691017316017313e-05,
          "exploratory_ci95": [
            -5.073051948051939e-05,
            0.0
          ],
          "placebo_mrr25": 0.6781049332611833,
          "top1_losses_net": 0
        },
        "prior_corrected_w0.5_protect1": {
          "mrr25": 0.6781542545995671,
          "top1": 0.5625,
          "top25": 0.9609375,
          "molecules": 128,
          "mrr_delta": -1.691017316017313e-05,
          "exploratory_ci95": [
            -5.073051948051939e-05,
            0.0
          ],
          "placebo_mrr25": 0.6781049332611833,
          "top1_losses_net": 0
        }
      }
    }
  },
  "chosen": null,
  "supported_positive_queries": 390,
  "training_identity_overlap": 0,
  "independent_metric_spot_checks": 32,
  "class_ties_use_average_rank": true,
  "query_true_family_used": false,
  "new_strict256_inputs_mounted": false,
  "model_or_expert_fitted_on_evaluation": false,
  "production_promoted": false,
  "scope": "8 fixed soft consistency variants plus paired family-probability placebos on460 consumed development identities. Not new confirmation or trained per-family ranking experts.",
  "pandas_imported": false,
  "seconds": 764.7063984260001
}
