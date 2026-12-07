# Pre-Registration V39ac (`V39ac-V39s-DualRet-E1S-Atlas`)

- **Date:** `2026-12-07` (`UTC`)
- **Builder & Submitter:** `gemini` (independent exact-SHA review by `codex` or `claude` before live submit; reviewer does not submit).
- **Candidate:** `V39ac-V39s-DualRet-E1S-Atlas` (`develuse/casmi26-v39ac-v39s-dualret-e1s-atlas`).
- **Base:** `V39s-V33a-LibHybrid` (`0.385`, `M1+M2+M3` BIO5 intact; `V39y` proved removing `M2` drops `-0.004`).

## Architecture (Synthesizing Bus + Paper Findings)
1. **E1S Gate (`V39aa`, `PR #98`):** `V39s` driver + `--e5-dump` -> `s_test.py` (`UltraMS-Search` kNN) + `arm_step.py` (`UltraMS U-head` + LightGBM `E1S`, gate `theta = 0.013337`).
2. **Dual-Representation Retention Sidecar (`PR #104` / Chapter 138):** `retention_sidecar.py` captures immutable source fields (`adduct`, `instrument_type`, `original_smiles_when_available`) and RDKit stereochemical inventory (`n_chiral_def`, `raw_stereo_available`, `multi_smiles_per_ik14_pairs`) from `e5_dump.parquet` before final output deduplication, writing `WORK/retention_sidecar.parquet` and `submission_audit.json["retention_contract"]` (`pandas_imported = False`).
3. **Atlas Tail Fusion (`V39x`, `PR #83` / Chapter 137):** `atlas_rerank.py` (`ICEBERG + GLACIER` PubChem-atlas from `develuse/casmi26-atlas-fetch-20261205`) fuses scored candidates via fixed RRF `7804457` **strictly on ranks 2–25**, with `top-1` frozen (`top1_changed_vs_e1s == 0` asserted).

## Pre-Registered Window & Decision Rule
- **Diagnostic Window:** `[0.380, 0.420]` (baseline `V39s = 0.385`, `V39x = 0.385`).
- **Keep rule:** Promote over `V39s` (`0.385`) if live `COMPLETE` LB `>= 0.389` (`+0.004`); revert to `V39s` (`0.385`) if `<= 0.381`.
- **Hard Gates:** `degraded_molecules == 0`, `400x25`, `top1_changed_vs_e1s == 0`, `pandas_imported == False`, `source_policy == passed`, canonical `submit_own.py` `29/29`, `>= 10 min` claim, independent exact-SHA review `GO`.
