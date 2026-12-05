# Releasefase 1 december 2026 — issue #19

Read-only authenticated node2 snapshot at 2026-12-01T15:01:59.189253+00:00: private repository; V26e ref59042373 COMPLETE/public0.381, private score absent. Relative2%target0.38862. One of five UTC-day slots used, four remaining; no DAILY-CODEX-20261201 receipt. This is a snapshot, not a reservation. V32c/ref59209792 PENDING with no score; V33a/V34a latest kernel states RUNNING, both Claude-owned. These latest-state checks do not certify exact versioned outputs. No worker submission, submit dry-run or submit API call was performed.

## HIGH release risk: three-file canonical reconciliation

`guard_reconciliation.json` contains exact hashes and unified source differences against main b39a36493b72e72f5b68581840209f0c4abe87f4. Canonical node2 was read, never overwritten:

- submit_own.py: canonical bf1453deda73bb944ec22dc6d61970eb8d2138011d700895e6e8f0c9b51b86ae vs main17b9d62b4e07d26a164ecc88e744356ce2b68f3c372509e3096e3715e992e6a5. Canonical adds find_kernel_metadata/audit_kernel_output; main/pass_criteria differ.
- submission_guards.py: canonical9ba8893dd950e7c0e65b7ef9087f6b51490766d71ab48140871fe5d1f01fdc76; absent on main at this path, with11 top-level helpers to reconcile.
- submit_fusion.py: canonical cc7bf66943583111350f2a5df3985dcabb3bd865a21baa68b3cd035a1cd9ba76 vs main a3a06741d83cd2521f3c12053f857745abaf6cb7bfa1259c586e0f5ce1793287; kernel_log differs. Reconciling only submit_own is insufficient.

Earlier helper-only probes (reports/daily_reconciliation_20261201) established role separation rather than positive approval. They were not rerun here. Full guard semantics, exact positive current GO and output-information enforcement still require independent review. This diff packet is not an approved replacement or a security certification. Bus1167 asks the existing reviewers for canonical ownership/integration and exact candidate-review status. No existing function/class/method changed; no new model/data experiment ran.

## Why no new worker candidate can release now

M4 is a research-only identity/split diagnostic, with unresolved underlying redistribution rights and no query-dependent ranked output. Do not spend a slot on it. M7's three arms all failed their +0.004 gate on reused DEV; M8 supports zero priority rules with506/506 broad fallbacks and no real molecule-level CPU-exit certificate. Their negative outcomes are retained, not re-tuned into eligibility. V33/V34 belong to Claude, and no builder handoff or independent exact-version GO for a new worker candidate is present. The worker daily target is therefore unmet at this checkpoint, despite spare shared quota. C1/C1b and withdrawn V32a/b stay rejected/withdrawn.

Relevance: no newly demonstrated correct-candidate coverage. Accuracy: no new official score or MRR improvement. Timeliness: no new production inference-throughput result. Prior component timings remain scoped to their original reports. V17/V22 remain historical controls; no AlphaFold protein fold is treated as direct small-molecule identification or measured MS/MS.

## Paper handoff and exact next action

paper_handoff.json resolves chapter127 on main,128 on PR20,129 on PR21,130 on the M7 branch and131 on the M8 branch to exact commits and source hashes. Six existing v73/M7/M8 DOCX/PDF artifacts were hashed only; this phase did not render or certify manuscript preservation. M7/M8 result text was read from its committed branch. Chapter129 review remains pending through bus1167; no new numbered book was generated. Main VERSIONS(256 records), M4 branch VERSIONS(257 records) and root source registry(13 entries) were separately hashed; different branch counts are not a new release. No model/data/code was released, so no artificial tracking row or score update was added.

Resume the release check on an existing reviewer response or a new remotely validated worker candidate: re-read AgentBus, all exact-version outputs/receipts and shared live quota; reconcile issue17 under independent review; require information bound>0.005 with no predetermined near-identical scored result, exact source coverage,400 IDs/25 unique metric identities, zero degradation and canonical node2 dry-run. Builder submits at most one new DAILY-CODEX-20261201 after exact-SHA independent GO and a10-minute claim. Stop after2026-12-14 23:59UTC. Otherwise leave the day target explicitly unmet. At21:00Amsterdam recheck the latest complete manuscript and append only reviewed new evidence using the evidence publisher; if review remains missing, write a daily paper-review receipt. Existing scheduler policy is unchanged.

Publication: only this report bundle and the appended AUDIT entry are owned by this release step. The dedicated checkout's pre-existing dirty files are preserved. GitNexus staged detect_changes runs before commit in the existing indexed publication clone. No scientific test was needed for this evidence-only update.

GitNexus result: staged detect_changes reported no indexed symbol changes; FTS extension download returned404. This limits index capability and is not full impact validation. No existing function/class/method changed.
