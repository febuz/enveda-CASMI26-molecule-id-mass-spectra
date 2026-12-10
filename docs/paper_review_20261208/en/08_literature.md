# 8. Other benchmarks and limits of analogies

## 8.1 Where 95% recall has actually been reported

Claim C13. Other retrieval tasks demonstrably achieve high recall, but denominators and candidate limits determine its meaning. In table D.2, XTR's base model with token budget 1,000 reports Recall@100 of 96.4% on ArguAna and 99.1% on Quora. Its average across thirteen BEIR datasets is 67.1%. These are document retrieval results, not molecular recall or MRR@25. The transferable lesson is to train the initial retrieval step for relevant candidates [R2].

In table 6, DeepBlocker reports 97.1% blocking recall on structured Amazon-Google data with K = 50 and 68,200 candidate pairs. Union with the compared rule-based blocker reaches 98.8% with 77,700 pairs. This measures retention of true entity matches before matching, not final identification accuracy. The study demonstrates complementary routes and their costs; results on difficult textual data are substantially different [R3].

These examples support a testable CASMI strategy: train and evaluate candidate generation separately from ranking, add routes based on jointly missed truths, and measure how many extra candidates each gain costs. They do not establish that 95% recall is attainable for unknown molecules at the same pool size. ANN recall against exact embedding neighbours is likewise not recall against the true molecular identity.

## 8.2 Competitions as design lessons

OTTO uses weighted Recall@20 across different recommendation actions. Its task and weighting differ from one correct molecular identity scored by reciprocal rank. Candidate union followed by ranking is a useful architectural idea, but an OTTO score must not be numerically translated into CASMI performance. The official competition page is the primary task reference [R4]. This review makes no unchecked claim of 95% OTTO recall.

Every external comparison records task, dataset, split, relevant-answer count, candidate limit, metric, source and possible domain shift. An attractive percentage without those fields is not a valid comparison point. MassSpecGym remains the more relevant benchmark for chemical generalization, with separate retrieval, generation and simulation tasks [R1].

## 8.3 Imagination with a falsification test

Claim C14. The relation between a molecule and its spectrum is not an established AdS/CFT duality or diffeomorphism. The experiment loses information. A bidirectional model may learn consistency, but this does not establish exact invertibility. Bulk and boundary may at most serve as metaphors; they provide no evidence for a score ceiling of 0.80.

Instrument conditioning is concretely testable. Learn spectral differences across instruments and energies from shared reference compounds. Exclude all spectra of confirmation identities from calibration, then compare ranking with and without correction. A fixed +0.80 ppm mass drift or asymmetric window becomes empirical only after recording calibrants, residuals and uncertainty. Deconvolution must not fabricate missing information.

Equivariant 3D models, persistent-homology features and analysis-by-synthesis are research options. Each arm requires a simple baseline, fixed candidate budget and negative control. A generator may exploit errors in its forward model; agreement with that same simulator is therefore not independent confirmation of a novel structure. External spectra or other independent observations remain necessary.

## 8.4 The denominator behind benchmark recall

The historical scorer keeps the complete query universe with a left join. A view for which candidate retrieval yields no rows contributes zero to MRR and remains in the denominator. This is the general measurement principle that also matters when reading retrieval and blocking papers. Accordingly, Recall@100 in document retrieval uses a different population from CASMI Recall@25. Compare the query unit, candidate budget and relevance test before using a benchmark result as a reference.

```python
def summarize(views, cohort):
    u_ = uni.filter(pl.col('cohort') == cohort)
    out = {}
    for name, v in views.items():
        out[name] = u_.join(v.select('_group', 'rr', 'top1', 'top1_ok'), on='_group', how='left').with_columns(pl.col('rr').fill_null(0.0))
    return out
```

[Scorer denominator](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/f32ced29906513d554cc509be0b3c1d1dbc2d7cc/experiments/joint_matrix_20261206/e1_r3.py#L92-L106) · [Query universe and results](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/37d7dc3d8edb55ce71f793e14b61cd3b1d54da8a/experiments/data_model_v1_20261207/PHYSICAL_TABLES.rst#L2364-L2395) · [MassSpecGym benchmark tasks](https://arxiv.org/abs/2410.23326v3)

## 8.5 Primary references

R1. Bushuiev and colleagues, MassSpecGym, NeurIPS 2024: [Source](https://arxiv.org/abs/2410.23326)

R2. Lee and colleagues, Rethinking the Role of Token Retrieval in Multi-Vector Retrieval, NeurIPS 2023, tables D.1-D.2: [Source](https://proceedings.neurips.cc/paper_files/paper/2023/file/31d997278ee9069d6721bc194174bb4c-Paper-Conference.pdf)

R3. Thirumuruganathan and colleagues, Deep Learning for Blocking in Entity Matching: A Design Space Exploration, PVLDB 14(11), 2021, table 6: [Source](https://www.vldb.org/pvldb/vol14/p2459-thirumuruganathan.pdf)

R4. OTTO Recommender Systems, official competition: [Source](https://www.kaggle.com/competitions/otto-recommender-system)

These sources support their associated task and benchmark claims. They do not establish equivalent results for our finalists. Forum claims and unauthenticated version-specific outcomes have deliberately not become literature findings.

R5. Chiral mass spectrometry: An overview: [Source](https://www.sciencedirect.com/science/article/pii/S016599361930439X)

R6. Cationic Noncovalent Interactions: Energetics and Periodic Trends: [Source](https://doi.org/10.1021/acs.chemrev.5b00688)
