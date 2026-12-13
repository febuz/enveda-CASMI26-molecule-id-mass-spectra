# 9. A testable route to 0.80 MRR and 95% recall

## 9.1 A target, not a predicted limit

Claim C15. MRR@25 of 0.80 is an ambition. This review derives no theoretical ceiling and predicts no date for reaching it. The earlier historical score table contained versions without receipts rechecked per row and causally attributed jumps to modules. It is therefore not republished as a completely verified chronology. Historical records remain in their original files; a current score table requires each row to link to an exact notebook version, source hash and official score receipt.

The reported historical Track-A range around 0.383-0.385 motivates investigation; it is not a measurement of the new architecture. The final chapter records the verified submission snapshot for the project account. The question is which measurable failures between generation and final ranking must disappear to make 0.80 possible.

## 9.2 Exact decomposition

Consider one labelled panel of n molecules with one correct metric identity per molecule. Let Rpool be the fraction whose identity occurs in the working pool of K candidates, with K at least 25. Let S25 be the fraction of these reached identities retained in the final top 25. Let C25 be mean reciprocal rank among top-25 hits alone. Exactly:

MRR25 = Rpool × S25 × C25 = R25 × C25.

This decomposition uses the same queries and assumes no independence. With zero hits, C25 is undefined and reported as null, while MRR is zero. An oracle placing every reached truth at rank 1 scores at most Rpool. Queries whose truth never enters the pool contribute zero regardless of ranker quality.

Claim C16. With R25 = 0.95 and desired MRR25 = 0.80, C25 must equal 0.80/0.95 = 0.842105. This is not top-1 accuracy: it averages 1/r among hits. High recall alone is insufficient because most reached truths must rank very highly.

Let T1 denote top-1 across all queries. Other top-25 hits contribute at most 1/2 each. Thus MRR25 is at most (R25 + T1)/2. These targets require T1 at least 2×0.80 - 0.95 = 0.65. Since every other hit contributes at least 1/25, the same exact R25 and MRR also imply T1 at most (25×0.80 - 0.95)/24 = 0.79375. These are necessary algebraic bounds, not predictions of our models.

## 9.3 Where 95% occurs matters

95% recall in the raw union differs from 95% in the final top 25. For illustration only, suppose union recall is 0.95, selection to 60 retains 98% of those truths, and selection to 25 retains 99% of the remainder. Then R25 = 0.95×0.98×0.99 = 0.92169. Reaching 0.80 MRR requires conditional reciprocal rank approximately 0.867971 and top-1 at least 0.67831.

Conversely, if Rpool is only 0.75, even a perfect ranker cannot reach 0.80. Measurement therefore precedes additional complexity: determine truth coverage in the unrestricted source union, budgeted pool, top 60 and top 25. Recall without its pool boundary is insufficient for allocating resources.

## 9.4 Building a recall budget

For every route, preserve the set of recovered labelled truths. Route B's additional value over A is the fraction recovered by B but not A, rather than B's standalone recall. Ten correlated encoders do not provide ten independent chances. Measure jointly missed identities and group routes by training family, catalogue provenance and generation principle.

A scenario illustrates costs. An extra source uniquely inserting the correct identity for 4% of all queries can add at most 0.04 MRR if every new hit receives rank 1 and no existing rank worsens. In practice, new hits often rank lower and may displace other candidates. Greater raw recall can therefore coexist with lower MRR.

For structures absent from catalogues, M7 must generate genuinely new full graphs. New SMILES spellings or additional stereo assignments within the same metric group do not increase official candidate recall. Measure new metric truths, full-structure truths and generated duplicates separately. Preserve exploration for families poorly served by popularity priors, without calling a popularity quota guaranteed class-3 coverage.

## 9.5 Reducing ranking loss

With a fixed pool, train an OOF meta-ranker on actually available library, fingerprint, forward, analogue and instrument channels. Rare correct candidates must be able to win through spectrum-dependent evidence. Train on difficult same-formula negatives and analogues that confuse forward models. Check whether source popularity masks the explanation for improvement.

A subsequent arm combines multiple energies and adducts. Gains must be measured on the same molecules with one primary evaluation row and must remain robust to missing measurement views. A view available only in training must not become an implicit requirement. Calibrate instrument and mass-error features on TRAIN standards, not hidden identities.

