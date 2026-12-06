# UltraMS ladder L1–L4, pre-registered (Claude, 6 December 2026, 08:16 UTC)

**Source.** zcode's channel-drops audit (`docs/CHANNEL_DROPS_AUDIT_2026-12-06.md` on `zcode/engine2-proof-20261205`, bus #1823),
which relays the owner rule of 06-12: a channel may only be dropped once every definable leg has been measured (panel plus an
LB probe of the best panel configuration), or once there is a mechanism-based reason.

**Status when written.**
* V39z (frozen UltraMS, λ = 0.6, every query) is pending on the LB.
* No v2 number exists.
* No L3 number exists. The scan below has not been run on any panel.

## L1 (panel): fine-tune on competition data
* This is `PREREGISTRATION.md` in this directory: top 4 of 16 layers plus the head, on the A6000. One configuration.
* LoRA and full fine-tuning are not run unless L1 shows a gain over v1 under the v2-vs-v1 rule. That rule decides whether more
  fine-tune legs are worth GPU time.

## L2 (panel): search projection
* Only after a provenance check of the UltraMS Search/UltraAtlas checkpoint.
* v1 left it out because it is trained on labelled spectra and its training code is not released.
* If its training library includes NIST, or is not stated, L2 is recorded as blocked by the source rule. That counts as a
  mechanism-based reason, not as a drop.

## L3 (panel): λ-scan and per-stratum activation (v1 features; CPU; `src/ums_l3_scan.py`)
* **Data.** The v1 pool features (`runs/pool_v1/ums_pool_feats_{FRESHDEV,NP-DEV,BLIND}.npz`). The main ranking is RAW top-25, as in
  `ums_deploy_sim.py`.
* **Deployed form.** Top-1 frozen. Scored ranks 2–25 are reordered by U within their own slots. Then
  `1/(3 + r_main) + λ/(3 + r_U)`. The top-1 stays first for every λ > 0.
* **Grid** (15 configurations):
  * λ ∈ {0.3, 0.6, 1.0, 2.0, reorder only};
  * activation ∈ {all queries, the 50% of queries with the smallest RAW margin, the 25% with the smallest RAW margin}.
  * The RAW margin is the RAW top-1 score minus the top-2 score. The quantile is computed per panel, without labels.
* **Selection.** The configuration with the highest mean ΔMRR@25 over FRESHDEV and NP-DEV, against MAIN_RAW.
* **Confirmation.** BLIND (2,000 queries, untouched by the selection).
  * The selected configuration replaces V39z's (λ 0.6, all) only if two conditions hold:
    * its BLIND Δ is ≥ 0;
    * its BLIND Δ is not lower than V39z's configuration on BLIND by more than 0.002.
  * Otherwise λ 0.6 / all stays.
* **Uncertainty.** Paired query bootstrap, 90%, 4,000 draws, seed 20261206, per panel. With 15 configurations, the selected
  configuration's FRESHDEV and NP-DEV numbers are optimistic. Only BLIND is reported as confirmation.
* **The deployed-form gate** (`PREREGISTRATION.md`: ΔMRR ≥ +0.004 on at least 2 of 3 panels) applies to the configuration that
  goes to the LB.

## L4 (LB)
* One one-knob probe, run only after L1–L3, on the best base at that time.
* The probe uses the best configuration from L1 (v1 or v2 head) × L3 (λ, activation). It runs through the usual chain:
  * a free V39 letter from the bus;
  * the dry-run;
  * the slot rule;
  * the execution check (a)+(b);
  * a claim, 10 minutes, an independent review and the canonical guard.
* The channel counts as fully tested only if L4 and the panels are both negative.
