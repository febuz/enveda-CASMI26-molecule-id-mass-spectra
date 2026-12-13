# CASMI champion_promote (09-12-2026)

A gated champion per track (safe / riskon / tb), following the pattern of Numerai `proofs/cross_pollination/champion_promote.py`,
plus the Alexander council (fillslava ClaudeClaw port) as the final gate. **Never submits**: promotion only makes a
candidate eligible. A submission still goes through the canonical guard.

| Gate | Criterion |
|---|---|
| APPARENT | RR@25 per view, challenger − champion, on the same replay views (`finalist_replay_20261209/replay_r*`); clustered per molecule; mean > 0, t ≥ 2, p ≤ 0.05 |
| GENUINE | challenger against its own shuffled-channel twin (new component permuted within molecule); without a twin the gate is NOT_RUN, so no promotion |
| COVERAGE | views and pool recall no lower than the champion (1 % tolerance) |
| PREREG | PREREG exists, is older than the challenger replays, and contains a `central` expected LB |
| COUNCIL | `alexander.council` verdict `approve_for_task_graph` (claudeclaw; with `--council-mode both` also no `human_review_required`/`needs_research` from alexander mode). HOLD, timeout or down = no approval |

Actions follow the owner rule of 09-12 17:20Z (bus 2319):
- expected central LB ≥ 0.40: run the 500 cases and put the PDFs in a new folder;
- expected central LB ≥ 0.48: submit-eligible via the guard.

The council only runs when the statistics pass.

Self-test on node2 (`casmi_champion_promote/`), RiskOn-RC9-10 vs Safe-060 on 4 replay rounds:
- 1,540 views, 239 molecules, MRR 0.4974 = 0.4974, 239 ties, so KEEP (the decision layer is identical, as known).
- The harness has **0 timsTOF views**, so timsTOF-only changes (V3, shifted window) must be weighed separately.

Registry `casmi_champions.json` is seeded with the LB champions: Safe v3 0.382, RiskOn v1 0.377, TB-531 0.531 (owner only).
History is in `casmi_champion_history.jsonl`; each run writes `runs/<UTC>_<track>_<name>/{GATE_REPORT.md,decision.json}`.
