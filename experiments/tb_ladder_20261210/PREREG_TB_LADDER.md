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
