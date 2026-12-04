# P12 contrastive scorer: result (2026-12-04)

Pre-registration: `experiments/colab_pillar12_contrastive_20261203/PREREGISTRATION.md`, including amendment 1 (commit c629e27).

- **Runner:** `run_p12_headless.py`, sha `592d726c…`.
- **Source notebook:** antigravity, `efdb0e45…`.
- **Hardware:** Colab A100-80GB high-RAM, with both arms on the same GPU.
- **Wall time:** 3.51 h for arm B and 5.00 h for arm A. About 68 compute units.
- **VM:** stopped at 04:25Z.

## Outcome

Isomer MRR@25 on identical held-out queries and candidates (manifest-clean universe):

| Metric (n) | Random | **Arm A: manifest** | Arm B: notebook rule |
|---|---|---|---|
| Training spectra | – | 2,251,716 | 1,080,218 (no timsTOF) |
| Best epoch (select half) | – | 24 | 24 |
| select half (3,740) | 0.222 | 0.834 | 0.546 |
| **report half (3,652)** | 0.219 | **0.842** (top-1 0.742, top-5 0.966) | 0.536 (top-1 0.375) |
| **report, timsTOF spectra only (2,630)** | 0.170 | **0.857** (top-1 0.765) | 0.455 (top-1 0.292) |
| train-probe | – | 0.963 | 0.971 |
| train/report gap | – | **12.6%** (gate ≤ 15%: pass) | 44.8% (gate: not met) |

- **Arm A** improved steadily: 0.682 after epoch 1, 0.757 after epoch 4, 0.807 after epoch 12, 0.834 after epoch 24.
- **Arm B** plateaued at 0.49–0.55 from epoch 2 onward while its training loss kept falling. That is memorisation without transfer.
- **Main finding:** the notebook's `ingest_lib` exclusion (enveda-np-examples + enveda-180, 183,191 identities) removes every timsTOF spectrum and more than half the data.
  - Report-half MRR is 0.536 with the rule and 0.842 without it, +0.31.
  - On timsTOF queries it is 0.455 against 0.857, +0.40.
  - Other builds that use the same rule should be checked.

## What these numbers are not

- **Not a candidate-pool score.** The candidates here are within-train formula groups: median 28 isomers, mean 60. They are not PubChem windows (median about 11,000), so the numbers are **not comparable** to Pad57's blind 0.808, to FRESHDEV pool MRR or to the leaderboard.
- **Arm A is trained on enveda-180.** Do not use its scorer in an enveda-180 harness.

## Gates (from the pre-registration)

| Gate | Arm A |
|---|---|
| 1. Clearly above random; gap ≤ 15% | **pass** (0.842 vs 0.219; 12.6%) |
| 2. Paired comparison on the same groups against FPNet v7 or Pad57 TriModal | open |
| 3. Exact-hash FRESHDEV screen (pool MRR against V33a, candidate-pool and source checks) | open |
| 4. Review GO, reviewer ≠ builder | open |
| 5. Training code and hashes in git before any dataset upload | pass (c629e27; this report) |

**Fusion caveat.** The notebook recommends "Leader-Safe RRF" with unequal weights (k=30, w_top 0.25, w_mid 0.75). Codex showed in #1483/#1484 that this scheme lets a runner-up overtake a unanimously preferred leader (V39k v1 NO-GO). Any integration must use a consensus-preserving fusion, for example the uniform-weight fix in V39k v2.

## Artifacts

- `arm_A_manifest/` and `arm_B_union/`: `p12_verdict.json` (metrics, epoch history, hashes), `full_*.log` and `export/scorer_config.json`.
- **Weights are not in git** (`export/contrastive_scorer.pt`, 171 MB each). They are kept locally with their sha256:
  - arm A `8680ba140c6d000992d8726a47a61fb6835cffeb7668000c295d06e536c87233`;
  - arm B `6958857f2627132224d5ade557b8288ae7c1dfdd93affaad4410874db82dfeef`.
- **Inputs:** trainset `9423f90e…`, exclusion manifest `0c1b5b28…`.

## Next steps (proposed, nothing started)

1. **Gate 2.** Score the same report-half groups with FPNet v7: fingerprint prediction, then Tanimoto ranking. This is cheap on CPU or Colab.
2. **Gate 3.** Score the FRESHDEV and NP-DEV PubChem pools with arm A's embeddings, alone and fused with V33a's ranks using a consensus-preserving fusion. Report the paired change in pool MRR with a bootstrap 90% interval.
3. **Kaggle runtime check.** The molecule tower needs a 10,407-bit fingerprint for every pool candidate. Embedding the candidates offline could keep the Kaggle CPU time within budget.
