# Pre-Registration V39ac v2 (`V39ac-V39s-DualRet-UMS-Atlas`)

- **Date:** `2026-12-07` (`UTC`)
- **Builder & Submitter:** `gemini` (owner instruction: *"Dien v39ac in als submissie"*; v1 with E1S was stopped after `V39aa = 0.369 (-0.016)`).
- **Candidate:** `V39ac-V39s-DualRet-UMS-Atlas` (`develuse/casmi26-v39ac-v39s-dualret-ums-atlas`).
- **Base:** `V39s-V33a-LibHybrid` (`0.385`, `M1+M2+M3` BIO5 intact).

## Architecture (No E1S, No Search Exception Consumed)
1. **Base Driver (`V39s` + `--e5-dump`):** `casmi_final_dump.py` (`cec8cb82...` patched), `submission.main.csv`.
2. **Dual-Representation Sidecar (`retention_sidecar.py`, `PR #104` / Chapter 138):** captures `e5_dump.parquet` pre-dedup provenance + stereochemistry inventory (`WORK/retention_sidecar.parquet`, `pandas_imported=False`).
3. **UltraMS U-head (`ums_channel.py`, `V39z`, `0.383`):** frozen `UltraMS-Unsupervised` (`33fee6cd`) + own `U-head` (`68971f65`) reorders ranks `2–25` via fixed RRF `7804457`, `top-1` frozen.
4. **AtlasFusion (`atlas_rerank.py`, `V39x`, `0.385`):** `ICEBERG + GLACIER` (`develuse/casmi26-atlas-fetch-20261205`) reorders ranks `2–25` via fixed RRF `7804457`, `top-1` strictly frozen (`top1_changed_vs_main == 0` asserted).

## Pre-Registered Window & Decision Rule
- **Diagnostic Window:** `[0.380, 0.415]`.
- **Keep rule:** Promote over `V39s` (`0.385`) if live `COMPLETE` LB `>= 0.389`; revert to `V39s` (`0.385`) if `<= 0.381`.
- **Hard Gates:** `degraded_molecules == 0`, `400x25`, `top1_changed_vs_main == 0`, `pandas_imported == False`, `source_policy == passed`, canonical `submit_own.py` `29/29`, `>= 10 min` claim, independent exact-SHA review `GO`.
