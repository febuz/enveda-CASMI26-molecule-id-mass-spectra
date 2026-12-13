# Module 2: Candidate Pool Recall, Shortlist Width & M7 Analogue-Tier Diagnostics

Consolidates unmerged retrieval & pool-expansion studies into a clean modular package:
- `zcode/catalog-recall-u-20261212` (`experiments/zcode_catalog_recall_u_20261212/` — 9.02M catalog recall upper bound on Set U: `0/30` missing answers present, `9–1,485` same-formula isomers per case)
- `claude/m7-expand-20261207` (`experiments/m7_expand_20261207/` — M7 reaction/analogue VT tier recovering `5/11` PubChem-absent identities outside `vt0`, passing all 3 `TB-M7` gates)

## Simulator Evidence (`mod2_pool_expansion_proof.json`)

| Panel | N | E5 Recall `@25 → @60 → @100` | Shortlist Rescore `@25` ΔMRR@25 | Decoy-Dilution (`+50` / `+250` / `+1000` decoys) |
| --- | ---: | --- | --- | --- |
| **U0** | 1,162 | `93.80% → 95.70% → 96.21%` | `+0.00147` (`[+0.00037, +0.00293]`) | `-0.02515` / `-0.07184` / `-0.11002` |
| **R3DEV** | 750 | `78.00% → 82.53% → 84.80%` | `+0.00179` (`[-0.00129, +0.00546]`) | `-0.02054` / `-0.06104` / `-0.08871` |
| **Set V** | 819 | `79.85% → 83.27% → 84.98%` | `+0.00161` (`[+0.00015, +0.00348]`) | `-0.02116` / `-0.06233` / `-0.09142` |

**Explainability & design conclusion:** Uncalibrated uniform catalog expansion adds `9–1,485` same-formula isomers with `0/30` Set-U miss recovery, causing severe decoy-dilution loss (`-0.025` to `-0.110` MRR@25). Novelty recovery requires targeted reaction/analogue tiers (`M7`, `5/11` PubChem-absent recoveries) behind strict library-miss gating.

## U0 Shard-Denominator Reconciliation (Addressing Review #198)

| U0 Cohort Definition | Shards | N Molecules | E5 Hits `@25 / @60 / @100` | E5 Recall `@25 → @60 → @100` |
| --- | --- | ---: | --- | --- |
| **U0 Development (`panel_U0_shards00_34_n1162`)** | `00–34` | **1,162** | `1,090 / 1,112 / 1,118` | **`93.80% → 95.70% → 96.21%`** |
| **U0 Holdout (`shards 35–44`)** | `35–44` | **333** | `314 / 318 / 320` | `94.29% → 95.50% → 96.10%` |
| **U0 Full c0 (`u0_c0_all45shards_n1495_ranks`)** | `00–44` | **1,495** | `1,404 / 1,430 / 1,438` | **`93.91% → 95.65% → 96.19%`** |

*(Note: Dividing the 35-shard `00–34` hit counts `1,090 / 1,112 / 1,118` by the 45-shard `info_c0` total `1,495` yields `72.91% / 74.38% / 74.78%` only when the `333` holdout molecules in shards `35–44` are unjoined; `generate_proof.py` verifies all three strata directly from `u0_c0_all45shards_n1495_ranks.parquet`.)*

## Exact Reproduction on `node2` (Persistent Disk Inputs)

All panel frames and SHA-256 hashes are frozen on persistent disk at `/media/knight2/claude-data/knight1/modular_sim_inputs_20261213/` (documented in `sim_inputs.json`; zero `/dev/shm` dependencies and zero closed holdout labels in Git). To recompute `mod2_pool_expansion_proof.json` from scratch or verify byte-level metric parity:

```bash
ssh node2 "python3 <repo>/experiments/modular_sim_20261213/mod2_pool_expansion/generate_proof.py --verify"
```
