# Driver changelog and attribution: final submission notebook

This file is the attribution record for every change to `casmi_final.py`, `make_final_notebook.py` and `submit_own.py`. `make_final_notebook.py` places the newest entries automatically in every generated notebook, in the cell "Attribution and changelog". Each entry gives the date, the author or agent, the change, the reason, the pre-registration in `docs/AUDIT_2026-11-19.rst` and the evidence.

| Date | Author / agent | Change | Reason | Pre-registration | Evidence |
|---|---|---|---|---|---|
| 2026-11-19 | Claude (Opus 5.5) | `casmi_final.py`: config-driven driver around the frozen numerical and fragment contracts; V4 library gate; GPU library kernel | V4 route (large library + trust) | AUDIT "V4" | LB 0.263; byte parity with the V4 notebook |
| 2026-11-21 | Claude (Opus 5.5) | Lazy evaluation per molecule (`base`/`full`, LOOKAHEAD 6) | Rerun timing: 40% faster | AUDIT "lazy driver" | Byte-identical to V5 |
| 2026-11-21 | Claude (Opus 5.5) | `--pop` documentation prior, `w_pop` 0.15, `final_score` V5 form | V5 prior | AUDIT "popdev" | LB V5 0.284 |
| 2026-11-21 | Claude (Opus 5.5) | `--winner` override on the same rankers (e.g. R+fp+V4) | Run the pre-registered runner-up without new code | AUDIT "V8 amendment 3" | V8 commit passed |
| 2026-11-21 | Claude (Opus 5.5) | `make_final_notebook.py --own-only`: zero-trust guard (stops on foreign inputs or `pool_popularity.csv`) | Owner decision on zero-trust | AUDIT "Owner decision zero-trust" | V6/V7 commits with guard |
| 2026-11-21 | Claude (Opus 5.5) | `--pop-kernel`: own NCBI prior; prefers `casmi26-own-prior-fast` (v2) | Own prior replaces the third-party one | AUDIT "Own prior v2" | popdev-own v2: rule passed; LB V9 0.313 |
| 2026-11-21 | Codex (gpt-6.2-astra) | V6 notebook R+fp+V4, own assets only (built separately by Codex) | Robust ranker variant | `docs/V6_OWN_ROBUST_RFP_2026-11-21.rst` | LB V6 0.298 |
| 2026-11-21 | Claude (Opus 5.5) | `submit_own.py`: submission with log gates (commit mode, winner, all molecules, prior yes/no, no pandas, no traceback, zero-trust, < 5 per day) | Safe submission, also by other agents | AUDIT "V7 pre-registration" | V6/V7 submitted by zcode via these gates |
| 2026-11-22 | Claude (Opus 5.5) | `--expansion`, `--parent-prior`, `--parent-prior-delta`: T9 NP-expansion candidates in every mass window; expansion pop = pop(parent) − δ | Class 3 (novel) reachable | AUDIT "T9 phase 2" | DEV: ΔLB +0.066; parity without expansion = identical SHA to V9 |
| 2026-11-22 | Claude (Opus 5.5) | `--expansion-gate`: E1c, expansion only when the catalogue's max dmax is below the gate | Limit class-1 dilution | AUDIT "Slot plan 22-11" | DEV: ΔLB +0.068 |
| 2026-11-22 | Claude (Opus 5.5) | `--pubchem-layer`, `--pubchem-k`, `--pubchem-ppm`: X7 PubChem channel (own 102.8M layer, FPNet prefilter, top K) | Close the gap to the public PubChem pool | AUDIT "X7" | Exec test running |
| 2026-11-22 | Claude (Opus 5.5) | X7 OOM fix: probability-Tanimoto from on-bit indices without the dense fingerprint cache; shard LRU 4→2; windows > 30k capped to the best-documented 30k | Exec test X7 died with SIGKILL (`_fp4096` cache of tens of GB) | AUDIT "X7" | New exec test |
| 2026-11-22 | Claude (Opus 5.5) | `make_final_notebook.py`: attribution cell with this changelog and the active flags in every notebook | Owner: clear attribution of notebook code changes | – | This file |

| 2026-11-23 | Claude (Opus 5.5) | `--r1-theta`, `--formula-reorder`: R1 (expansion candidate takes rank 1 only if its score beats the catalogue leader by more than θ) and T4 (same-mass blocks in ranks 2–25 keep their slots; members re-sorted by 1/(3+r)+0.5/(3+r_fp); skipped when catalogue dmax ≥ 0.9) | Field techniques T5/T4 (chapters 88–89), owner "follow the proposal" | AUDIT "R1/T4" | DEV `casmi26-t9-r1`; parity without the flags: `casmi26-parity-r1t4` (SHA must equal V12) |
| 2026-11-23 | Claude (Opus 5.5) | `--t2-k`, `--t2-two-step-top`, `--t2-ppm`: T2 query-conditioned bidirectional derivatization (43 mass-checked tailoring transforms from `t2_regen.py`) on the top-k library analogs; products as expansion candidates with parent prior pop(analog) − δ; `t2_regen.py` embedded only when the flag is set | Chapter 88 T2; T2u (DEV panels) | AUDIT "T2u" | DEV `casmi26-t2u-analysis`; parity without the flag |
| 2026-11-23 | zcode (GLM 5.4), takeover of Claude's H1 chain (bus #196) | `--pubchem-popw`, `--pubchem-k2`: H1 amendment. With both > 0 the PubChem candidates are the top `--pubchem-k2` by z(fp) + popw·pop instead of the FP-only top `--pubchem-k`; same rule as `harness_t9.py --pubchem-popw`. Unparsable SMILES get fp −1 (as in the harness). Default 0 = X7 unchanged | M1: the FP-only prefilter loses ~12 pp recall@150 against fp+pop | AUDIT "H1 amendment" | DEV `casmi26-h1-analysis` (rule ≥ +0.011); parity without the flags: `casmi26-parity-h1` (SHA must equal V12 `0b8ac104`) |
**Rules.**

- No change to the driver without a line here.
- A change that affects the output of existing configurations also requires a parity test. The configuration without the new flag must give a byte-identical submission SHA.
- Frozen contracts (`numeric_contract.py`, `fragment_contract.py`) are never changed.
