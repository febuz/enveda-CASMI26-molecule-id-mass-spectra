# Module 3: Cat27 (G27) Soft Cross-Root Taxonomy & Domain-Shift Explainability (Exp 08)

Extracts and modularizes the Cat27 / G27 research components trapped in conflicting PR `#183` (`claude/tb-531-ours-l2tims-owner-waiver`) and completes **Experiment 08** across open panels `U0`, `R3DEV`, and `Set V`.

## Simulator Evidence (`mod3_cat27_soft_proof.json`)

1. **Root Identification Accuracy (`U0`, disjoint 44,817-spectrum G27 classifier):**
   - `Mass + Adduct` top-1: **`48.57%`** | `Spectrum + Metadata` top-1: **`52.42%`** | `E5 rank-1 leader` top-1: **`93.92%`**.
2. **Soft G27 Posterior Reranking (`ΔMRR@25` vs E5):**
   - **`U0` (`n = 1,162` OOF):** `mass_adduct` `+0.00107` (`[-0.00069, +0.00309]`); `spectrum+pool` `-0.00100` (`[-0.00364, +0.00152]`).
   - **`R3DEV` (`n = 750` views):** `-0.00049` overall (`Class 1: -0.00111`, `Class 2: -0.00086`, `Class 3: +0.00020`; **zero class vetoes**).
   - **`Set V` (`n = 819` open):** `+0.00050` (`[-0.00091, +0.00221]`).
3. **Explainability & Domain-Shift Value:**
   - `75.85%` (`Set V`), `79.70%` (`R3DEV`), and `85.44%` (`U0`) of wrong first places **already share the true G27 root**.
   - True-root oracle headroom on `Set V` is **`+0.05027` (`+9.36%`) unlocked** and **`+0.01769` (`+3.29%`) top-1 locked**.
   - Exposes the chemistry shift between `U0` (`74%` of deficit in `n_heterocycle`, `halogenated`, `organosulfur`) and `R3DEV` / `Set V` (dominated by `phenolic`, `terpenoid`, `steroid`, `oligosaccharide`), and reconciles Manuscript Ch. 9 (`1,128 = 652 + 476`: 1 of 653 `metric_key` top-1 matches differs in SMILES tautomer G27 assignment).

## Exact Reproduction on `node2` (Persistent Disk Inputs)

All panel frames and SHA-256 hashes are frozen on persistent disk at `/media/knight2/claude-data/knight1/modular_sim_inputs_20261213/` (documented in `sim_inputs.json`; zero `/dev/shm` dependencies and zero closed holdout labels in Git). To recompute `mod3_cat27_soft_proof.json` from scratch or verify byte-level metric parity:

```bash
ssh node2 "python3 <repo>/experiments/modular_sim_20261213/mod3_cat27_soft/generate_proof.py --verify"
```
