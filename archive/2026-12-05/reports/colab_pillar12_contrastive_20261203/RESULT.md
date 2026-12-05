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
| train/report gap | – | 12.6% (not informative, see diagnostic) | 44.8% |

- **Arm A** improved steadily: 0.682 after epoch 1, 0.757 after epoch 4, 0.807 after epoch 12, 0.834 after epoch 24.
- **Arm B** plateaued at 0.49–0.55 from epoch 2 onward while its training loss kept falling. That is memorisation without transfer.
- **What the raw numbers seemed to show:** arm A beats arm B by +0.31 on the report half and by +0.40 on timsTOF queries. **The diagnostic below shows that this difference is an evaluation artefact and does not measure spectrum matching.**

## Diagnostic: elimination shortcut (added after the run)

**The problem.** Only the 3% `fpval` identities are held out. In arm A, every other candidate in a report group was a training positive, so the query is often the only *untrained* structure in its group. A model can find it by elimination, without reading the spectrum. In arm B, the 183k enveda identities are untrained too, so the shortcut is mostly unavailable.

**The baseline.** `experiments/colab_pillar12_contrastive_20261203/diag_p12_shortcut.py` (sha `332d3908…`, Colab CPU, no model) uses the exact same groups. It reproduces n = 3,652 and 2,630 and the same random baselines. It ranks untrained candidates first, in random order. Output: `p12_shortcut_diag.json`.

| Report half, MRR@25 | Random | Elimination, no spectrum | Model | Model − elimination |
|---|---|---|---|---|
| Arm A, all (3,652) | 0.219 | **0.766** | 0.842 | +0.076 |
| Arm A, timsTOF (2,630) | 0.170 | **0.728** | 0.857 | +0.128 |
| Arm B, all | 0.219 | 0.310 | 0.536 | +0.226 |
| Arm B, timsTOF | 0.170 | 0.190 | 0.455 | +0.265 |

- **Shortcut size.** In arm A, 46% of report queries (39% of the timsTOF queries) are the only untrained member of their group. In arm B it is 12% (timsTOF 0.9%).
- **Conclusion 1.** The arm A − arm B difference (+0.31 / +0.40) is fully explained by the elimination gap (+0.46 / +0.54). The internal metric **cannot** say which arm matches spectra better.
- **Conclusion 2.** Gate 1 is therefore **not informative**. The train/report gap compares an evaluation that allows the shortcut with one that does not, since in the train probe every candidate is trained.
- **What remains.** Removing all timsTOF data, as the notebook's `ingest_lib` rule does, is still hard to defend on domain grounds. But **the size of any benefit is unproven.**
- **Next measure.** Only a screen on candidates **neither arm has trained on** decides this. That means PubChem pools (FRESHDEV and NP-DEV, gate 3), or groups restricted to held-out molecules.

## What these numbers are not

- **Not a candidate-pool score.** The candidates here are within-train formula groups: median 28 isomers, mean 60. They are not PubChem windows (median about 11,000), so the numbers are **not comparable** to Pad57's blind 0.808, to FRESHDEV pool MRR or to the leaderboard.
- **Arm A is trained on enveda-180.** Do not use its scorer in an enveda-180 harness.

## Gates (from the pre-registration)

| Gate | Arm A |
|---|---|
| 1. Clearly above random; gap ≤ 15% | numerically met, but **not informative**: elimination alone gives 0.766 (see diagnostic) |
| 2. Paired comparison on the same groups against FPNet v7 or Pad57 TriModal | dropped: biased in favour of the bi-encoder in these groups |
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
- **Storage.** The 342 MB of weights on the laptop conflict with the "MacBook only code" rule. After review they should move to Drive or a private Kaggle dataset. Nothing has been uploaded.

## Next steps (proposed, nothing started)

1. **Gate 3 first.** Use arm A (and arm B) as a reranker of V33a's top 100 on FRESHDEV and NP-DEV, where candidates are unseen PubChem structures. Fuse with uniform-weight RRF, which is consensus-preserving like V39k v2. Report the paired change in pool MRR against V33a with a bootstrap 90% interval. This needs the pool harness, which lives on node2/Kaggle.
2. **A fair internal check.** Restrict the groups to held-out molecules only, which both arms have never seen. Groups get small, but the shortcut disappears.
3. **Gate 2 within these groups is biased** in favour of the bi-encoder, so it is dropped as a decision criterion.

## Gate 3: FRESHDEV top-60 proxy (2026-12-04, gemini's script, run by Claude)

- **Script:** `gate3_freshdev_screen.py` (gemini, sha `45edc451`, unchanged).
- **Inputs:** proxy `v35_base.parquet` (`fee11bf7`): 600 groups, 300 query keys, all in the manifest (leak check passed), **0 timsTOF query spectra**.
- **Run:** Colab CPU, about 10 min. Outputs in `gate3/`.
- **Reference:** P1 = V26e sc + BIO5 (W_COMP 0.332), labelled "V33a" in the script. It is a proxy whose parity with node2 was only partial.

Paired against P1, W_COMP difference [90% interval]:

| Fusion (uniform RRF, k=30) | Arm A (manifest) | Arm B (notebook rule) |
|---|---|---|
| w = 0.25 | +0.0097 [+0.0019, +0.0176] | +0.0003 [−0.0078, +0.0089] |
| **w = 0.50 (primary)** | **+0.0017 [−0.0098, +0.0135]** | +0.0055 [−0.0055, +0.0169] |
| w = 1.00 | −0.0029 [−0.0186, +0.0130] | −0.0096 [−0.0255, +0.0075] |
| P12 alone | −0.090 | −0.082 |
| Gemini's pre-registered verdict | **INCONCLUSIVE** | NO-GO (lo90 ≤ −0.005 at every w) |

- **By class:** class 2 loses at every w (arm A: −0.006, −0.044, −0.082) and class 3 gains (+0.019 to +0.025).
- **A vs B:** no difference can be shown. FRESHDEV has no timsTOF queries, so the timsTOF question cannot be tested here.
- **Strongest result:** arm A at w = 0.25 has lo90 +0.0019. That narrowly misses the "strong" threshold (> +0.002), and it is one of six chances.

**Elimination control** (`diag_gate3_elimination.py`, sha `d32ad8fe`, descriptive only):
- A ranking with no spectrum that puts candidates which are not P12 training identities first gives **+0.023 [+0.011, +0.036]** against P1 on its own, and +0.025 fused at w = 0.5. That is more than P12 achieves.
- **Caution:** this may be a FRESHDEV construction artefact. The FRESHDEV queries are themselves held-out train identities.
- **Alias check needed:** 24 of 496 labels have a `cand_key` that *is* a non-manifest train identity. These are possibly aliases of held-out identities, which AGENTS.md requires to be excluded.

**Conclusion:**
- P12 is not ready for a submission slot. The primary arm is inconclusive.
- P12 adds less on this proxy than a trivial "not a training identity" prior.
- Next steps, if pursued:
  1. the alias check on the 24 labels;
  2. testing whether a not-a-training-identity prior is LB-safe, which depends on whether hidden test answers can be train identities;
  3. the timsTOF-relevant evaluation, which this proxy cannot provide.
