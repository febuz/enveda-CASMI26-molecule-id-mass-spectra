# 11. Case analyses and the Antigravity improvement points

## 11.1 Purpose and measurement status

On 8 December, cases from the R3DEV review set were worked through step by step, as a check on the ranking and as a source of improvement points. In human-review notebooks, Antigravity proposed twenty improvement points, starting from C1-04 and four other detail cases: C1-03, C2-02, C3-06 and C3-12. Codex produced rank diagnoses of those four cases and of 30 additional cases, split by taxonomic category. This chapter records which of these points are measured, which are diagnosis only and which are still design. The reference rank is an evaluation field: the position of the labelled metric identity after a given stage, recorded per case, pool version, stage, model SHA, identity policy and run. The label is never an input to a ranking decision. A rank above 25 is kept, but counts as RR25 = 0.

Claim C23. Of the twenty Antigravity points, on 8 December only the library margin against T2 and expansion candidates (point 5) has been measured as a rank gain. The frozen C104 rank swap, trained on R3TRAIN, raises MRR@25 on the 750 R3DEV views from 0.5068 to 0.5283 and top-1 from 0.4067 to 0.44. These are 25 new correct leaders without a loss; the paired 95% interval of the difference runs from 0.0126 to 0.0321. Point 14 and the spec weighting N1 were tested under preregistration and are not recommended. The other points are design, diagnosis or infrastructure without a measured rank gain.

## 11.2 Five cases step by step

The five-case PDF follows C1-04, C1-10, C1-01, C2-08 and C3-04 from training spectrum to SMILES. For each case it describes the measurement context, the neutral mass and the search window, the candidate route and the sources, the E5 decomposition, the BIO replay to E0, the C104 swap and the features per stage. Every calculation cell checks itself against the stored scores; the BIO replay reproduces the stored E0 exactly in all five cases. Codex later extended the PDF with the Antigravity status and the mass diagnostic from 11.6.

| Case | Cause | Consequence |
| --- | --- | --- |
| C1-04 (class 1, E0 rank 2) | the generated isomer k500 (expansion and T2, no library match) ranks above the truth k350, the only direct match (dmax 0.557); both have formula C52H80O24 and therefore the same ppm error | C104 swap: rank 1 |
| C1-10 (class 1, E0 rank 1) | direct library match (dmax 0.997) | stays at rank 1 |
| C1-01 (class 1, not in the pool) | three of the four acquisitions have a nominal QQ precursor; the median mass deviates by −220.397 ppm | mass diagnostic −0.101 ppm; rank not remeasured |
| C2-08 (class 2, E0 rank 2) | four of the five rankers choose the truth; pop_e1 (9.00 against 13.85) gives the isomer the lead | damping not recommended (11.5) |
| C3-04 (class 3, E0 rank 7) | TG positional isomers with equal spectral evidence; the COCONUT flag of the class-3 truth is set to 0 by design | spec weighting not recommended (11.5) |

Two details recur in the points below. In C1-04 the entropy feature emax is 0, because entropy is computed only for the 32 best library rows per acquisition (ENT_ROWS = 32). The channel itself works: C1-10 reaches emax 1.0. In C3-04 both DAG ions for an sn-2 intensity rule are present, with a ratio of 2.3 on the orbitrap and 1.1 on the ion trap. That rule has not been built.

## 11.3 Additional cases from Codex and Antigravity

Codex produced rank diagnoses of the four other cases from the Antigravity proposal. The ranks for mass, E5, E0 and E1U come from the historical case receipt. Newly computed are the E5 terms per expert, the BIO term, the library witnesses and the C104 decision.

| Case | Rank mass / E5 / E0 / E1U / C104 | Cause |
| --- | --- | --- |
| C1-03 (class 1, fungus) | 15 / 1 / 1 / 1 / 1 | direct MoNA match with cosine 0.980, well above the limit of 0.70 |
| C2-02 (class 2, bacterium) | 40 / 1 / 1 / 1 / 1 | no direct match; structure features, fingerprint and fragment agreement decide |
| C3-06 (class 3, undetermined) | absent at every stage | three QQ acquisitions at 231.000000 m/z (−426.853 ppm) shift the search window away from the truth; a rounding window raises the number of candidates from 15 to 954 |
| C3-12 (class 3, plant) | 152 / 3 / 2 / 2 / 2 | BIO lifts the truth from 3 to 2; the pluskal match (cosine 0.662) belongs to k526 |

Codex also produced 30 rank diagnoses for classes 2 and 3: per class five cases with only a fungus annotation, five with only a plant annotation and five without an unambiguous annotation. Selection took place before ranks were read, deterministically on a hash of the key, with priority for views that have historical rank receipts. Beforehand, 58 views (29 keys) were excluded whose source structure and benchmark key do not agree under the pinned metric; they are recorded, but not repaired. The taxonomy is a catalogue annotation and does not prove which organism was actually measured.

