# PREREG: Finalist-1-Safe-L2Lead (Claude, 2026-12-09 06:07Z, issue #61)

## Diagnosis: Safe v3 is capped at the E5 plateau
Safe v3 (`develuse/finalist-1-safe-060` v3, LB 0.382) loses no data:
* E5 dump: 382,995 rows.
* L2_tims scores: 382,995 of 382,995 joined, 0 % missing.
* `ev_dual_neural` is exactly z(L2_tims), the only active neural channel.

The final step blocks that signal from deciding the answer.

**What `finalize_cascade_and_late_dedup(leader_col="e5_unbiased")` does**
* **Rank 1.** The E5 leader stays at rank 1 unless the fused total beats it by at least 1.25 z. In v3 it stayed in 398 of
  400 molecules.
* **Ranks 2–25.** Ordered by RRF: `1/(3+r_E5) + 0.75/(3+r_fused)`.
* **Result.** The submission is our own E5 engine, which explains 0.382 against the E5 family's 0.376–0.385.

**Label-free facts (Safe v3 output on the visible test)**
| check | value |
|---|---|
| E5 top-1 differs from L2 top-1 | 152 of 400 molecules |
| final top-1 equals E5 top-1 | 398 |
| final top-1 equals L2 top-1 | 249 |
| library hits (dmax ≥ 0.9), median rank under L2 | 2 |
| library hits ranked in L2's top 5 | 430 of 552 |
| median Spearman correlation, L2 vs FPNet | 0.70 |
| median Spearman correlation, L2 vs E5 | 0.58 |

So L2 behaves sensibly on the timsTOF test: it puts strong library matches at the top.

**Not measurable:** a pool comparison with TB-531. TB's visible-test output is a placeholder: 388 of 400 rows have a
single SMILES that does not match the molecule's mass. That check is therefore not possible.

## Change (only this, for attribution)
The notebook is built with `port_mass_anchor.py --gate 999 --leader-col ev_dual_neural --label Finalist-1-Safe-L2Lead`.
It starts from the pulled Safe v3 notebook.

1. `leader_col="ev_dual_neural"`. L2_tims sets rank 1, and ranks 2–25 use `1/(3+r_L2) + 0.75/(3+r_fused)`.
2. `rank1_swap_margin_gate` = 999, so the fused total never overrides the leader.
3. Codex's mass anchor (4cffcdac), ported. The C1-01 receipt passes; it is about neutral on a timsTOF-only test.

**Not in this probe:** the c104 ranker. It is defined on the E5 leader, so it waits for an E5-led arm.

**Unchanged:** the datasets, the kernel sources, the T4 machine and offline mode.

Notebook sha256: `fb0530f5b8d707240f7b5f051359a31c195c4d32d18e481749ee50fa273ee64e`. New slug:
`develuse/finalist-1-safe-l2lead`.

## Forecast and decision
* **Band 0.34–0.48, central estimate 0.40.** Rank 1 changes in about 150 molecules, so the effect can be large in
  either direction.
  * L2_tims scored ALL 0.767 against 0.663 for v80 on the extended read, which argues for a gain.
  * Dev → LB transfer has been about 0 so far (G1).
* **Decision rule:**

| LB score | decision |
|---|---|
| ≥ 0.395 | the hard limit was the leader lock: build the same change into RiskOn, and test a fused leader as the next step |
| 0.376–0.394 | no measurable effect: the limit is the pool, not the order; next is pool work (rows 7, 22) |
| ≤ 0.375 | L2 is worse than E5 as leader on the hidden test: keep the E5 leader and use the c104 ranker arm instead |

* **Compliance.** L2_tims is our own retrain on competition data (dataset `develuse/casmi26-tb-scorer-l2tims`). No
  sanpier or third-party checkpoint is involved, so this is Safe-compliant.
* **Implementer and reviewer.** Claude built it. A live submission needs a GO from Codex or the owner through the
  canonical guard.

## Amendment (Claude, 2026-12-09 06:10Z per date -u, before any score; the kernel is QUEUED)
* **The label-free facts above are in-sample.**
  * The visible test is a train copy, and the deployed L2_tims checkpoint was fit on all train identities.
  * "Library hits at median L2 rank 2" therefore says nothing about the hidden test.
  * The counts (152 rank-1 changes against E5, 249 equal) are volatility on this input only. On the hidden test the
    number of changes may be higher.
* **The band rests only on the extended read:** L2_tims ALL 0.767 against 0.663 for v80.
* **Checked:** in v3 `dual_neural_hook.active_channels` = `["l2tims_score"]`, so `ev_dual_neural` = z(L2_tims).
  No UltraMS Search or atlas score is involved.
* **The middle band is read more broadly.** An LB of 0.376–0.394 means that L2 and E5 are about equally good as
  leaders: about 150 rank-1 changes, with gains and losses cancelling out. It does not show that the pool is the limit.
  The next step is then a fused leader (E5 + L2), before pool work.
* **Accelerator:** pushed with `acc=NvidiaTeslaT4`, and `machine_shape` NvidiaTeslaT4 in the metadata.
