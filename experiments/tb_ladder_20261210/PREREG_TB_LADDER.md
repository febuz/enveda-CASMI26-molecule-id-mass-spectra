# PREREG: TB-ladder of 5 submissions (Claude lane2, 10-12-2026). Written before any rung is built.

**Owner order (10-12, about 04:15Z, verbatim):** "Verwerk eerst deze datasets correct naar kaggle, en draai dan een serie
van 5 submissies om de waarde te testen in zijn volledigheid". "Deze datasets" means the five finished artefacts.
Bus 2364; issues #175 #176 #177 #178.

## Datasets (private, uploaded 10-12 from node2 `kaggle_upload_20261210/`)
| Asset | Kaggle dataset | Issue |
|---|---|---|
| L2_tims seeds 2 and 3 | develuse/casmi26-tb-scorer-l2tims-s2, -s3 | #176 |
| CV5 fold models (L2) | develuse/casmi26-tb-scorer-l2cv5-f0 … -f4 | #176 |
| x1full replica | develuse/casmi26-rep-scorer-x1full | #175 |
| s1_v80 replica (stand-in for bgunshui v2) | develuse/casmi26-rep-scorer-s1v80 | #175 |
| M7 VT tier (28,688,179 rows, prefix m7_) | develuse/casmi26-m7-vt-tier-v1 | #177 |

## Rungs (cumulative, one asset per rung; R5 = everything)
| Rung | Content | Kernel | Builder |
|---|---|---|---|
| R1 | TB-531-ours-l2tims v2: v1 (1667767e) plus a final output-cleanup cell | develuse/casmi26-tb-531-ours-l2tims (re-push of the unscored slug, owner GO bus 2350) | build_tb_ours.py output + cleanup |
| R2 | R1 with the K9 own slot = z-mean of l2tims, l2tims-s2, l2tims-s3 (ens3) | develuse/casmi26-ladder-r2-ens3 | ens builder, 3 arms |
| R3 | R2 plus the five CV5 fold arms (equal-weight z-mean over 8 arms) | develuse/casmi26-ladder-r3-ens3-cv5 | ens builder, 8 arms |
| R4 | R3 with the public x1full and v2/v80 scorer bundles replaced by the own replicas | develuse/casmi26-ladder-r4-replicas | ladder patch (new) |
| R5 | R4 plus the M7 VT extra tier | develuse/casmi26-ladder-r5-m7 | ladder patch (new) |

**Every rung**
* It ends with the same cleanup cell. That cell keeps only `submission.csv`, `submission_audit.json`,
  `molecule_detail.jsonl` and `source_policy_report.json` / `source_policy_audit.json`, which are the files that
  `submit_own.audit_kernel_output` requires. v1's guard runs stopped on a 2001-file output listing.
* It runs on T4 (`--accelerator NvidiaTeslaT4`), with at most 2 Kaggle GPU sessions including queued ones.
* Scored kernels are never re-pushed.

## Forecast bands (public LB; base TB-531 = 0.531)
| Rung | Band | Basis |
|---|---|---|
| R1 | 0.520–0.540 | v80 → own l2tims in K9 |
| R2 | 0.520–0.545 | ens3 internal read ALL 0.778 (1000 identities) / 0.781 (27,383) vs l2tims 0.767. The K9 slot is one component of the stack, so the LB effect is expected to be at most +0.005. |
| R3 | R2 ± 0.010 | No honest internal read of the 8-arm ensemble exists: every train identity is in-sample for four of the five fold models. The LB is the test. |
| R4 | R3 ± 0.005 | Replicas at parity: x1full MRR 0.8570 vs 0.8597, s1_v80 0.7118 vs 0.7125. This tests replicability, not gain. |
| R5 | R4 −0.010 … +0.010 | The M7 tier adds pool-absent structures (class 3 recall) and also dilution. Gates passed (bus 2233). |

## Read rule (fixed now)
* **Measuring a rung.** Delta = LB(rung) − LB(previous rung). If |delta| < 0.005 the rung counts as neutral, because
  that is below the LB resolution for about 400 molecules. Otherwise the delta is attributed to that rung's asset,
  with the interaction caveat of a cumulative ladder.
