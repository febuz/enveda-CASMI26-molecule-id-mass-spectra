# CAS9 V2: grouped generalization and symmetric contrastive objective

**Status:** design and code prepared; CAS9 V2 has not trained. Remote syntax compilation and CPU helper checks passed on node2 on 2026-11-28. CAS9 V1 size runs on node2 are still active. This branch does not change the V1 worker, its checkpoints, the V27 submissions, or any competition submission.

## Why a V2 test is needed

CAS9-30M produced a positive internal paired delta of +0.004920, but narrowly missed its registered +0.005 promotion threshold. More importantly, V1 split spectra by InChIKey14 identity. Its post-hoc novel-scaffold slice is useful descriptively, but close ring scaffolds can still occur in both training and blind identities. We therefore need a family-disjoint test before treating the result as evidence of transfer to unseen chemistry.

The current V1 loss is one-way spectrum-to-molecule cross entropy. The code comment mentions a reverse multi-positive term, but V1 does not calculate it. Repeated spectra from the same molecule provide a natural way to test whether the molecule representation can retrieve all of its observed spectra without letting molecules with many acquisitions dominate.

## Hypothesis and isolated change

The V2 pair differs only in the reverse contrastive loss weight:

| Arm | Spectrum → molecule | Molecule → spectrum | Other terms |
|---|---|---|---|
| V2-control | weight 1.00 | weight 0.00 | JEPA 0.30; fingerprint BCE 0.50 |
| V2-symmetric | weight 1.00 | weight 0.25 | JEPA 0.30; fingerprint BCE 0.50 |

For a batch with spectra `s_i`, molecule identity `g(i)`, normalized embeddings `z_s` and `z_m`, and temperature scale `τ`, the existing direction is:

\[
L_{s\to m}= -\frac{1}{B}\sum_i \log\frac{\exp(\tau z_{s_i}^{\top}z_{m_{g(i)}})}{\sum_u\exp(\tau z_{s_i}^{\top}z_{m_u})}.
\]

The optional reverse term is a supervised multi-positive loss. Each unique molecule receives equal weight, and all spectra of that molecule in the batch are positives:

\[
L_{m\to s}=\frac{1}{U}\sum_u\left[\log\sum_i e^{\tau z_{m_u}^{\top}z_{s_i}} - \frac{1}{|P_u|}\sum_{i\in P_u}\tau z_{m_u}^{\top}z_{s_i}\right],
\quad P_u=\{i:g(i)=u\}.
\]

Total loss in the treatment arm is `L_s→m + 0.25 L_m→s + 0.30 L_JEPA + 0.50 L_FP`. The positive-logit mean gives each molecule one contribution even when its acquisition count is high. This is a testable objective change, not a claim that symmetric training is inherently better.

## Split and contamination controls

1. Assign a single family key to each stereo-free InChIKey14. For molecules with a non-empty Bemis–Murcko scaffold, use its canonical scaffold SMILES. For acyclic molecules, use a canonical graph with atom identity, charge, isotope, stereochemistry and bond order removed; this groups close topology variants conservatively. Parser failures receive an identity-specific fallback and are reported separately.
2. Hash the family key with the fixed salt `cas9_v2_scaffold_split_20261129`. Hash buckets 00–09 are dev-selection, 10–19 are confirmation, and 20–99 are training. Assert pairwise family disjointness before any fitting.
3. Both arms use the same split, seed `20261129`, batch sampler, augmentation schedule, optimizer, learning rate, epoch count and architecture. No test file, CONFIRM-200 labels, NIST data or external-label information is read.
4. Select the epoch and any future scale decision on dev-selection only. The two named loss arms are compared once on the locked confirmation families. After that comparison, the confirmation set is retired; do not use it to choose another weight or model size.
5. Report ring-scaffold and acyclic-topology results separately, in addition to the aggregate. Report group counts, held-out identities, formula-candidate count, MRR@25, top-1, top-5, recall@25, top-1 margin/AURC, paired identity bootstrap interval, runtime and peak GPU memory.

## Decision rule

This pilot is an objective ablation, not a public-submission candidate. Continue the symmetric objective only if its paired confirmation delta in same-formula MRR@25 is positive, the 90% paired interval lower bound is above zero, top-1 does not decline by more than 0.5 percentage points, and neither ring nor acyclic stratum falls by more than 0.01. A failure closes the objective branch. A pass supports a new scale experiment; it does not itself authorize a 1B run or establish a leaderboard gain.

The CAS9 V1 size gate remains unchanged. The 30M result has delta +0.004920 [90% interval +0.001352, +0.008506], therefore misses the required +0.005 point threshold by 0.000080. V1's 100M and 300M results must be read before allocating another long run. No V1 or V2 internal MRR value is to be described as a Kaggle score.

## Implementation record

- Frozen parent source: `experiments/cas9/cas9_pilot.py` (SHA-256 `2370fc0baa071f47efd6bde848ba592dc53d1c483f3087ca66248f7ee8d7df9b`).
- V2 worker and helpers: `experiments/cas9/cas9_pilot_v2.py`, `cas9_losses.py`, and `cas9_splits.py` (their hashes are recorded in `VERSIONS.json`).
- V1 worker output: `experiments/cas9/evidence/cas9_30M_verdict_2026-11-28.json`.
- Remote check: Python syntax compilation passed; `test_cas9_v2_helpers.py` passed on node2 CPU for single-positive equivalence to cross-entropy, repeated-positive gradient finiteness, ring/acyclic family grouping, split disjointness, and absence of pandas.
- These are helper checks only. The V2 worker has not loaded the CASMI dataset, trained on a GPU, run on Kaggle or Colab, or produced a model-performance result.
