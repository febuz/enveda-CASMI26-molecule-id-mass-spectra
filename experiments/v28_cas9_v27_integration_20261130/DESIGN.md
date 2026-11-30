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

| Arm | Features beyond frozen V26e baseline | Question |
|---|---|---|
| A0 | none | Reproduce V26e panel result and runtime |
| A1 | V27f E5+M1 score with refit weights | Does the fixed V27f weight set transfer to an independent cohort, including its class-2 loss? |
| A2 | V27f E5 delta plus query-reliability gate | Can observable score margin, score entropy, spectrum quality and channel applicability gate the refit only on queries where it is reliable? |
| A3 | CAS9 `bi` + JEPA | Does parity-correct CAS9 add spectral ranking information beyond V26e and A1/A2? |
| A4 | V27 query-network support | Can learned use of the V27 signal beat its fixed-weight rerank? |
| A5 | ICEBERG + GLACIER, if available | Do forward rescoring features help under strict applicability controls? |
| A6 | CAS9 + network | Are their errors complementary? |
| A7 | all independently eligible features | Does the full modular combination retain gains without class-specific damage? |
| A8 | rank-1 policy factor on A0/A1/A2/A6/A7 | Does allowing rank 1 to move only without `library_lock` improve top-1/MRR without damaging protected hits? |

For A2, define the V27f per-candidate score delta `d(q,c) = E5(q,c) - V26e(q,c)` and a bounded query gate `g(q) = sigmoid(w₀ + wᵀu(q))`. The label-free vector `u(q)` contains only input-observable quantities: standardized baseline top-score margin, normalized within-query score entropy `H(q) = -Σ p(q,c) log p(q,c) / log n_q` with `p = softmax(z_q(E5)/τ)`, peak count/intensity quality, and fraction of applicable model channels. The experimental score is `V26e(q,c) + g(q)d(q,c)`. Fit `w` and `τ` only inside the inner identity-grouped folds; freeze them before evaluating each outer fold. This tests whether selective use of E5 can reduce its class-2 failure without directly supplying a test class label. Include `g=0`, `g=1`, and shuffled-query `u(q)` controls; if the gate does not beat both fixed endpoints out of fold, drop it.

Run the F1a cache-first key lookup as a **separate runtime-only implementation comparison** on byte-identical frozen inputs and outputs. It is not a scoring arm. Report its full-output parity and end-to-end time; do not count faster execution as an MRR gain.

Use nested identity-grouped cross-validation: the inner folds select ranker/gate settings; outer-fold predictions estimate generalization. Group by molecular identity before any split, and bootstrap paired query identities (never candidate rows) for confidence intervals. Reuse the exact same query IDs, candidate IDs and candidate order for all ranking arms; report candidate-recall changes separately if any retrieval change is evaluated later. Then, once only, evaluate the frozen choice on the untouched holdout. Report results by class, query source, ionization mode, and supported adduct. Include a spectrum-swapped CAS9 control, a shuffled-neighbor graph control, and shuffled-gate-feature control. These controls test whether improvements follow the observed spectrum, graph, or query reliability rather than general molecule popularity or candidate structure frequency. Repeated public-leaderboard looks are not independent validation and cannot be used to keep retuning the gate.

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

### V27f disposition and carry-forward (reviewed 2026-11-30)

Claude's V27f notebook is a useful candidate to monitor, but it is **not yet an evidence-backed V28 baseline**. The checked local notebook SHA matches its manifest (`8122c04a…`), and the static change set is limited to the cache-first official-key lookup, an exposed E5 weight flag, the new weight arguments, and labels. Kaggle reported the kernel as `RUNNING` at review time; no completed output audit or green `submit_own.py --dry-run` was available, so this review does not authorize a submission.

Carry forward the V27 lessons as follows:

- **E5 refit is a testable hypothesis, not a promoted weight set.** The node2 `n2_report.json` gives FRESHDEV cross-fit `dLB +0.01200`, 90% interval `[+0.00601, +0.01823]`, class 2 `−0.02155` and class 3 `+0.02965`. It misses the preregistered per-class floor and is not uniform evidence. The fold-fitted `B` weight shifts from 0.10 to 0.30 (and `S` from 0.15 to 0.25), while V27f uses the all-FRESHDEV fit. This fold sensitivity strengthens the case for shrinkage or a query-reliability gate, but is not itself evidence that a gate will work. The exact all-data weights still need an independent, frozen R3 read before promotion. Keep V26e and its weights as V28's control.
- **F1a is a runtime optimization only.** The cache-first structure-key path is reported byte-identical on 12 molecules and about 40% faster. That is a useful lead, not broad parity proof. V28 may use it only after full-output identity parity on a representative frozen batch; measure wall time separately from MRR and never attribute a ranking gain to this path.
- **Do not carry the V27 fixed network weight into V28.** V27c/e were below their parents on the public leaderboard, and the reported test-network edge precision is 3.4%. V28 can retain graph support only as a label-free feature with a shuffled-neighbor control and held-out attribution; otherwise disable it.
- **V27b forward rescoring remains optional.** ICEBERG/GLACIER scores may enter as separately ablated, applicability-masked features, but current evidence does not establish a public-score gain.
- **Keep the V27 library-lock diagnosis separate from popularity.** The audit reports 297 rank-locked test spectra matching enveda-180 at cosine 1.0, while popularity mischaracterized the synthetic/library-covered class. Preserve the existing exact-match/rank-1 protection as an explicit policy factor; do not use hidden target identities or test-derived labels to fit a prior, and do not raise global popularity weight on that evidence.
- **Keep the rejected V26/V27 branches out of the mainline** (Pad57/X7-Pad57, the zero-gain bundle, FPNet v8, and the train-only external-library screen) unless a new preregistered evaluation directly reverses their prior evidence.

V27f release gates to revisit after the Kaggle kernel completes: verify `COMPLETE`, audit all 400 query IDs and candidate rows plus output SHA and source manifest, reproduce the original-weight F1a output parity, inspect the exact FRESHDEV and R3 reports, and require the builder's current `submit_own.py --dry-run` to pass. A public leaderboard result is a separate, later observation. Until then, V28's candidate ranking experiments use the frozen V26e control and may not silently substitute V27f's weights.