A confidence router may reserve expensive forward or 3D calculations for queries with both high uncertainty and expected decision value. Compare routing with full execution under the same fixed time budget. Premature cheap exit may protect an incorrect library lock. Report selective top-1 errors, fallback frequency, saved runtime and effects on all remaining queries.

## 9.6 What evidence does 95% require?

Claim C17. Observed recall of 380 out of 400 is 95%, but does not establish population recall of at least 95%. A two-sided 95% Wilson interval has a lower bound around 92.4% under independent Bernoulli assumptions. Related molecules and shared scaffolds may further reduce effective information. Use prespecified panels, counts and cluster intervals rather than selecting favourable subpanels afterwards.

To claim at least 95%, the appropriate lower confidence bound must exceed the target under a defensible sampling model. The unlabelled visible example test cannot supply that evidence. Training overlap or a repeatedly consulted DEV set also undermines nominal interval interpretation. Report null with a reason when truth is unavailable.

A class average can hide deficits. Consider a purely hypothetical mixture with proportions 0.30, 0.40 and 0.30 and class MRR values 0.99, 0.80 and 0.40. The total is 0.737. Holding the first two fixed, the third must reach 0.61 to obtain 0.80. These proportions do not estimate the private test. The example only shows how a difficult subgroup can determine the aggregate target.

## 9.7 Implementation and stopping criteria

First repair execution contracts: clean configuration, one export row per molecule and mandatory model coverage. Then measure candidate construction before the first cutoff while preserving original full structures. Next compare source routes using the same ranker. Only then optimize ranking, confidence routing and selected quantum features. Every step receives a frozen baseline and measured time budget.

Stop scaling a generation arm when it adds no correct metric identities under the agreed budget. Stop a ranking arm when its paired interval and losses of existing correct top-1 predictions do not support practical benefit. Stop a quantum arm when it improves only descriptor RMSE without downstream gain. Stop a source arm when extra rows mostly provide duplicates or correlated votes.

The decision report therefore always includes raw-union recall, selection retention, top-60 recall, top-25 recall, top-1, C25, MRR25, full-structure quality and costs. Every value specifies cohort, date, source hash and evidence status. This makes 0.80 concrete: make more correct structures reachable, preserve their evidence and rank them highly early enough. Feasibility remains an experimental question.

## 9.8 Paired results and RMSE

We read 15 distinct clean R3DEV views per class from a declared panel of 750 views. Hash-based selection precedes ranking. This excerpt shows how R25 and MRR are computed across queries. A missing candidate contributes zero RR in the notebook. For RMSE, average the squared absolute mass error of rank 1 across views with a valid value, then take the square root. Each case shows the rank, reciprocal contribution, mass error and squared contribution side by side.

```python
def rr_at_25(rank):
    return 1.0 / rank if rank is not None and 1 <= rank <= 25 else 0.0

def rmse(errors):
    values = [value for value in errors if value is not None]
    return sqrt(mean(value ** 2 for value in values)) if values else None
```

[Runnable notebook with all cases](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/0931bf8fef157d9df4c3a8294ee2936ac0f17a08/docs/paper_review_20261208/CASMI26_code_review.ipynb) · [Lineage and 45 case records](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/0931bf8fef157d9df4c3a8294ee2936ac0f17a08/docs/paper_review_20261208/case_evidence.json) · [Metric fields and scope](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/37d7dc3d8edb55ce71f793e14b61cd3b1d54da8a/experiments/data_model_v1_20261207/PHYSICAL_TABLES.rst#L806-L850)

| Class | In pool | Mass MRR | Mass RMSE | E0 MRR | E0 RMSE | E1U MRR | E1U RMSE |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 13/15 | 0.0044 | 0.653 | 0.5957 | 1.400 | 0.5779 | 4.494 |
| 2 | 14/15 | 0.0000 | 0.725 | 0.6911 | 1.918 | 0.6284 | 2.280 |
| 3 | 14/15 | 0.0039 | 0.866 | 0.2318 | 3.595 | 0.4400 | 3.595 |

MRR means MRR@25. RMSE columns are in ppm. Sorting by mass wins on its own residual and puts few correct identities high in the list. E1U moves class 3 references up more often in this small selection and loses to E0 in classes 1 and 2. The 45 cases deliberately form a class-balanced illustration. The conclusion concerns a paired replay of these views with fixed candidates.
