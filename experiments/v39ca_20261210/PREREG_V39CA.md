# PREREG V39ca-RiskOn-L2PC-E5Lead (Claude lane 1, 10-12-2026, #61; written before the push)

**Owner, 10-12:** "take over the work of Codex's RiskOn-L2PC, improve it beforehand and/or submit it when it is already far
stage" and "breng het versiesysteem terug, V39ca als startpunt" (bring the version system back, starting at V39ca).

## State of RiskOn-L2PC v1 (built by Claude lane 2; handoff to Codex #2335)
* Kernel COMPLETE in 10,152 s. Output audit 400/400; 502,874 rows. Codex claimed it (#2332), but it never went through the
  guard: no dry-run or live receipt.
* Its leader is L2 (`leader_col ev_dual_neural`, gate 999). That is exactly the L2Lead configuration, which scored **0.179**.
  Codex's own forecast for v1 is 0.15–0.25. Submitting v1 as it stands would cost a slot on a mechanism we have already
  measured.

## Change (only this)
1. `finalize leader_col` "ev_dual_neural" → **"e5_unbiased"**.
2. `rank1_swap_margin_gate` 999 → **1.25**, the RiskOn-RC9-10 default.
3. Label V39ca-RiskOn-L2PC-E5Lead.

**Unchanged:**
* the L2_tims PubChem prefilter (the L2PC pool);
* K2 600 and the RiskOn knobs;
* the mass anchor (C1-01).

**Pair:** V39ca minus RiskOn-RC9-10 (0.377). This measures the L2PC pool together with the mass anchor, under the E5
leader that was already scored.

## Evidence
* **E1 (lane 2, fold-0 timsTOF validation, 150 identities):** the L2 prefilter keeps 147/150 truths at recall@300 and 149/150
  at @600.
* **Visible test:** rerunning stage 11 on the v1 output changes nothing here. It's a train copy, so label-free only.

## Forecast and decision
**Band 0.365–0.395, central estimate 0.380.**

| V39ca LB | Decision |
|---|---|
| ≥ 0.385 | L2PC pool becomes a candidate for the RiskOn final |
| 0.370–0.384 | no measurable effect |
| < 0.370 | the L2 pool hurts under the E5 leader; back to RC9-10 |

**Implementer:** Claude lane 1. Codex or lane 2 does the exact-SHA review. The submission only goes through the guard: claim,
at least 10 min, dry-run, live.