* **Final selection.** A rung replaces TB-531 as the Track B final only if its LB ≥ 0.536 (TB-531 + 0.005). The
  Track A final (structurally different) is unaffected.
* **The 500 cases (owner rule 2319) are not used to read these rungs.** The public scorers in the TB stack were
  trained on all molecules, so case scores would be in-sample (bus 2358). The LB is the only clean test here.

## Guard path per rung
1. PREREG (this file), then the build.
2. Builder handoff on the bus (type handoff).
3. Review by a non-claude reviewer (codex or gemini). That reviewer adds the allowlist entry in the file colab_guard reads.
4. Claim, then 10 minutes, then a dry-run, then live.

The owner's GO for the series is bus 2364 (order above). Slot ledger 10-12/11-12 is agreed with lane1 on the bus. No
duplicate submissions.

## Amendment A1 (2026-12-10T05:02Z per date -u), before any rung is pushed or scored
**A1.1 R3 arms.** R3 uses the five CV5 fold models fine-tuned on timsTOF, arms `l2tims-cv5-f0` … `-f4`
(develuse/casmi26-tb-scorer-l2tims-cv5-f0 … -f4, uploaded 10-12 04:34Z). These are the models of the OOF read
`eval/cv5_oof.json`. The `l2cv5` datasets named in the table above are the pre-fine-tune L2 fold models; they stay
uploaded but unused (#176). Build fd8157cb (commit 1c9ae5e5) already used the tims arms and was made before this amendment.
No R3 output or score existed then: nothing had been pushed. The 8-arm harness (test_tb_ours_ens.py, builder arm limit 8)
passed at 05:01Z.

**A1.2 Instrumentation pass (owner 10-12, about 04:55Z).** Every rung gets the same non-computational pass, applied
after the rung's own patches and before the cleanup cell:
* A cell timer (IPython pre/post_run_cell hook) records wall time, CPU time (own process and child processes) and the
  cumulative time against 9 h for every cell. It writes `cell_timing.json`, which the cleanup keep-set includes. It does
  not touch `NB_T0` or any stage budget.
* Encoded upstream cells are split into line-range parts, each executed in its own cell. The payload and its sha assert
  are unchanged, and each part keeps the cell's future flags and compile filename. Cells 8 (pinned sources) and 34 (output
  payloads) stay whole, as does any cell whose code reads its own source.
* A markdown cell before each code cell gives its purpose, input → output and a category (data preparation, candidate
  generation, scorer/ranker, fusion/re-rank, guard/audit, figure). A timing summary cell sits before the cleanup cell.
* The audit cell embeds its registry compressed (same dict, sha-checked). This keeps the notebook under Kaggle's push
  limit, measured on 10-12: 1,040,000 bytes accepted, 1,049,000 rejected.
* **Equivalence test, recorded in each build manifest:**
  * per encoded cell, the parts join byte for byte to the decoded body;
  * the executed code sequence minus the inserted cells equals the pre-instrumentation sequence.
* The timings are commit-run timings (12 visible molecules), not a forecast for the hidden ~400-molecule rerun.

**A1.3 R4 mapping (fixed now).**
* `ishankarnick/casmi-scorer-x1full` (VT neural weight 0.375) → develuse/casmi26-rep-scorer-x1full.
* `bgunshui/casmi26-scorer-v2-model` (VT neural weight 0.125) → develuse/casmi26-rep-scorer-s1v80. The replica's README
  and PREREG_REPLICAS name s1_v80 as the stand-in for bgunshui v2.
* `popwenman/casmi26-scorer-train-v80` stays: the K9 v80 bundle and the VT 0.15 slot. It is a public training kernel, so
  it is its own replicator, and PREREG_REPLICAS lists no replica for it. K9's `_seed_folders` still sorts it first. The
  replicas also have `config_used.json`, but they sort after it.
