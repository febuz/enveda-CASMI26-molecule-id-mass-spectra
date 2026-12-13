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
