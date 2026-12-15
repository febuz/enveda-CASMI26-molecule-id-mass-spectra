# 12. Current evidence from Safe, RiskOn and molecular categories

## 12.1 Official scores and reproducible comparisons

Claim C26. The authenticated Kaggle readback on 10 December 2026 separates the independent Safe and RiskOn recipes from Track B, which reproduces a credited public pipeline. The selected rows below are complete submissions. The score is public MRR@25. A numerical difference between bundled recipes does not isolate a component.

| Recipe | Submission | Public MRR@25 |
| --- | --- | --- |
| V39cb-Safe-PopW | 59636882 | 0.385 |
| Finalist-1-Safe-060 | 59573514 | 0.382 |
| Finalist-2-RiskOn-RC9-10 | 59576145 | 0.377 |
| Finalist-1-Safe-L2Lead | 59597225 | 0.179 |
| TB-base-kozykappa-repro | 59513297 | 0.527 |
| TB-531-sanpier-repro | 59537462 | 0.531 |
| TB-531-fix-extlib | 59546601 | 0.531 |

### 12.1b Private readback after the deadline (added 15 December 2026)

Claim C30. The competition closed on 14 December 2026 at 23:59 UTC. The authenticated readback of 15 December adds a private score beside every public one. The public table above is unchanged and remains the position of 10 December.

| Recipe | Submission | Public | Private | Private − public |
| --- | --- | ---: | ---: | ---: |
| V39cb-Safe-PopW | 59636882 | 0.385 | 0.327 | −0.058 |
| Finalist-1-Safe-060 | 59573514 | 0.382 | 0.330 | −0.052 |
| Finalist-2-RiskOn-RC9-10 | 59576145 | 0.377 | 0.331 | −0.046 |
| Finalist-1-Safe-L2Lead | 59597225 | 0.179 | 0.175 | −0.004 |
| TB-base-kozykappa-repro | 59513297 | 0.527 | 0.362 | −0.165 |
| TB-531-sanpier-repro | 59537462 | 0.531 | 0.364 | −0.167 |
| TB-531-fix-extlib | 59546601 | 0.531 | 0.364 | −0.167 |
| dj_slag v5 SAFE | 59882412 | 0.379 | 0.332 | −0.047 |
| dj_slag v5 RiskOn v2 (counted) | 59882417 | 0.381 | 0.340 | −0.041 |
| dj_slag CAS9-2.5M JEV PyCaret | 59886751 | 0.377 | 0.329 | −0.048 |

Two pairs change places. Safe-060 trailed Safe-PopW by 0.003 in public and leads it by 0.003 in private. Safe-PopW and RiskOn-RC9-10 also reverse: Safe led by 0.008 in public and trails by 0.004 in private. The lead of Track B over Safe-PopW shrank from 0.146 to 0.037. The two v5 submissions kept their order. Safe-L2Lead stays last in private as well, so the L2 failure in 12.2 is not an artefact of the public split. These differences establish no cause; without paired per-molecule outcomes their uncertainty cannot be determined.

**Conversion for lines without an official score.** Across the five lines where both set V and the private score are known, private $= 0.691 \cdot V - 0.047$ with $r = 0.944$; converted values differ from measured ones by 0.002 to 0.003. The same conversion from the public score does not work: within our own line $r = -0.36$. Public therefore does not predict private there, while set V does. Converted figures are marked as such and are never presented as official scores.

## 12.2 Why the L2 forecast failed

Claim C27. The measured Safe-L2Lead change from 0.382 to 0.179 is a loss of 0.203 MRR on the public split. The comparison changed the rank-1 leader to L2. A very high replacement threshold preserved that designated leader, so the gate protected the weaker ordering. The originally reported development estimate of about 0.49 used a reference and distractor distribution unlike production. The old calculation treated 0.120 from the LockOnly probe as a query fraction. It is an aggregate reciprocal-rank contribution. The probe alone does not establish how many queries are locked or the conditional ranking quality outside the lock.

A paired replay on 596 R3DEV views from 239 unique identities scored the same candidate keys. E5 alone gave 0.44523, L2 alone 0.14710, and E5 at rank 1 with L2 ordering the remaining ranks gave 0.39193. L2 gained 13 correct first places and lost 174 relative to E5. This is a fixed-pool comparison of rankings. The folds used for checkpoint selection and the absence of a representative timsTOF confirmation cohort limit transfer. Removing a weak weighted vote from an existing ensemble is a different intervention from handing it control of rank 1. The NoL2 replay addresses the former and its downstream use, while this replay addresses replacement.

## 12.3 Candidate loss, rank loss and the data each needs

Claim C28. Compare a frozen baseline and a variant with a common identity and feature contract. Record survival of the reference after neutral-mass conversion, raw candidate union, preselection, scorer merge, distinct metric keys and the submitted top-25. If an ion-form mismatch or an early cap removes a known catalogue structure, repair the retrieval or filter before retraining. Preserve full isomeric structures with separate evidence and deduplicate by the competition key at export. Log absent features by scorer and query. A connectivity-level score can support a connectivity group without resolving the stereoisomer inside it.

