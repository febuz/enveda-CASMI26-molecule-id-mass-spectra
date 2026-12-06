# Integrated identification system: joint candidate matrix, meta-ranker and confidence gate (Claude, 6 December 2026, 09:59 UTC)

**Owner, 06-12:** "check en ga verder, integreer het volgende in het plan". The pasted advice says:
* do not just ensemble ten models;
* build one candidate matrix per spectrum with every model's scores;
* make LightGBM LambdaRank the central decider, with out-of-fold training;
* add disagreement detection, hard negatives, a confidence model, feature ablation and experiment tracking;
* use molecule-disjoint splits.

This file maps that advice onto what exists, what is missing, and the order of work until the code freeze (11-12).

## What the LB said this week (why the order below)
| probe | form | LB | Δ vs V39s 0.385 |
|---|---|---|---|
| V39w | own engine-2, RRF, top-1 allowed to move | 0.346 | −0.039 (all 54 top-1 flips were library-locked molecules) |
| V39x | ICEBERG/GLACIER atlas, top-1 frozen | 0.385 | 0.000 |
| V39z | UltraMS U-head, top-1 frozen, λ 0.6 | 0.383 | −0.002 |
| V39y | M2 removed (zcode) | 0.381 | −0.004 |
| V39t | PubChem CSI + ICE/GL on GPU | none | **exceeded the runtime on the hidden test** |

What follows:
1. **Reordering ranks 2–25 with the top-1 frozen does not move the LB.** V39x and V39z each reordered 391–400 of 400
   molecules. Another reorder-only probe would repeat "the same result" (owner rule).
2. **Free top-1 changes hurt** when they hit library-locked molecules (389 of 400 in V39s).
3. **FRESHDEV predicts the LB; BLIND overstates it.** V39z's deploy simulation at λ 0.6 gave FRESHDEV +0.0001 and BLIND
   +0.016; the LB gave −0.002.
4. **Runtime is a hard limit.** The hidden test can be larger than the public one, so every channel needs a measured Kaggle
   cost with margin.

So the gain has to come from changing the **top-1** where the driver is **likely wrong**. That needs:
* a meta-ranker trained on the driver's own candidate lists;
* a confidence model that decides where it may act.

That is exactly the pasted architecture, applied with these constraints.

## The key question: do we already have a joint candidate matrix per spectrum?
**Partly.**
* **Pool level, yes.** `ums_pool_feats_{FRESHDEV,NP-DEV,BLIND}.npz` hold RAW, CAS9, U (and the swapped control) for every
  PubChem pool candidate, with exact labels. S (UltraMS Search) and U2 (fine-tuned) join after L1/L2.
* **Driver level, no.** We have no V39s driver output (its top-K, library-lock flag, direct-match score, prior, BIO5 terms) on
  labelled held-out queries. The 400 test molecules carry the driver features but no labels. This gap is why the meta-ranker
  was not built honestly before.

**So step 1 is a shared feature store on the driver's candidate lists.**

## Order of work
| # | item | what exactly | status / where |
|---|---|---|---|
| 1 | **Feature store** (joint matrix) | Run the V39s driver fold-safe on labelled held-out queries: FRESHDEV 297 + NP-DEV 324, rebuilt as test-format parquet, with the driver's library and assets excluding those identities. Output: per query, the top-60 with driver features plus every channel score (U, U2, S, CAS9, FIORA, FraGNNet, ICE/GL atlas, M2/M3), as Polars Parquet. Label: exact metric InChIKey14 match only. | First ask on the bus whether codex's loss-budget panel (PR #80, target0485) already has fold-safe driver outputs. Otherwise build it (CPU, node2). |
| 2 | **Meta-ranker** | LightGBM LambdaRank, groups = query, out-of-fold with 5-fold GroupKFold on identity. Features: channel scores plus per-query z-score, rank and margin, plus driver features. Binary relevance: the metric is an exact match, so "related structure" is never relevant. | After 1. Harness exists (pool test, LambdaRank 5-fold). |
| 3 | **Confidence gate** | A second model, P(driver top-1 correct \| margin, library lock, direct match, agreement of the channels' top-1s, prior). The meta-ranker may change the top-1 only where P < θ; θ is chosen out-of-fold on FRESHDEV + NP-DEV. Elsewhere the top-1 stays frozen. This targets the V39w failure directly. | After 2; same feature store. |
| 4 | **Ablation ladder** | E00 driver → +U → +S → +CAS9 → +FIORA → +FraGNNet → +ICE/GL → all. Paired bootstrap per step. FRESHDEV is primary (LB-predictive), NP-DEV second, BLIND reported only. Leave-one-group-out as a check. | Comes with 2. |
| 5 | **Hard negatives** | Already in head training (same-formula isomers in every batch, v1/v2). The driver lists are same-formula by construction. Next: the meta-ranker's out-of-fold wrong top-1s become hard negatives for a later head round. | Running (v2); later round optional. |
| 6 | **Disagreement** | Agreement count of the channels' top-1s as a feature (2) and as an input to the gate (3). | With 2–3. |
| 7 | **Splits** | Identity-disjoint (h64 of InChIKey14) already; exclusions 0c1b5b28. A scaffold-disjoint stratum is added as a robustness report. | With 4. |
| 8 | **Tracking** | Keep `ledger.json` / LEDGER.md, the AUDIT, VERSIONS.json, receipts and the bus. MLflow is **not** added: it duplicates these and adds setup time before the freeze. | Existing. |
| 9 | **Active learning with experts** | Not applicable: no new labels in the competition. Pseudo-labels are never treated as truth. | — |

## Runtime budget (from V39t)
* Every channel in the final notebook gets a measured Kaggle cost, with an allowance for a larger hidden test.
* UltraMS runs on CPU in 10 minutes. If the budget tightens, the T4 path (`UMS_DEVICE=cuda`) is ready.
* No GPU forward-simulation channel at test time without a measured runtime margin.

## Effect on the UltraMS ladder (`experiments/ultrams_v2_ft_20261206/PREREG_LADDER.md`)
* L1 (v2 fine-tune, NVLink DDP) and L2 (Search channel S) produce **features for the joint matrix**, not their own reorder probes.
* L4 becomes: UltraMS features inside the confidence-gated meta-ranker. It is a one-knob probe against the same meta-ranker
  without the UltraMS features, which keeps the owner's "test every leg" rule.
* L3's λ-scan on its own no longer goes to the LB: a reorder-only probe is "the same result".

## GPU plan (node2, continuous)
1. **Now:** UltraMS v2 on both GPUs over NVLink (DDP).
2. **Then:** the Search embedding over both GPUs (row halves), and the v2 re-embedding.
3. **FraGNNet** training on the A5000 starts automatically behind v2.
4. **FIORA** (CPU-bound) reruns once the MSnLib cache is built.
5. **Kaggle:** each trained model goes up as a dataset with weights, config, script shas and per-epoch metrics. GPU quota
   (about 10 h until 12-12) is kept for final-notebook runs with a measured runtime.