* The two VT `NEURAL` globs are replaced (each asserted once) by the replica directory names. The VT body is
  re-encoded b85+lzma with the new sha, so the notebook does not grow. The two public datasets are detached, and their
  registry entries are replaced by entries for the replicas.

**A1.4 R5** = R4 plus the TB-M7 line from build_tb_m7.py: `VT_CFG['EXTRA'] = [['m7_mass.npy', 'm7_lp.npy']]`.
* It needs the M7 source-registry entry approved by the owner or Codex. The open items are in
  m7_source_registry_entry.proposal.json.
* Without that approval R5 is not built, and the ladder ends at R4.

The read rule, the forecast bands and the guard path above are unchanged.

## Amendment A2 (10-12, 05:30Z, before any push or run): guard conformance (tb-instrument-2)
**Cause.** The canonical guard's Track B check `trackb_cells_manifest_bound` (submit_own.trackb_profile) binds every code
cell by sha256 in one of two ways:
- to `external_code_cells`, for verbatim or declared-derived upstream cells;
- to `trackb_cells`, for own `tb-*` cells.

The A1.2 build put a label line on every cell and left the manifest lists from before instrumentation. That left all 72
code cells of every rung unbound, so the dry-run would have stopped every rung after a full T4 run. Nothing was pushed.

**Change.** Non-computational, as in A1.2.
- Unsplit cells stay byte-identical and carry no label line. Upstream cells keep their sha; own cells keep theirs.
- The timer labels unsplit cells from a table of `[sha256(source)[:16], label]`, in notebook order. A cell that is not in
  the table gets a fallback label.
- Split parts keep their inline label. They are listed in `external_code_cells` with a `derived` note: the upstream cell
  and its line range. This follows the reviewed precedent of the derived K9 cell (build_tb_ours.py).
- Own cells are listed in `trackb_cells`.
- The manifest cell lists, `audit_cell_sha256` and `generated_notebook_sha256` are recomputed for the final notebook. The
  values from before instrumentation move to `pre_instrument`.
- With `generated_notebook_sha256` set, `find_kernel_metadata` resolves R1, even though the v1 folder has the same kernel id.

**A1.3 mechanism (R4).** The VT body stays the upstream payload, with the same sha. The scorer swap moves into one own cell,
`tb-r4-vt-replicas`, placed between C35.1 (the VT definitions, including `VT_CFG`) and C35.2 (the VT run).
`_vt_overlay` reads `dict(VT_CFG)` at run time. The same two globs are replaced, with the same weights, so the
effect is the same as in A1.3.

**R5 (A1.4)** will use the same mechanism: a `tb-*` cell between C35.1 and C35.2 that sets `VT_CFG['EXTRA']`.

**Verification**
- `guard_replay.py` runs the guard code from origin/main (6b82725b), with a simulated allowlist entry and done line.
  It passes on R1–R4.
- Negative control: the A1.2 build (4a96f9c3), R1, fails `trackb_cells_manifest_bound` with 72 unbound cells.
- The kernel test passes.
- `equivalence()`: 44 units identical, 35 parts compiled.

**Notebooks**

- R1 develuse/casmi26-tb-531-ours-l2tims: 5b1f87fcab84425fe161b13c80b35bc2598c5570060f6b850cf7a2cbe9a82d28 (1,016,970 bytes)
- R2 develuse/casmi26-ladder-r2-ens3: 507c3dc013df2f31b6a39f852e7232512c43585118bc70ac08a2c937997662b7 (1,023,555 bytes)
- R3 develuse/casmi26-ladder-r3-ens3-cv5: ff4b975777c8cc9b9a613955f8cf058e4420e22922b8175531b9891c6ed70c2d (1,028,013 bytes)
- R4 develuse/casmi26-ladder-r4-replicas: 7e3a58756bcd3eda2cb4d085ef59efc753c5fb6b11fff396e99e81e13f389626 (1,030,487 bytes)

The A1.2 SHAs (6b3545de, f0420eef, 39cf34cf, 8210c4df) are withdrawn. They were never pushed.
