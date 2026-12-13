# Module 5: Stage-Explainability Instrumentation, Champion-Promote Gate & Set-V Calibration

Extracts clean modular Python tools from three CI-blocked PRs (`#169`, `#179`, `#184`) without unreviewed notebook blobs:
- `claude/tb-ladder-20261210` / PR `#179`: `instrument.py`, `cell_docs.py`, `eval_cells.py`, `eval_panel.py`, `test_eval.py` (per-cell runtime telemetry & stage documentation)
- `claude/l2pc-20261209` / PR `#169`: `casmi_champion_promote.py` + `gpu_werkplan/` (paired-bootstrap + shuffled-twin statistical promotion gate, never auto-submits)
- `claude/v39grok-gpu9h-179696658319894` / PR `#184`: `notebooks/v39grok_gpu9h/{README.md,build.py}` (modular 9h GPU builder)
- Simulator calibration & statistical gate proof on Set `V` (`n = 819`, shards 00–08): `kalibratie.py` + `mod5_champion_gate_proof.json`

## Simulator Evidence (`mod5_champion_gate_proof.json`, Set V `n = 819`, E5 baseline `0.53707` → LB `0.385`)

| Arm | Set V MRR@25 | ΔMRR@25 (`%`) | Paired 95% CI | Shuffled-Twin Null 95% CI | Calibrated LB Forecast | Gate Verdict |
| --- | ---: | --- | --- | --- | --- | --- |
| **Arm `T` (`2↔3` locked)** | `0.53972` | **`+0.00265` (`+0.49%`)** | `[+0.00081, +0.00448]` | `[-0.00346, +0.00041]` | `0.386 ± 0.020` | **PASS** |
| **Arm `B` (early-gated `1↔2`)** | `0.54806` | **`+0.01099` (`+2.05%`)** | `[+0.00183, +0.02015]` | `[-0.01284, +0.00549]` | `0.392 ± 0.020` | **PASS** |
| **Arm `C` (broad neural rerank)** | `0.54814` | `+0.01107` (`+2.06%`) | `[-0.00561, +0.02798]` | `[-0.02108, +0.01264]` | `0.392 ± 0.020` | **REJECT (`CI_low < 0`)** |
| **Arm `F` (broad combined)** | `0.55140` | `+0.01433` (`+2.67%`) | `[-0.00210, +0.03112]` | `[-0.00597, +0.02697]` | `0.395 ± 0.020` | **REJECT (`CI_low < 0`)** |

## Exact Reproduction on `node2` (Persistent Disk Inputs)

All panel frames and SHA-256 hashes are frozen on persistent disk at `/media/knight2/claude-data/knight1/modular_sim_inputs_20261213/` (documented in `sim_inputs.json`; zero `/dev/shm` dependencies and zero closed holdout labels in Git). To recompute `mod5_champion_gate_proof.json` from scratch or verify byte-level metric parity:

```bash
ssh node2 "python3 <repo>/experiments/modular_sim_20261213/mod5_champion_gate/generate_proof.py --verify"
```
