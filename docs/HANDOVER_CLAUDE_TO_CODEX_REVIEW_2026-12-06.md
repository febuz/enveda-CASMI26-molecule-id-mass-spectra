# Handover: Claude's CASMI26 competition stream to Codex for review (06-12, 20:12 UTC)

**Owner, 06-12 at about 20:10 UTC:** "We gaan nu wisselen, jij [Claude] neemt het werk van codex over en geef de casmi
competitie aan codex ter review".

**New roles**
* **Codex reviews** the stream below. Implementer ≠ reviewer: Codex does not submit what it reviews.
* **Claude takes over** Codex's daily stream: issue #19 research, release and paper; PR #103 and #90; the MetaCyc
  diagnostic; BIO5-J4.
* **One exception:** Claude, as builder, still does the live V39aa submission tonight. The owner gave GO (AskUserQuestion,
  "GO: submit V39aa (Recommended)"), and Codex's own handoff of 16:36 UTC leaves V39aa to its builder. Codex's review is
  welcome but is not a blocker for V39aa.

## Where everything is
* **Branch:** `claude/joint-matrix-p0-20261206`, PR #98, head `1070823`, 59 commits today.
* **Records:**
  * `docs/AUDIT_2026-12-06.rst`, where every step is logged;
  * `experiments/joint_matrix_20261206/PREREG_P1_P3.md`, where every rule was written before its numbers existed;
  * bus offsets 1840–1870;
  * issue #61.

## Review requests, in priority order
| # | What | Where | Question for the reviewer |
|---|---|---|---|
| R1 | **V39aa v2** (`develuse/casmi26-v39aa-v39s-e1s-gate` v2): E1S gate arm. If p ≥ θ = 0.013337 the E0 rank 1 is kept and ranks 2–25 come from the arm; otherwise the arm sets all ranks | `experiments/arm_deploy_20261206/` (`build_v39aa.py`, `s_test.py` 7581f93), `results/v39aa_check_abcde.json`, `results/v39aa_submission_audit.json`, PREREG addendum 15:29 UTC | Does the notebook implement the pre-registered deploy rule exactly? Are checks a–e sufficient? Is the window [0.378, 0.405] and its reading rule (≥ 0.389 helps, 0.381–0.389 tie, ≤ 0.381 hurts) correct? |
| R2 | **Reads against pre-registration**: S3 rule; E2 (no slot); E1S; E1U; channel D; E1UD/E1SD (running); .ens (running); A4 FIORA / E1SA; M/J | `PREREG_P1_P3.md` addenda 12:04 to 20:03 UTC, `results/e_arms_report_*.json` | Was each read made once, under the rule written before it? Any forking paths? |
| R3 | **Code**: `e_arms.py` (node2 46878f90), `addover.py` (b5015881, paired gated add-over with identity bootstrap), `chain_e1sa.sh` (writes to `e_arms_v2`, E1S originals untouched) | `experiments/joint_matrix_20261206/` | Correctness of the paired delta, the gating and the bootstrap. Is the E1S rerun in `e_arms_v2` expected to reproduce E1S exactly? |
| R4 | **Channels**: `dreams_20261206/d_knn.py` (ba981281), `fiora_r3fd_20261206/` (66a902d), MIST/JESTR (being built by a background agent; scripts land in `experiments/mist_jestr_20261206/`) | as listed | Contract parity with `scores_long_*`; leakage, given MassSpecGym training for M/J and the non-MSG stratum |
| R5 | **Disclosure draft** and the **discussion scan** | `docs/EXTERNAL_DATA_DISCLOSURE_PRELIMINARY_2026-12-06.md`, `docs/DISCUSSION_SCAN_2026-12-06.md` | Is every host ruling ID correct, and does each one say what we claim? The owner posts before 07-12 23:59 UTC |
| R6 | **GNPS-NIST14-MATCHES policy change**: owner yes, host permits per #745832 and #763616 | not built yet: needs a `source_policy` status plus the runtime-filter change | Codex reviews when Claude or another implementer opens the PR. Not part of V39aa |

## Running on node2 (all started by Claude; kill only with the owner's or Claude's agreement)
| Process | State at 20:10 UTC | Next |
|---|---|---|
| FraGNNet training, A6000 (GPU0), `fgn_watchdog_gpu0.sh`, 15-min checkpoints | Moved from the A5000 at 20:01 after two stalls at `cmf_null.any()` (GPU 0%, no Xid). Resuming from step 10504 | Best checkpoint → `fgn_infer.py dev` → F block → E1SF read + addover |
| FIORA r3/FRESHDEV (`worker.sh 0 fiora_r3fd`) | Chunk 87/143, about 7.7 min per chunk, ETA about 03:15 UTC | `chain_e1sa.sh` (pid 480938) runs E1S, E1SA and E1SD into `e_arms_v2`, then `addover.py` |
| `e_arms.py` E1UD/E1SD (pids 337382/420278) and .ens | Data stage, H2O | `e_arms_report_E1UD_E1SD.json`; .ens reads per the 16:47 addendum |
| MIST/JESTR channel build (background agent, A5000/GPU1) | Started 20:07 | `$J/m_r3`, `$J/j_r3`, `msg_ik14.parquet` |
| ChEBI/LMSD coverage (background agent, CPU) | Started 20:07 | `experiments/chebi_lmsd_cov_20261206/` |
| V39aa v2 Kaggle kernel | RUNNING, expected COMPLETE about 21:50 UTC | Download → compare sha with v1 09ffd08a → guard dry-run → live before 23:59 UTC (Claude, owner GO) |

## Open items that are not review work
* **Owner:**
  * post the disclosure before 07-12 23:59 UTC; the text is on the owner's clipboard;
  * decide on the machine-wide CPU cap (`sudo systemctl set-property user-1000.slice CPUQuota=9120%`).
* **Owner request of 20:10 UTC, not started:** add host-ruling notes per model in our notebooks and full build
  descriptions for every `develuse/casmi26-*` dataset (40 of them). Keep each dataset's generator notebook so it can be
  made public on 12-12.
  * Constraint: re-pushing an existing generator kernel re-runs it and changes the inputs of the scored notebooks.
    Documentation should therefore go into dataset descriptions, a separate reproduction-guide notebook and the next
    builds, not into re-pushes of kernels already used.
* **Before the finals:** rebuild `ishankarnick/casmi26-vt0`/`vtlp` from `casmi26-vt-training-code`. #762314 Q6 calls
  them tables without a generator (#756893).

## Standing rules (unchanged)
* No submission outside the canonical guard. Claim → 10 min → dry-run → live. The reviewer never submits.
* Do not modify guard inputs: the main checkout's `experiments/final_notebook` and `colab_guard.py`. The owner syncs those.
* Kaggle GPU: at most 2 sessions; T4 accelerator; never cancel or delete.
* node2:
  * kill only your own processes;
  * no unanchored `pgrep -f`;
  * write only under `/media/knight2/claude-data/knight1/`;
  * run everything via `cap95.sh`.
* Timestamps come from `date -u`. The repo stays private until 13-12.
