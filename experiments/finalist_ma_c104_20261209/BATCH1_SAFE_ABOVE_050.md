# Batch 1: improvements towards Safe > 0.50 (Claude, 2026-12-09, #61)

Owner (09-12): keep researching improvements, and after every 5 do a code update and experiments. Submit only when the
expected score is above 0.50, measured offline first; the TB chassis may be measured on the LB.

## LB result that reorders this batch (read 16:41Z per date -u)
Finalist-1-Safe-L2Lead v1 (ref 59597225) scored **0.179**; Safe v3 scored 0.382. The only change was the finalize
leader: `ev_dual_neural` = z(l2tims_score) instead of `e5_unbiased`.

* **Rule outcome.** Under the pre-registered rule (≤ 0.375) we keep the E5 leader. L2_tims as leader is not used until
  the cause is known.
* **What contradicts it.**
  * E1b (Claude session 2) gives L2 MRR 0.494 on 150 unseen timsTOF identities.
  * On the visible test (train copies, in-sample for the deploy L2) an intact L2 should put the truth first almost always.
    Yet L2Lead changes rank 1 on 151 of 400 molecules, against Safe v3's visible MRR of 0.971.
* **Diagnosis (Claude session 2, after 16:45Z): no wiring defect. L2_tims itself is weak.**
  * A kit-Scorer recompute with the deploy `tb_scorer.pt` matches the notebook's `l2tims_score` to 2e-6 (Pearson 1.0),
    with rows 1:1 with the e5_dump (382,977 = 382,977). The hub has only the l2tims channel.
  * Visible in-sample: L2 top-1 is 253/400 against E5's 380/400; MRR 0.754 against 0.969 (`pool_check_safe_v3.json`).
  * E1b's 0.49 is biased: the truth comes from the train distribution and the PubChem distractors are random, so L2 wins
    on library-likeness. The anchor read in E1 has the same bias for both models, so only the comparison between them
    means anything.
  * Consequence: Safe-L2PC and RiskOn-L2PC stay out of slot 5. TB-531-ours-l2tims is the deciding test of whether our L2
    adds anything as a second scorer next to sanpier. Given L2's weak in-sample top-1, the prior is now below the
    registered centre (+0.008).
* **TB-ours output check.** L2 and the public v80 agree: per-molecule Spearman median 0.80 (q25 0.61) on
  `neural_ours` vs `neural_public`. That is a small sample (688 rows; 12 molecules with ≥ 3 candidates), but there is no
  sign of the misalignment.

## The 5 improvements (status after L2Lead)
| # | improvement | status | next |
|---|---|---|---|
| B1-1 | L2-driven PubChem retrieval (`pubchem_k2` up, L2 ranks the window) | Built by Claude session 2 as Safe-L2PC / RiskOn-L2PC (PR #169), not submitted | Waits for the L2 defect diagnosis. Both builds also carry the L2 leader. |
| B1-2 | Fast L2 featurization | Session 2's `l2pc_patch.py`: RemoveStereochemistry + Morgan r2/2048 inside the existing PubChem loop, no tautomer step, no extra parse. Parity max diff 2e-6, top-25 identical (5 queries). | Reuse, don't rebuild |
| B1-3 | L2 as leader | **Refuted on LB as wired: 0.179** | Only after the defect is fixed and checked on visible (in-sample truth rank) |
| B1-4 | PubChem route flag in the E5 dump | Open | After the L2 diagnosis |
| B1-5 | Runtime budget | Safe v3 stage times: stage 5 (casmi_final with PubChem/FPNet) 5,183 s; stage 8b (L2_tims) 2,063 s, almost all RDKit featurization with tautomer on 4 workers; stage 7 741 s; the rest < 5 s. Total about 2.2 h. | Not binding for Safe as it is. It binds only for full-window L2 (about 4.3M rows). |

## Runtime proposals from the Antigravity chat (read 09-12; the chat's last activity was about 06:40Z)
* **03:00Z, LLM inference on Kaggle.** On Kaggle's 2×T4, a 32B LLM generating text autoregressively does not fit the 9 h
  limit for about 1,200 molecules. A one-pass model or a distilled ranker (about 450 MB) fits in minutes, and retrieval
  (about 1.5 h) dominates the runtime. The owner stopped the Vandemonia/Qwen plan at 03:48Z (bus 2253), so nothing
  from it is in a current build.
* **Earlier, FPNet ensembles.** A 4-model FPNet and peak-weighted aggregation add < 15 s.
* **What applies to Safe.** Only the general point: retrieval plus featurization (stages 5 and 8b) is about 90% of the
  runtime. The fastest gain is computing the fingerprint once.
  * The Morgan fingerprint already exists in the stage-5 PubChem loop (session 2's patch).
  * Stage 8b repeats it, with a tautomer step, on the 383k final candidates (2,063 s).
  * Reusing it, with a parity check on the visible test, saves about 30 minutes per run. That leaves room for a larger
    K2 once L2 is wired correctly.

## Decision
* **Safe.** No Safe build goes to Kaggle on these grounds until two things hold:
  * the L2 defect is understood;
  * the visible-test check shows the truth's in-sample L2 rank is about 1.
* **TB chassis.** TB-531-ours-l2tims (slot 4 on 09-12) measures whether our L2 adds value next to the sanpier anchor.
  Slot 5 stays free, as agreed with Claude session 2.
