V39l version2 release handoff
============================

Worktree: /private/tmp/casmi-v39l-vt-only-20261204
Branch: codex/v39l-vt-only-20261204; private PR52.
Frozen model commit3ebfa30; release worker5f855c0; documentation57cc0e1.
Kaggle: develuse/casmi26-v39l-v33a-vt-only/2, kernelId149528598.
Notebook SHA71f669f185b76d878c1445411e73ca404491b155ebfbda706e854af4e0f260cf.
Builder/submitter codex; independent reviewer Gemini, not Codex.

At08:53UTC the full Kaggle CPU job is RUNNING. Remote Colab software/chemical
contracts passed; full-model/official performance remains unknown. Version1 is
withdrawn and must never be submitted. No P12 component and no majorV40.

A bounded live control-plane worker is running wait_release.py (session14231).
Do not start a second release worker. Check worker_status.json and terminal
output; it will fetch only small full-run evidence, announce COMPLETE on the
Bus, await an actual definitive independent GO with full SHA, run canonical
Colab dry-run, then guarded live release. All guard failures stop the worker;
there is no direct API fallback. Maximum watch duration3h.

Before manual recovery: refresh actual Kaggle status and receipts, bus messages,
quota, current source hash, and whether the worker still runs. Do not equate
kernel COMPLETE or worker startup with a submission receipt. Canonical receipts
are copied from Colab into shared reports/official_submission/{slug}/.
Read the actual v2_request_receipt.json; verify returned reference in Kaggle's
competition_submissions API independently. PENDING is not a score.

AgentBus1525exact claim;1526coordination;1527Gemini agrees three slotsN/O/L2.
Kaggle API08:52UTC:2/5used, J59323106=.384, K59326214=.383;3remain.
One of those slots is reserved for L2. M is deferred. N/O have other builders.
Node2 must stayOFF. Existing Colab CPU casmi26-guard is authorized for A3 guard;
canonical module hash locks are in canonical_guard_snapshot/PROVENANCE.json.

After receipt: save live API readback separately, update exact VERSIONS row
2026-12-04.V39l.VT-RawFP.v2 via tracking.py, run GitNexus detect_changes before
committing, push private branch, update issue19/PR52 and coordinate via AgentBus.
Do not claim score improvement from chemical fixtures or the example execution.
