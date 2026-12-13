# Module 1: Precursor Metrology, Signed-PPM Calibration & Discordant Mass-Anchor

Consolidates modular metrology components from:
- `codex/dapson-mass-anchor-handoff-20261209` (`experiments/dapson_pool_repair_20261208/`)
- `claude/l2pc-20261209` / PR #169 (`experiments/cap0385_l2pc_20261209/v3_signed_ppm/`)

## Simulator Evidence (`mod1_metrology_proof.json`)

| Panel / Cohort | N | Metric / Diagnostic | Measured Outcome |
| --- | ---: | --- | --- |
| **U0 (released timsTOF)** | 1,162 | Signed precursor residual median (99% band) | `+2.16 ppm` (`[-1.90, +4.29 ppm]`), `0/30` pool misses with `|ppm| > 10` |
| **U0 (post-retrieval rerank)** | 1,162 | Signed `-2.0 ppm` vs unsigned `|ppm|` ΔMRR@25 | `-0.00014` (`95% CI [-0.00043, +0.00001]`) — neutral because same-formula isomers tie on `ppm` |
| **R3DEV (classes 1/2/3)** | 750 | Post-retrieval ΔMRR@25 & class-veto check | `0.00000` (`veto_triggered_0005 = false`) |
| **Set V (shards 00–08)** | 819 | Post-retrieval ΔMRR@25 | `0.00000` (baseline `0.53707`) |
| **C1-01 (Dapsone discordant)** | 5 spectra | Stage-1 naive median vs instrument-precision anchor | `-220.401 ppm` (pool miss) → **`-0.005 ppm`** (`248.061948 Da`, pool admitted) |

**Explainability conclusion:** Precursor metrology and signed-ppm priors act at **Stage-1 candidate retrieval** (rescuing multi-instrument discordant queries such as C1-01 Dapsone where 3 nominal QQ spectra at `247.0000` pull the naive median out of the 10 ppm window), whereas post-retrieval ppm reranking cannot separate same-formula isomers (which account for 88.8% of the Set-U deficit).

## Exact Reproduction on `node2` (Persistent Disk Inputs)

All panel frames and SHA-256 hashes are frozen on persistent disk at `/media/knight2/claude-data/knight1/modular_sim_inputs_20261213/` (documented in `sim_inputs.json`; zero `/dev/shm` dependencies and zero closed holdout labels in Git). To recompute `mod1_metrology_proof.json` from scratch or verify byte-level metric parity:

```bash
ssh node2 "python3 <repo>/experiments/modular_sim_20261213/mod1_metrology/generate_proof.py --verify"
```
