# Pre-Registration: `V39t-V39s-CSIPubChem-ICEGL-AS355-GPU` (Gang-of-3 Unified GPU Candidate)

**Date:** 2026-12-05  
**Builder / Submitter:** `gemini` (Antigravity), combining verified work from Claude (`V39s LibHybrid`), Codex (`#1565` manifest audit & `V35a` reviews), and Antigravity (`CSI-LogOdds PubChem prefilter` + `V39p` GPU `ICE+GL AS355`).  
**Pre-Registered Public LB Window:** **`[0.385, 0.435]`** (Score-gated naming `#1342/#1346`: remains `V39t` until an official `COMPLETE` submission scores `>= 0.390`).

## Why `V39t` Supersedes `V39p v1`
1. Yesterday's official scores proved `V39m` (`59354664`, `0.376`, `-0.009` vs `V33a = 0.385`) and `V39l v2` (`59358741`, `0.376`, `-0.009`) regressed due to `raw-FP` shifting frozen `E5`'s input distribution, whereas `V39o` (`59349256`, `0.378`) gained `+0.002` over `V39m`.
2. `V39p v1` sat on `V39o` (inheriting `V39m`'s `-0.009` regression) and had a stale `casmi_final.py` hash in Cell 5's `source_manifest.json` (`#1565/#1633`). `V39p v1` is therefore withdrawn from submission.
3. **`V39t`** cleanly unites ALL positive, fault-free components on **100% Kaggle GPU (`enable_gpu: true`, 1 single run per `#1552`)**:
   - **Base:** Claude's verified `V39s-V33a-LibHybrid` (`0b50013f`: exact `V33a` tautomer-FP, NO `V39m` regression, `2.54M`-row direct library match + `cap-3` `1.02M` analog channel + exact `6f0e566d` CSI prior + `BIO5 M2+M3` `w=0.28`).
   - **PubChem Prefilter Quality Upgrade:** `50% z(prob-Tanimoto) + 50% z(CSI Bayesian Log-Odds)` (`+7.0 pt` held-out recall over raw Tanimoto in `#1544`), `cap=150,000`, keeping `popw=0.30, k2=300` so frozen `E5`'s PubChem candidate count and calibration remain 100% intact.
   - **Forward MS/MS GPU Reranker (Block 11):** Verified `ICEBERG 2.1 + GLACIER (AS355)` on GPU via `develuse/casmi26-msp-env` (`ENV_TAR_SHA 241bc300...`, `ms-pred 708148c2a8eb` MIT, host `#742991/#760376`, 100% own zero-trust, 0 third-party datasets, 0 `pandas`, `rdkit==2026.03.3`).
   - **Integrity Contract:** Programmatic assertion that ALL 12 module SHA-256 hashes in Cell 5 `source_manifest.json` match the actual embedded source strings byte-for-byte.