The missing data depend on the failing boundary. When inventory lookup proves absence before filtering, external structural coverage or independently verified generated structures are needed. When the reference survives but ranks poorly, prioritize instrument-matched standards with adduct, polarity, collision-energy and batch metadata. Draw negatives from the same real candidate pool, particularly mass-matched or formula-matched isomers, and match source or popularity strata so the ranker cannot use a catalogue shortcut. Fit mass calibration on training or calibrant identities only, then test on distinct acquisitions and batches. For ambiguous stereo assignments, retain uncertainty and use independent stereochemical evidence where available.

## 12.4 What the 500-case ledger establishes

Claim C29. The existing ledger covers 500 distinct metric keys, with 262 R3DEV and 238 R3TRAIN cases. It contains 125, 175 and 200 cases in classes 1, 2 and 3, respectively, and 1,658 candidate witness rows. It includes zero protected-holdout cases. It provides reference and source records for paired error diagnosis. To estimate generalization, regenerate the candidate route under the actual production settings, keep R3TRAIN results out of the DEV aggregate and score learned components out of fold on R3TRAIN with identity-grouped exclusion. Report first-loss counts, conditional rank quality, per-class MRR@25 and identity-level paired intervals. The ledger predates a new full Safe/RiskOn run on these cases.

## 12.5 What the category study measures

Claim C30. G27 is an ordered rule assignment from a known structure. S27 is an evaluation stratification with 9 domains crossed with the 3 CASMI classes. The structural hierarchy has 27 roots and 100,000 leaves. It can supply a prior over candidate families only if a spectrum-side classifier generalizes to unseen identities and its uncertainty is calibrated. A hard category gate can remove the correct branch before spectral ranking.

In the separate Cat27 analysis, all 14,500 selected identities already belong to the structure universe. With the true structure and true category supplied, 312 cases match exactly one leaf and 249 of those match the correct leaf. The unique-link rate is 2.15%. The correct unique-link rate among all cases is 1.72%. The conditional accuracy among unique links is 79.8%. These quantities use different denominators. They describe the structure-side procedure. The selected-channel G27 retrospective has labels for 35 of 71 records across 14 categories. With 36 unmapped records, category averages characterize only that mapped subset. Neither result verifies spectrum-side routing or a submission gain. Keep the matching results and case assignments in the internal review package.

## 12.6 Requirements for higher scores

Claim C31. Use the same query population to measure recall@25 and the average reciprocal rank conditional on a hit. Their product equals MRR@25. At 95% recall@25, a score of 0.70 requires conditional mean reciprocal rank of about 0.737, and 0.80 requires about 0.842. A raw-union recall of 95% leaves room for loss at pruning and final ranking. The first experiment is therefore candidate recovery with the ranker frozen. The second keeps the union fixed and tests ranking with adduct-conditioned fragmentation, same-formula negatives and independent spectra. Test their interaction only after measuring both arms. Evaluate the joint recipe on untouched identities and report runtime separately. Class-conditional targets require known class strata on the evaluation set.

```python
def mrr_decomposition(ranks, k=25):
    hits = [1 / rank for rank in ranks if rank is not None and 1 <= rank <= k]
    recall = len(hits) / len(ranks)
    conditional_rr = sum(hits) / len(hits) if hits else None
    return recall, conditional_rr, sum(hits) / len(ranks)
```

[Official CASMI evaluation](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/overview/evaluation) · [Safe-L2Lead receipt](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/dcf255e69dfa054fb16ff84361bb8c1d51b5679d/reports/official_submission/finalist-1-safe-l2lead/v1_request_receipt.json) · [NoL2 preregistration and rename](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/0931bf8fef157d9df4c3a8294ee2936ac0f17a08/experiments/weaklinks_20261210/PREREG_V39CH_V39CI_NOL2.md) · [Track B build lineage](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/0931bf8fef157d9df4c3a8294ee2936ac0f17a08/experiments/trackb_sanpier_20261207/PREREG_TRACKB.md)

## 12.7 AlphaFill and the missing-reference audit

Claim C32. AlphaFill transfers ligand poses from related structures. The CASMI audit used its ligand dictionary and reference chemical-component graphs. It did not infer ligand identities from protein coordinates or establish new equilibrium poses. In the 455-case replay, the archived E0 pool contained 379 correct keys and missed 76. The AlphaFill dictionary matched 28 reference metric keys and 8 full isomeric reference SMILES. After the measured-mass filter, 22 reference keys survived. The reference ranked first in 20 AlphaFill-only lists under mass ordering and in 20 under theoretical fragment ordering. These are counts within the respective short lists. The add-only union still contained 379 correct keys. Stereochemistry added zero missing references in this audit, so none of the 76 was recovered. There were 20 retrospective scaffold overlaps among missing cases. A shared scaffold suggests a search direction and does not establish a correct structure. Further candidate sources should be tested for unique recovery among the same 76 cases, with full-structure verification reported separately. [AlphaFill](https://doi.org/10.1038/s41592-022-01685-y)
