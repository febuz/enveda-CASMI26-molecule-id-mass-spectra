# V28 — parity-gated spectral and molecular-network reranker

**Issue:** [#12](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/issues/12)  
**Status:** design frozen for the first diagnostic; no V28 candidate has been built or submitted.  
**Owner:** Codex (research and independent evaluation). Claude owns V29 and its score follow-up; the active R3 panel work remains in issue #4.

## 1. Why V28 needs a new experiment

The strongest verified public score is V26e at 0.381. The V27 test-network reranker is useful new methodology, but its two public measurements were below their parents: V27c was 0.376 against V26a at 0.377, and V27e was 0.378 against V26e at 0.381. V27 therefore supplies a candidate feature and controls to test, not a winning fixed-weight overlay.

### V27 technique disposition

| V27 method | Evidence available | V28 treatment |
|---|---|---|
| V27a MassBank/GNPS rank-1 overlay | On the 400-query compatibility run it fired on zero queries and changed zero lists. Its row filters also had provenance/licence gaps. | Exclude from V28. Revisit only after a strict row-level source audit and a nonzero, label-free coverage screen. |
| V27b ICEBERG/GLACIER same-formula rescore | Public MassSpecGym checkpoints were tensor-verified against the primary release. The pre-registration/pool evidence is not an independently verified leaderboard gain. | Optional, source-pinned same-formula feature ablation; require adduct and formula applicability masks. |
| V27c/e within-test spectral network | Public results were below their parents; the fixed `lambda=0.35` did not transfer. | Preserve only the label-free neighbor-support feature and learn its value in the meta-ranker; include a shuffled-spectrum / shuffled-neighbor control. |
| V27d/train-only external-library screens | Kaggle runs errored or timed out before accepted metrics; the scorer never produced a confirmed screen result. | Exclude from the initial V28 feature set. |

This disposition carries forward V27's testable ideas without treating unverified or negative evidence as a gain.

CAS9 provides a second, potentially complementary spectral view. Earlier pool results suggested a positive signal, but Claude found a CPU inference defect: PyTorch's MHA fast path mishandled CAS9's per-head floating attention bias in the no-autocast overlay path. The affected V28 CPU measurements are invalid for CAS9. The current R3 feature provider disables that fast path and includes a per-query score-parity check; V28 may use its CAS9 features only after this gate has been independently read back and passed.

V27b's ICEBERG/GLACIER same-formula rescorers are also worth retaining as a modular ablation. Their public MassSpecGym checkpoint lineage was verified, but the evidence available here does not establish a positive official leaderboard result. They remain optional features, with applicability and missingness recorded, rather than assumed gains.

V29 (FPNet-LW2 order transplant) was submitted on 2026-11-30 as ref 59161279. Its score is not yet known. It is a diagnostic probe; its result may inform which validation regime transfers, but it does not automatically replace V26e as V28's baseline.

## 2. Falsifiable hypothesis

On the same frozen candidate pools, a query-grouped LambdaRank model trained with identity-separated out-of-fold features will rank true structures better when it can combine (a) CAS9 spectrum-to-structure compatibility and (b) V27's label-free support from spectrally similar query molecules. A learned combination should be more reliable than adding a fixed multiple of a network or neural score. If either feature adds no held-out value, the corresponding arm is removed.

## 3. Model and data path

```mermaid
flowchart LR
    Q[Query MS/MS spectra<br/>precursor and adduct from input] --> F[Query feature extraction]
    Q --> G[Label-free query similarity graph]
    V[Locked V26e candidate pool] --> B[V26e baseline features]
    V --> C[CAS9 candidate compatibility]
    V --> N[V27 neighbor candidate support]
    V --> I[Optional ICEBERG / GLACIER scores]
    F --> C
    G --> N
    B --> R[Identity-folded LambdaRank]
    C --> R
    N --> R
    I --> R
    R --> O[Rank candidates 2-25<br/>protect library-locked rank 1]
    O --> M[Paired MRR, top-1,<br/>recall, robustness, runtime]
```

For query group `q` and candidate `c`, all learned scores are standardized within the query using a frozen transform:

`z_q(s) = (s - mean_q(s)) / (sd_q(s) + 1e-9)`.

The candidate-level feature vector is:

`x(q,c) = [baseline scores/ranks, CAS9 bi-encoder score, CAS9 JEPA score, V27 neighbor support, optional ICEBERG score, optional GLACIER score, applicability masks, source and formula-group indicators]`.

The final score is produced by a LambdaRank model trained only on identity-folded panels. The primary policy preserves rank 1 when the baseline `library_lock` is true. A separate rank-1 policy ablation compares (i) rank 1 fixed for every query with (ii) rank 1 movable only when `library_lock` is false. This protects high-confidence hits while measuring whether the model can correct uncertain top-1 choices. No candidate is added or removed. This isolates ranking effects and prevents changes to a prefilter from being mistaken for a ranker gain.

### CAS9 compatibility

CAS9's spectrum tower encodes each query spectrum and its molecule tower encodes each candidate structure. `cas9_bi` is the weighted mean spectrum–molecule similarity across the query's spectra. `cas9_jepa` is the corresponding JEPA compatibility score. The exact input preprocessing, checkpoint, spectrum weighting, and float precision must match the training reference. On CPU, the MHA fast path must be explicitly disabled before the model is instantiated or evaluated.

### V27 network-support feature

The V27 graph is constructed from query spectra only. An edge is eligible only for a shared supported adduct, at least six matched peaks, and modified cosine at least 0.6. For each query candidate, support is the edge-weighted Morgan-fingerprint similarity to candidates in the neighbor query's current top-five list, with the same rank weights as the audited V27 implementation. It uses no truth labels, no neighbor ground-truth structures, and no target-dependent mass window. Its numerical contribution is learned by the meta-ranker; the V27 fixed `lambda=0.35` is not carried forward as a default.

### Optional V27b scores

ICEBERG and GLACIER are computed only where the released model supports the query adduct and the candidates form the required same-formula group. Unsupported cases are represented as missing with an explicit reason plus applicability indicators; they are not silently filled with zero. A separate ablation is required to establish whether either score helps beyond CAS9 and the V27 graph feature.

## 4. Attribution plan

All arms use identical query IDs, candidate IDs, candidate order before scoring, folds, labels, and scoring code:

| Arm | Features beyond frozen baseline | Question |
|---|---|---|
| A0 | none | Reproduce V26e panel result and runtime |
| A1 | CAS9 `bi` + JEPA | Does parity-correct CAS9 add spectral ranking information? |
| A2 | V27 network support | Can learned use of the V27 signal beat its fixed-weight rerank? |
| A3 | ICEBERG + GLACIER, if available | Do forward rescoring features help under strict applicability controls? |
| A4 | CAS9 + network | Are their errors complementary? |
| A5 | all independently eligible features | Does the full modular combination retain the gains? |
| A6 | rank-1 policy factor on A0/A4/A5 | Does allowing rank 1 to move only without `library_lock` improve top-1/MRR without damaging protected hits? |

Before opening the untouched holdout, choose hyperparameters only inside identity-grouped cross-validation. Then evaluate once on the frozen holdout with paired bootstrap intervals. Report results by class, query source, ionization mode, and supported adduct. Include a spectrum-swapped CAS9 control and a shuffled-neighbor graph control. These controls test whether improvements follow the observed spectrum and graph rather than general molecule popularity or candidate structure frequency.

## 5. Gates

### K1 — CAS9 inference parity (dependency: issue #10)

- Run the same frozen query/candidate batches through the training reference and CPU inference path for both `cas9_bi` and `cas9_jepa`; disable a channel if it fails parity.
- Require median per-query Spearman `>= 0.9999`, minimum `>= 0.999`, finite scores throughout, checkpoint SHA match, and an archived comparison of score/rank differences.
- Disable the PyTorch MHA fast path for CPU inference. A failed or incomplete K1 removes all CAS9 arms from V28; it does not invalidate the V26e baseline.

### K2 — fold and source safety

- Confirm query identities are absent from all applicable encoder and ranker training folds.
- Keep the 156-identity timsTOF cohort closed unless the separately retrained, identity-excluded model and ranker in issue #11 pass.
- Keep NIST data and weights with unverified provenance out of all features.
- Pin data, checkpoint, preprocessing, model, and output hashes. Record source-policy status and license evidence for any external model.

### K3 — panel and attribution parity (dependency: issue #4)

- Require exact query/label identity parity and baseline candidate-pool parity for each paired arm.
- Use input precursor/adduct values for candidate retrieval; no windows derived from a held-out truth mass.
- Report truths absent from the candidate pool separately from ranking errors.
- Keep official-test covariates out of model selection; the public leaderboard is a final noisy probe only.

### K4 — promotion

Promote only if the combined cross-fitted arm has paired `dMRR@25 >= +0.004`, the 90% lower confidence bound is above zero, no class stratum is below `-0.010`, and Recall@25 does not materially decrease. Freeze the exact arm and weights before the independent holdout evaluation. A gain on reused pools, a single favorable stratum, or an official public score alone is not enough to claim generalized improvement.

## 6. Success measures

Primary competition metric: official MRR@25. Development reports separately show exact top-1 accuracy, Recall@25 and Recall@300 (relevance/coverage), paired reciprocal-rank change (ranking accuracy), class/source/adduct robustness, and runtime per 400 queries. These measure distinct failure modes. RMSE is not a CASMI competition metric; it will be reported only if a calibrated continuous target is preregistered, with a separate interpretation, and will never substitute for MRR.

## 7. Current state and next dependency

- V29 is submitted, ref 59161279; score still pending in the available record.
- The legacy V28 truth-window harness used oracle mass and a CAS9 CPU path now known to be faulty; its CAS9 results must not be used to select weights.
- The R3 feature provider already has MHA-fastpath disabled, but this is an implementation setting, not a demonstrated K1 parity pass. No K1 result was found in the inspected R3 logs/manifests. At the latest node2 inventory, CAS9/LW sidecars existed only for partitions p00, p02, and p05 (27 Parquet files total); they are feature artifacts, not model results.
- R3's `parity_report.json` still records `pass: false`. A separate `parity_accept.json` accepts the run for matching candidate sets/labels/spectral features and limited float residuals, but the raw report must remain visible as a failed strict numeric-parity check. V28 must state which artifact/tolerance it uses and may not rewrite this as an exact pass.
- The three legacy window-prefilter shards (1, 2, 4) were still running at the last read. They use the truth-window harness and affected CAS9 path, so their CAS9 results are not evidence for V28; Claude has been asked to stop or explicitly invalidate them. Codex has not stopped another agent's jobs.
- Issue #4's panels and paired scoring, plus issue #10's CAS9 parity evidence, must finish before V28 uses these features.
- The next allowed action is read-only reconciliation of issue #4/#10 outputs and Claude's reply on the observed legacy shard processes. No new node2 worker or Kaggle submission is started by this design document.