| Class and category | N | Pool recall | Top-1 | Top-25 | MRR@25 |
| --- | --- | --- | --- | --- | --- |
| 2, fungus | 5 | 1.00 | 0.80 | 1.00 | 0.9000 |
| 2, plant | 5 | 0.80 | 0.40 | 0.80 | 0.5400 |
| 2, unclear | 5 | 1.00 | 0.80 | 1.00 | 0.8667 |
| 3, fungus | 5 | 1.00 | 0.00 | 0.80 | 0.3067 |
| 3, plant | 5 | 1.00 | 0.00 | 0.60 | 0.0976 |
| 3, unclear | 5 | 1.00 | 0.20 | 1.00 | 0.3579 |

With five cases per cell these are descriptive historical E0 values, not an estimate of the competition distribution. Class 3 with a plant annotation scores lowest: the truth is in all five pools, but reaches the top 25 in three of the five and never rank 1.

Antigravity worked through the cases in three human-review notebooks (v2, v3 and v4) and a report on twenty cases. All three notebooks contain the same 45 review cases. v2 adds an analysis of C1-04 with ten fixes, v3 the twenty points on the five detail cases and v4 twenty further points (#21–#40). The report follows those five cases plus fifteen cases that are not at rank 1 at E0 and E1U or fall outside the pool. No selection rule for those fifteen is recorded; five other cases that meet the same criterion (C1-14, C2-15, C3-03, C3-07 and C3-13) are missing. For each case the report gives an inverse peel and the commentary of a local Qwen model, but the V4 rules do not depend on that commentary.

The notebooks and the report use labels as input: the true rank, the features of the truth, labelled mass residuals and whether the truth is in the pool. Their V3 and V4 values are therefore counterfactual, as the report itself states, and not a model measurement. Moreover, the matrix cells of v3 and v4 have no stored output. This chapter does not adopt those values. In Codex's rank diagnoses and in the test of 11.5 the label serves only to read off a rank.

## 11.4 The twenty Antigravity points

The table takes the measurement status per point from Codex's updated five-case PDF. Measured here means a preregistered comparison on R3DEV with a frozen model. The V3 and V4 values from 11.3 therefore do not count as a measurement.

| Point and proposal | Status on 8 December |
| --- | --- |
| 1. float64 mass | New mass diagnostic computed on node2; the candidate mass table has not been rebuilt. |
| 2. Precision-weighted mass | New diagnostic from the measured precursor, adduct and instrument; the sigmas are declared priors, not learned. |
| 3. Physical tie-break | Design without a measured rank gain; isomers with the same formula have the same exact mass. |
| 4. Restore real entropy | Not measured; 0.5 times dmax is not entropy and is not used as a repair. |
| 5. Margin between T2 and library | Measured C104 swap: C1-04 from rank 2 to 1, frozen model 87e7d0fa. Another proposed guard is not proven. |
| 6. Fragments per adduct and CE | Features and design available; new calibration and gain not measured. |
| 7. Separate polarity features | Research route; no new finalist measurement for these five cases. |
| 8. E1U lock at ranks 1 and 2 | Not recommended in general: it can lock C2-08 and C3-04 onto a wrong leader. |
| 9. BIO times unconfirmed T2 | New weight choice not validated; do not use a label-driven bonus. |
| 10. SHA read-back and replica | Infrastructure without an MRR gain; the update has its own hash and read-back receipt. |
| 11. Second window for QQ | QQ precursors detected in C1-01; a complete new candidate generation has not been run. |
| 12. Outliers per acquisition | C1-01: three nominal QQ measurements excluded against the accurate QFT anchor; diagnosis, no measured pool recovery. |
| 13. Nuanced dmax lock | The existing C104 policy uses 0.70; the proposed 0.80 to 0.85 is a different, unvalidated policy. |
| 14. Pop damping per isomer group | Rejected for the current freeze: every tested λ lowers the class mean on R3TRAIN. |
| 15. Wider preparation cutoff | Design; C1-01 is already missing from the raw panel, so this does not fix its mass filter. |
| 16. RDA, region and sn-2 features | Candidate diagnostics; no trained or validated rank improvement yet. |
| 17. Stronger logP and TPSA prior | The features exist; a stronger weight choice has not been validated. |
| 18. Keep raw UltraMS channels | Needed for future runs; it does not recover historically missing channels. |
| 19. Reweighting the top 50 to 100 | No complete T4 measurement of runtime and score for the new bundle yet. |
| 20. Adaptive analogue weighting | Design; calibration and class effect not yet measured. |

## 11.5 Preregistered test of point 14 and N1

Claim C24. Targeted damping of the documentation prior pop_e1 within isomer groups (point 14) and a heavier weight for the spec models in views without a library match (N1) do not improve the ranking. The test was registered before the first number, chose its parameters on R3TRAIN and read R3DEV once.

The Kaggle CPU kernel recomputes E5 from the stored z-scores and applies the BIO replay exactly. V0 reproduces the stored E5 and E0; the largest difference is 8.9e-16. A grid point counted only if no class fell more than 0.005 below V0.

| Variant on R3TRAIN (A and B as difference from V0) | Class 1 | Class 2 | Class 3 | Class mean |
| --- | --- | --- | --- | --- |
| V0 | 0.7851 | 0.6611 | 0.3429 | 0.5964 |
| A: damping within isomer groups, λ from 0.75 to 0 | +0.0018 to −0.0259 | −0.0024 to −0.0496 | −0.0114 to −0.0690 | 0.5923 to 0.5482 |
| B: spec weighting without a library match, α from 0.25 to 1 | −0.0060 to −0.0345 | −0.0163 to −0.1060 | +0.0174 to +0.0618 | 0.5947 to 0.5701 |

No grid point qualified, so only V0 was read on R3DEV: 0.7323, 0.5973 and 0.3036 for classes 1, 2 and 3, mean 0.5444. Descriptively, too, no grid point reaches V0 + 0.005 on R3DEV or FRESHDEV. Within isomer groups the prior therefore carries signal; C2-08 is a minority case. The gain of B in class 3 comes partly from the harness choice HX-00b, which sets the COCONUT flag of a class-3 truth to 0.

```python
def e5_variant(x, lam=None, alpha=None):
    # exact shift on the stored _e5, so V0 is bit-identical to the stored input of add_m1
    s = x['_e5'].copy()
    if lam is not None:
        s = s + .15 * (iso_pop(x, lam) - x['pop_e1'])
    if alpha is not None and x['grp_dmax_max'][0] < .5:
        s = s + sum((alpha * (WS[k] - W0[k])) * x['_z' + k] for k in W0)
    return s
```

[Test code](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/677a8add835683f18c4489bcec95d0a5410a840c/experiments/pop_coconut_20261208/build_kernel.py#L134-L141) · [Preregistration](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/677a8add835683f18c4489bcec95d0a5410a840c/experiments/pop_coconut_20261208/PREREG.md) · [Result](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/677a8add835683f18c4489bcec95d0a5410a840c/experiments/pop_coconut_20261208/RESULT.md) · [Result as JSON](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/677a8add835683f18c4489bcec95d0a5410a840c/experiments/pop_coconut_20261208/result_v1.json) · [C104 measurement](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/c6fc74a0d103949ed0022dac89676ff4d6b595a9/experiments/c104_context_ranking_20261208/ranking_report.json) · [Status per point](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/84d2373ecddb511dd953ff87f746fb326231659c/experiments/five_case_antigravity_update_20261208/build_update.py#L58-L79)

## 11.6 Label-free mass diagnostic

Claim C25. The new mass diagnostic restores only window compatibility for C1-01: the deviation of the mass estimate falls from −220.397 ppm to −0.101 ppm. Candidate generation and ranking were not rerun; a new pool recall or rank follows only after those steps.

Codex ran the diagnostic on the node2 CPU, with only the measured precursor m/z, adduct, instrument and source row; the input contains no labels, SMILES or theoretical masses. Each instrument family has a declared precision prior: 1.5 ppm for FT, 6 for QTOF, 5 for timsTOF, 250 for QQ and ion trap and 10 for unknown. The variance is propagated from ion to neutral mass, and a weighted median within 50 ppm serves as the anchor. In C1-01 this drops the three QQ measurements with an integer m/z against the one accurate FT measurement. For C1-04 the deviation falls from −0.391 to −0.025 ppm, but k350 and k500 share the same formula, so their order does not change. C3-06 shows the same QQ pattern as C1-01 (11.3). [Mass diagnostic](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/84d2373ecddb511dd953ff87f746fb326231659c/experiments/five_case_antigravity_update_20261208/mass_diagnostic.py) · [Mass receipt](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/84d2373ecddb511dd953ff87f746fb326231659c/experiments/five_case_antigravity_update_20261208/mass_receipt.json)

## 11.7 Twenty proposals for cases like C1-01

Cases like C1-01 and C3-06 first need candidate coverage and only then a better ranking. Codex worked out twenty research proposals for this (R01–R20). They are proposals, not an implemented or measured gain. Priority P0 restores candidate coverage first, P1 belongs to the next model cycle and P2 is generation research. Chemical class, producer organism and benchmark class 1/2/3 remain separate predictions. The truth of C1-01 is a drug; R18 prevents such a structure from dropping out only because a natural origin is missing.

| Proposal | Goal | Priority and metric |
| --- | --- | --- |
| R01 Detect nominal precursors | Recognise that a QQ value such as 247.0000 is not an accurate mass measurement | P0; recall of coarsely measured queries |
| R02 Model mass uncertainty | Use coarse measurements as a probability interval rather than an exact point | P0; pool recall against candidate volume |
| R03 Robust precision weighting | Let the accurate QFT measurement weigh according to its precision | P0; mass MAE and pool recall |
| R04 Recognise correlated scans | Do not count repeated scans as independent evidence | P0; recall after correcting for replicates |
| R05 Candidate windows per acquisition | Unite candidates from separate acquisitions, with the provenance of each route | P0; union recall and selection recall separately |
| R06 Adduct and isotope hypotheses | Test alternative ion assignments when measurements conflict | P1; correct adduct or isotope in the top-k |
| R07 Learn instrument calibration | Estimate mass bias and spread on training folds only | P1; out-of-fold mass error and recall difference |
| R08 Fragment-first search | Open a second library route when the precursor filter is unreliable | P0; recovery recall and false-match rate |
| R09 Predict formula and adduct jointly | Rank several hypotheses with an own scorer modelled on [MIST-CF](https://doi.org/10.1021/acs.jcim.3c01082) | P1; formula in top-1 and top-k, pool recall |
| R10 Use isotope evidence | Test formulas against the MS1 envelope, as in [SIRIUS](https://v6.docs.sirius-ms.io/methods-background/) | P1; formula recall with and without MS1 |
| R11 Fragment formulas and neutral losses | Use element conservation to down-weight impossible structures | P1; gain in the top-25 and false exclusion |
| R12 Predict chemical classes hierarchically | Recognise classes such as amines and sulfones with uncertainty, as in [CANOPUS](https://www.nature.com/articles/s41587-020-0740-8) | P1; macro-AUPRC and calibration per class |
| R13 Fingerprint-guided retrieval | Search within several plausible formulas for predicted substructures | P1; recall@100 and the final top-25 |
| R14 Local graph edits | Modify analogues in a controlled way under mass, element and valence constraints | P2; new correct structures per compute second |
| R15 Formula-guided SMILES generation | An own decoder modelled on [MSNovelist](https://www.nature.com/articles/s41592-022-01486-3) | P2; validity, formula consistency and generation recall |
| R16 Formula-guided graph diffusion | A generator modelled on [DiffMS](https://arxiv.org/abs/2502.09571), compared at the same compute budget | P2; generation recall per GPU second |
| R17 Forward MS/MS check | Test generated structures with a fragmentation predictor modelled on [ICEBERG](https://doi.org/10.1021/acs.analchem.3c04654) | P2; gain in the top-25 and in MRR at a fixed candidate budget |
| R18 Train better on non-natural products | Include drugs and synthetic compounds; a missing BIO annotation is no reason for exclusion | P1; MRR per source and domain group |
| R19 Train on realistic measurement errors | Simulate QQ rounding, adduct errors, mass drift and scan repeats on separated training identities | P1; recovery on perturbation cohorts frozen in advance |
| R20 Uncertainty-driven recovery cascade | Deploy extra windows, a formula search or generation within the time budget | P1; recall and MRR per time budget |

## 11.8 Antigravity finalists and next steps

Antigravity built two finalists from one shared code base: Finalist-1-Safe-060 with only host-permitted sources and an own neural ensemble, and Finalist-2-RiskOn-RC9-10 with external checkpoints and vt0 in addition. At the time of this case review, neither had a leaderboard score. For the later official results, see the final chapter. The first Kaggle run of Finalist-1 (v1) stopped after 218 s in stage 3: an unused top-level import of shadow_prune_cascade loaded pandas via catboost, and the ZeroPandas guard blocked it. Stages 0 through 2 succeeded. Finalist-2 had yet to start on Kaggle at that time.

Antigravity's local v2 loads that module only in stage 8, and only when that stage has weight. It also adds the L2_tims stage 8b, a timsTOF drift correction and a consensus of cross-library and inverse peel. According to Antigravity, the drift correction lowers the m/z RMSE of hits on FRESHDEV by 22.5 %; this has not been verified here. A preliminary review of the local notebooks, rebuilt on 8 December at 21:46 UTC, found no label use, no 0.5·dmax as entropy, no pop damping and no N1. The measured C104 ranker was not yet included: the notebooks use a hand-set, unmeasured guard.

Next: Codex announced that it will replay the 45 review cases with the frozen C104 ranker, without labels at inference, and deliver the import fix and the adapter for the twenty points. Only measured improvements go into the finalists; point 14 and N1 stay out. For the candidate coverage of C1-01 and C3-06, R01–R05 and R08 are the first step.
