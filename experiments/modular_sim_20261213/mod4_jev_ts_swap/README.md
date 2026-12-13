# Module 4: JEV Rule Attribution, Protected `2↔3` Swap & TypeScript Policy Parity (Exp 06 & 07)

Consolidates:
- Post-`#189` commits from `claude/testcases15k-z4-20261212` (`compare_stage5.py`, `confirm_notebook.py`, `lees_u_vast.sh`, `train_gap.py`, `train_gap_Z4be_mix50.json`)
- Offline TypeScript JEV rule & swap policy (`jev_policy.ts`) + Python reference (`rerank_core_jev.py`) + unit-tested parity check (`test_ts_parity.py`)
- Multi-panel simulator evaluation completing the missing `R3DEV` and `Set V` cells of Experiment 07 alongside Experiment 06

## Simulator Evidence (`mod4_jev_ts_swap_proof.json`)

| Policy / Arm | `U0` (`n=1,162` OOF) | `R3DEV` (`n=750` Class Veto Check) | `Set V` (`n=819` Open Transfer) | Verdict |
| --- | --- | --- | --- | --- |
| **Protected `2↔3` swap (top-1 locked)** | **`+0.00316`** (`[+0.00143, +0.00502]`) | `+0.00111` (Class 3 `+0.00444`; **no veto**) | **`+0.00305`** (`[+0.00122, +0.00509]`) | **PASSES ALL GATES** |
| **Unshielded JEV top-25 rerank** | **`+0.02059`** (`[+0.01147, +0.03000]`) | `-0.00288` (**Class 1 veto `-0.03016`**) | `-0.00501` (`[-0.01600, +0.00609]`) | **Requires rank-1 / library shield** |
| **Python ↔ TypeScript (`jev_policy.ts`)** | `1,511 / 1,511` synthetic + `200 / 200` real `U0` exact match (`0` divergences, `3,903` audit events) | — | — | **100% deterministic parity** |

**Shapley Explainability (`U0` → `R3DEV` / `Set V`):** On `U0`, `bond_energy` contributes `+0.01504` Shapley ΔMRR@25 and `neutral_loss` `+0.00433`, whereas on `R3DEV` Class 1 unshielded `bond_energy` + `mass_and_adduct` displace known spectral-library leaders (`-0.03016`), proving why rank-1 protection (`2↔3` lock or early library shield) is essential.

## Exact Reproduction on `node2` (Persistent Disk Inputs)

All panel frames and SHA-256 hashes are frozen on persistent disk at `/media/knight2/claude-data/knight1/modular_sim_inputs_20261213/` (documented in `sim_inputs.json`; zero `/dev/shm` dependencies and zero closed holdout labels in Git). To recompute `mod4_jev_ts_swap_proof.json` from scratch or verify byte-level metric parity:

```bash
ssh node2 "python3 <repo>/experiments/modular_sim_20261213/mod4_jev_ts_swap/generate_proof.py --verify"
```
