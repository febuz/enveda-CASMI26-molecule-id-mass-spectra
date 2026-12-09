# Track B pre-registration (Claude, 7 December 2026, 02:36 UTC per date -u)

Written before any training epoch of the arms below had printed (the prepare step was still running; checked with
`grep HOLDOUT logs/tb_*.log`, which returned nothing). Owner decisions:
* the sanpier stack is allowed in 1 of the 2 finals;
* develop two tracks;
* use the GPUs intensively.

## Arms (node2, `tb_train.py` / `tb_train_ddp.py`, commits 20b2dfe / c176f3b + resume patch)
| arm | variant | training seed | GPU | role |
|---|---|---|---|---|
| S1 | v80 (kit verbatim, 80 epochs) | 20261023 | A6000 | control |
| S1b | v80 | 20261123 | A5000 lane b | noise band |
| S2 | adv (adduct vocabulary fix) | 20261023 | A5000 | treatment |
| S2b | adv | 20261123 | A6000 lane b | noise band |
| L | adv, width 384 / 6 layers / emb 256, global batch 384 over NVLink | 20261023 | both | scale-up |

All arms share the kit holdout split, seeded by 20261023 on the identity key, and the same validation candidate sets
(`validation_candidates.npz`, built by the same hard-pool rule).

## Read (post-hoc, on each arm's best_validation_model.pt; not the kit's own diagnostic)
The kit diagnostic averages all spectra per molecule. Only about 5% of rows change adduct id, so a mean over everything
would hide the effect. The registered read is stratified:

**Strata over the competition spectra of the validation identities:**
* **A:** spectra whose adduct is one of the 4 remapped test adducts: [M+CH2O2-H]-, [M-H2O+H]+, [M-2H2O+H]+, [M-H2O-H]-.
* **B:** the other 6 test adducts.
* **T:** timsTOF only, all 10 test adducts.
* **ALL:** every spectrum.

**Scoring.** Per stratum, each identity with at least 1 spectrum in the stratum is scored by the kit's formula
(cos/T + fp_score_weight·fp), using the mean over its spectra in that stratum and its kit candidate set. The metric is MRR25
over identities, with pessimistic ties as in the kit.

**Gap.** The same read on a matched sample of 2,000 train identities, with candidate sets built by the same rule. Reported:
train, val and gap %.

## Decision rule
* noise band n = max(|S1 − S1b|, |S2 − S2b|) per stratum.
* **adv replaces v80** as our second scorer in the Track B kernel if both hold:
  * Δ_A = S2 − S1 on stratum A > n_A;
  * Δ_ALL ≥ −n_ALL.
  Otherwise v80 is used.
* **L is added** as an extra ensemble member if L − S2 > n on T and on ALL.
* **Priors:** Δ_A +0.01 to +0.05; Δ_ALL 0 ± 0.005; Δ_T > 0 small.

## Status of the evidence
Dev evidence only (G1: dev→LB transfer about 0); the LB decides.

**Deploy precondition (07-12).** The public notebooks' `_swap_to_ours()` copies the PUBLIC model.py, features.py and
config.json and takes only final_model.pt from the second bundle. The Track B kernel must therefore load model.py,
features.py and config.json from our bundle. A CPU runtime test in the kernel must assert that
`features.metadata(..., '[M+CH2O2-H]-', ...)[1] == 7` for adv bundles.

## Addendum S3 (02:48 UTC per date -u, before S3 or any S2 read existed)
* **Arm S3 adv+tims_ft** (`tb_finetune.py`). S2 continued on competition spectra that are timsTOF with one of the 10
  test adducts:
  * lr 5e-5, up to 15 epochs, patience 3;
  * holdout stage from S2's best_validation_model, refit stage from S2's final_model.
* **Read.** The same stratified read, on S2's candidate sets and S2's spectra table.
* **Rule.** S3 replaces S2 in the Track B kernel if both hold:
  * T(S3) − T(S2) > n_T;
  * ALL(S3) − ALL(S2) ≥ −n_ALL.
  n is the noise band from the ts2 seeds as above.
* **Priors.** T +0.005 to +0.03; ALL −0.01 to +0.01. The risk is forgetting non-timsTOF spectra, but the hidden test is
  timsTOF-only, so T dominates.

## Amendment (02:50 UTC per date -u)
Made after one smoke test of the read script on a PARTIAL checkpoint of the noise arm S2b: A 0.216 on 98 identities,
B 0.494, T 0.530, ALL 0.481. Made before any read of S1, S2, S1b, S2b, L or S3.
* **Problem.** The kit's validation candidate sets cover only 1,000 of the 27,383 validation identities, so stratum A
  has about 98 identities. That is too few to separate arms.
* **Change.** The decision read becomes the **extended read**: all validation identities, with candidate sets built by the
  same kit rule (true identity + hard pool of val_candidates − 1).
* **Unchanged.** The kit-set read is still reported; the train-gap read compares against the extended ALL read; the noise
  bands and rules above apply to the extended read.

## Addendum L family (06:24 UTC per date -u)
Written after the extended read of S1, S1b and S2 and after TB-L's training log. Before any read of L, S2b, L_s2, L2 or
L_tims.

**Known at the time of writing:**
* S1 / S1b / S2 extended ALL = 0.647 / 0.652 / 0.608.
* S2 stopped early at epoch 43 (best 39); the others ran 53–54. S2b ran 55.
* TB-L kit diagnostic 0.721 (best epoch 26), against about 0.663 for the small arms.

**Arms (adv features; s2_adv holdout split and candidate sets):**
| arm | what | GPUs |
|---|---|---|
| L_s2 | TB-L with training seed 20261123 | 2, NVLink |
| L2 | width 512, 8 layers, 8 heads, embedding 256 | 2, NVLink, second lane |
| L_tims | TB-L fine-tuned on timsTOF test-adduct spectra (`tb_finetune.py` rules, as S3) | 1 |

**Noise band:** n_L = |L − L_s2| per stratum (extended read).

**Rules:**
* **L2 replaces L** as the Track B scorer base if L2 − L > n_L on T and on ALL.
* **L_tims replaces its base** if T(L_tims) − T(L) > n_L,T and ALL(L_tims) − ALL(L) ≥ −n_L,ALL.
* **Ensemble.** L and L_s2 together (z-mean of scores) are a candidate configuration for the kernel. Their combined read
  is computed post hoc on the same panel, then compared with the best single model, with n_L as the band.

**Priors (extended read):**
* L ALL about 0.70–0.73, versus 0.65 for v80.
* L2 − L: 0 to +0.02.
* L_tims − L on T: 0 to +0.02.
* n_L about 0.005.

## Results and decisions, addendum tims family (08:37 UTC per date -u)
**Extended read:**
| arm | ALL | T | A |
|---|---|---|---|
| S1 | 0.647 | 0.717 | 0.335 |
| S1b | 0.652 | 0.721 | 0.329 |
| S2 (stopped early at epoch 43) | 0.608 | 0.670 | 0.310 |
| S3 | 0.627 | 0.725 | 0.308 |
| L | 0.711 | 0.784 | 0.410 |
| L_s2 | 0.709 | 0.785 | 0.399 |
| L_tims | 0.728 | 0.821 | 0.411 |

S2b's read is pending; its A is 0.335.

**Noise band n_L** (|L − L_s2|): A 0.011, B 0.000, T 0.0007, ALL 0.0013.

**Decisions by the rules above:**
* **L_tims replaces L:** T +0.0375 > 0.0007 and ALL +0.0171 ≥ −0.0013.
* **S3 replaces S2:** T +0.055 and ALL +0.020. This is above the band from S1/S1b alone; the S2b band follows.
* **adv vs v80 (small arms):** Δ_A(S2 − S1) = −0.025 does not exceed n, so v80 stays for the small arms. This is moot
  for the kernel, because the L family (adv) leads by 0.06 or more on every stratum.

**New arms**, registered before they train or are read:
* **L_s2_tims:** L_s2 + timsTOF fine-tune.
* **L2_tims:** L2 + timsTOF fine-tune.
* **Ensemble read ens_ltims:** z-mean of L_tims and L_s2_tims, scores z-scored per identity over its candidate set (the
  public stack's rule).

**Rules:**
* **ens_ltims becomes the Track B scorer configuration** if ens − L_tims > n_L on T and on ALL; otherwise L_tims alone.
* **L2_tims replaces L_tims** if L2_tims − L_tims > n_L on T and on ALL. The L2 rule (L2 vs L) applies as registered.

**Priors:** ens − L_tims on T +0.002 to +0.01; L2_tims − L_tims 0 to +0.015.

**Watch item:** the train/val gap grows with model size (L 13.2%, small arms 7.5–10%). It is reported, not a decision
criterion.

## Addendum L3 (08:41 UTC per date -u), registered before L3 trains or is read
**Why:** scale has been the strongest lever so far. Kit diagnostic: L 0.721 → L2 0.7625 at holdout epoch 46. L2's
registered read is still pending.

**Arm L3:** TB-L recipe (tb_train_ddp.py, both GPUs over NVLink, adv vocabulary, s2_adv split and candidate sets).
* Changes: width 768, 12 layers, 12 heads, embedding 384, lr 2e-4 (L/L2 used 3e-4; lowered for the deeper model).
* Everything else is the same.
* Then **L3_tims:** L3 + timsTOF fine-tune (tb_finetune.py, unchanged).

**Reads:** the same registered stratified read (extended read, gap).

**Rules:**
* **L3 replaces L2 as the base of the family** if L3 − L2 > n_L on T and on ALL.
* **L3_tims replaces the current scorer** (L_tims, L2_tims or ens_ltims, whichever the earlier rules selected) if
  L3_tims − current > n_L on T and on ALL.
* **Change of lr or shape:** if L3 diverges (nonfinite loss) or its diagnostic stays below L2's at the same epoch after
  20 epochs, L3 is reported as failed and not retried at another lr or shape without a new addendum.

**Prior:** L3 − L2 on ALL −0.01 to +0.02. The train/val gap is reported, as for L.

**Inference cost:** L3 must score the hidden test within the Kaggle T4 run budget. A runtime test on the Track B kernel
is required before L3 enters a submission.

## Addendum kernel TB-ours (09:01 UTC per date -u), registered before any Track B kernel is pushed or scored
**Kernel:** build_tb_ours.py ARM makes develuse/casmi26-tb-ours-ARM from the verified base notebook. It has one change:
our scorer arm (dataset develuse/casmi26-tb-scorer-ARM, tb_* file names, every sha and all 10 test-adduct ids asserted)
replaces the public v80 scorer as the second scorer.
* It is the second scorer of the Stage-2 neural ensemble (0.5·z(public anchor) + 0.5·z(second)) and of the
  outside-candidate stage.
* The VT rerank keeps v80, because its kit model has a fixed 11-row adduct embedding.
* K9 is stored as plain source. The builder asserts that it equals the decoded upstream body plus the inserted lines.
* The rerun has no silent fallback: assert OURS_OK, and the ours neural_ok rate must be ≥ public − 0.01.

**Smoke test** (smoke_tb_own_scorer.py, node2 CPU, the kernel's own neural_scores.py):
* L_tims: 10 timsTOF molecules in the remapped adducts, 100 rows, all neural_ok, finite scores.
* Not an evaluation: these may be training identities.

**What can and cannot be read offline:** no offline read compares our scorer with the public v80 it replaces, because the
public refits saw our holdout identities. The LB pair base vs ours is the only test.

**Slot order:**
1. base (the reproduction must land within ±0.01 of 0.527; otherwise stop and diagnose);
2. then ours with the scorer the registered rules selected (L_tims / ens_ltims / L2_tims / L3_tims).

**Forecast:**
* base 0.527 ± 0.01.
* ours − base: −0.01 to +0.03, centre +0.008. The neural feature is one input among many in the stack. Offline T
  advantage of L_tims over the v80 recipe (S1): +0.10.

**Decision:**
* ours − base ≥ +0.005: ours becomes the Track B line.
* ours − base ≤ −0.005: the base stays, and the next scorer is not submitted without a new addendum.
* In between: no decision; the base stays the reference.

**Blocked on:** the guard profile for owner_exception_sanpier (owner sync of guard inputs; Codex review requested in bus
#1909).

## Results and decisions, L2 and S2b (09:53 UTC per date -u; reads finished at 09:52 UTC)
**Extended read:**
| arm | A | B | T | ALL | gap% |
|---|---|---|---|---|---|
| S2 | 0.3098 | 0.6176 | 0.6698 | 0.6076 | 8.0 |
| S2b | 0.3348 | 0.6653 | 0.7201 | 0.6513 | 9.2 |
| L | 0.4098 | 0.7309 | 0.7839 | 0.7105 | 13.2 |
| L2 | 0.4629 | 0.7720 | 0.8249 | 0.7507 | 16.2 |

S2b was read twice: an unpinned run stalled and was killed; the pinned rerun is identical on the kit set.

**Small-arm noise band** n = max(|S1 − S1b|, |S2 − S2b|): A 0.025, T 0.050, ALL 0.044. It is dominated by S2 vs S2b;
S2 stopped at epoch 43.

**Decisions by the registered rules:**
* **adv vs v80 (small arms):** Δ_A = −0.025, not > n_A, so v80 stays. Moot (see below).
* **S3 replaces S2** (confirmed): T +0.0552 > n_T 0.0503 and ALL +0.020 ≥ −0.044. The margin on T is only just above
  the band. Moot.
* **L2 replaces L as the base of the family:** T +0.0410 > n_L,T 0.0007 and ALL +0.0402 > n_L,ALL 0.0013.
* **The deploy scorer stays L_tims for now.** Its registered challengers are ens_ltims (pending), L2_tims (after L2's
  refit) and L3_tims.
* **Watch item:** the train/val gap grows with size: L 13.2%, L2 16.2%.

## Addendum 0.60 route (13:59 UTC per date -u), registered before any further Track B build
The owner asked to carry out the 0.60 route (07-12, about 13:35 UTC). This addendum fixes the slot order, the scorer
cut-off and the next bundles. It changes none of the decision rules above.

**L3 is out.** The L3 two-GPU DDP run hung after epoch 20 (last checkpoint 11:34:45Z). The kernel log shows an NVLink
fatal error on GPU0 (Xid 74, 03:03Z) and two later faults by processes that are not ours (Xid 69 at 11:45Z, Xid 109 at
12:41Z). It was stopped at 13:52Z and 13:57Z, and its queue lines are commented out. L3 and L3_tims were never read and
are not deploy-scorer candidates.

**Slot order.**
1. TB-base and TB-ours are submitted on the same UTC day, so the pair is read together under one leaderboard state.
   This replaces "ours after base has scored". The ±0.01 reproduction check on base and the ±0.005 decision on
   ours − base are unchanged.
2. Then TB-fix (below), read against base.
3. Then TB-retrieval, only after its own addendum.

**Deploy-scorer cut-off: 8 December 06:00 UTC.** The candidates are L_tims (default), ens_ltims and L2_tims. Whatever has
a complete registered read by the cut-off is decided by the existing rules (gain beyond n_L on T and ALL). A read that
is still pending at the cut-off loses to the default.

**TB-fix bundle (correctness fixes only, one kernel, read as a bundle against base).** Contents are decided by
label-free checks before the build:
* ExtLib K17 adduct deltas for [M-2H2O+H]+ and [M-H2O-H]-. Both currently fall back to ±proton, so same-compound hits
  are rejected by the 15 ppm gate and a lighter compound can be promoted to rank 1. Included if either adduct is present
  in the hidden-test adduct list (it is: all 10 test adducts). The frequency in timsTOF train rows is recorded but does
  not gate it.
* Key-space joins (K13 DocPrior, e160 FC, E180X, UNIQ, NPX). A join is fixed only if, on the base's candidate SMILES,
  the hit rate under the stored table key and under the computed lookup key differ by ≥ 2 percentage points. Otherwise
  it is left alone.
* Not included: APRIOR_KEEP1 (no gain on STRAT-era code in the public arms), any weight or threshold retune.
* Forecast TB-fix − base: −0.005 to +0.015, centre +0.003. The decision rule is ±0.005, as for ours.

**Track A fusion is dropped from the slot plan.** The V39-family driver took about 4.7k s on Kaggle CPU for 400 IDs.
The base already runs an estimated 6.5–8 h against stage guards of 7.5–8.8 h, and its late stages fail closed silently.
The two do not fit in one rerun.

**TB-retrieval (claim on bus #1969, separate addendum before build).** Our two-tower scorer (structure tower =
fingerprint only) scores the mass window of the PubChem tier the base already attaches, at runtime. The prerequisites
are a fingerprint parity check against the kit's `features.structure()` on RDKit 2026.03.3 and a check that the tier
can be sliced by neutral mass.

**Revised ceiling (judgement, not measured).** Without fusion, the band for the best Track B candidate is 0.52–0.56, and
P(≥ 0.60) is below 10%.

## Amendment to the 0.60 route (14:12 UTC per date -u), before any Track B submission
"Same UTC day" in slot-order point 1 was meant to keep the candidates independent of one another's scores, not to delay
any of them. It is replaced by this rule: **no Track B candidate waits for another candidate's score.**
* **TB-base v2** is submitted as soon as three things hold: its run is COMPLETE, its tb-audit line says passed, and the
  allowlist entry (Codex review GO #1982, PR #122) is synced to LIVE.
* **TB-fix** (nb 32c61cb8) takes the first free Kaggle GPU session. It is submitted after its own exact-SHA review and
  is read against base.
* **TB-ours** is built at the scorer cut-off (8 December 06:00 UTC, unchanged), then pushed and submitted.

Decision rules and forecasts are unchanged.

## Addendum L3 resumed and TB-ours2 (14:19 UTC per date -u), before any L3 read
* **L3 resumes.** The owner relayed that node2-Claude finds NVLink working: 4 links at 14 GB/s on both GPUs, and no Xid
  since 13:00Z. L3 restarted at 14:17Z as job `tb_l3_ddp_adv_r`. It uses the same arm and recipe and resumes from the
  epoch-20 checkpoint. Added: thread caps, and a 45-minute no-checkpoint watchdog that stops only this launcher. The
  epoch-20 checkpoint was never read.
* **L3 is not part of the 8 December 06:00Z cut-off,** which stays L_tims / ens_ltims / L2_tims.
* **The L3 reads feed a later slot, TB-ours2.** Both use the existing rules: the L3 extended read, then the L3_tims read.
  * L3_tims replaces the TB-ours scorer only if it beats it on T and ALL by more than n_L. The same rule applies to an
    ensemble of the two best tims arms.
  * TB-ours2 is built and submitted only if its scorer differs from TB-ours. It is read against TB-ours, with the
    ±0.005 rule.
  * Last useful read: 10 December 06:00 UTC.
* **The L2_tims read changes timing only.** The model it reads (`best_validation_model.pt` of the holdout stage) is
  unchanged. It now starts when the holdout stage ends (job `tb_eval_l2_tims_w`, GPU1 lane b) instead of after the
  refit, so it can reach the 06:00Z cut-off. The lane-d copy is commented out, so the read runs once.

## Amendment: parallel start of L3_tims and early reads (15:02 UTC per date -u, owner OK on the speed-up)
These are timing changes only. The arms, recipes and models read are unchanged, and the decision rules are as above.
* **L3_tims starts in parallel with L3's refit.** Job `tb_l3_tims_p` (GPU0 lane b) starts the fine-tune's holdout stage
  as soon as L3's holdout stage has ended. That moment is when L3's `final_model.pt` appears; L3 is then refitting and
  its `best_validation_model.pt` is final.
  * The fine-tune's refit stage waits for L3's `training_result.json` before it loads L3's final model. This uses the new
    opt-in `TB_FT_WAIT_REFIT` in `tb_finetune.py`; without the variable the run is unchanged.
  * L3's `config.json` is written only at its end, so the view uses a config rebuilt by `gen_ddp_config.py`. That
    rebuild equals the real `config.json` for L and L2 (no differing keys), and its logged keys equal L3's own CFG line.
    The job compares it with L3's real config at the end.
* **The L3, L3_tims and L2_tims reads start at their holdout ends.** Jobs `tb_eval_l3_ddp_adv_w` and
  `tb_eval_l3_tims_w` run on GPU1 lane a; `tb_eval_l2_tims_w` runs on GPU1 lane b. Each passes its base config as
  `tb_eval_strata.py`'s 5th argument. A fine-tuned config differs from its base only in training keys (checked on
  l_tims vs l_ddp_adv).
* **No job runs twice.** The lane-c and lane-d copies are commented out.

## Note: L3 resume stopped by its own watchdog (15:04 UTC per date -u)
* **What happened.** The `tb_l3_ddp_adv_r` watchdog counted its 45-minute grace from the job start (14:17:20Z). Data
  loading took 37 minutes under CPU load: rank 0 resumed only at 14:54:17Z. The watchdog therefore stopped L3 at
  15:02:25Z, while epoch 21 was in progress. This was Claude's error. About 1 hour was lost; no checkpoint or read was
  affected (epoch 20 remains the resume point).
* **The fix.** `tb_l3_ddp_adv_r2` arms its watchdog only after both ranks have logged RESUME, or after a first new
  checkpoint. A hang during data loading is still caught by the 3-hour NCCL timeout. `tb_l3_ddp_adv_r.sh` now execs r2,
  so a worker retry runs the corrected logic.

## Addendum TB-M7 (22:41 UTC per date -u), registered before the M7 measure read, before any vt0 overlap count and before any TB-M7 build
The owner asked at about 22:35 UTC to carry out as much as possible of: measure M7, register, build an inference-only Track
B kernel with M7, and prepare its slot. This addendum fixes the reads, the gate, the integration and the decision rule. It
changes nothing above.

**Source.** M7-light step 1 on node2 (`m7_expand_20261207/step1s`; code sha256 05759a9a…, commit 7f49f8b on
`claude/m7-expand-20261207`; seeds_v1 sha256 1696ecb1…). 719,202 seeds (COCONUT plus train structures, minus the 300 NP-DEV
panel keys), 30 tailoring rules applied at every matching site, one step. It is packed one row per standard IK14 into 50-Da
bands. It is an own build (track tag A); the private dataset `develuse/casmi26-m7-expand-v1` needs a source-registry entry
from the owner or Codex before any kernel uses it.

**Reads (both before the build):**
1. *Label-using, NP-DEV 300* (`m7_expand.py measure`): recovered panel identities overall and among the 11 with the right
   neutral mass but no PubChem candidate; products per ±10 ppm window (median, p90), all and not in PubChem, against the
   PubChem reference median of 4,330.
2. *Label-free*: the share of M7 standard IK14 already present in vt0 (ishankarnick/casmi26-vt0), and which recovered
   panel identities are also in vt0. This needs one vt0 key download on node2. If it cannot be done before the build, M7
   rows are not de-duplicated against vt0 by key beyond what the VT stage already does, and the report says so.

**Gate (all must hold, otherwise no TB-M7 build in this form):**
* M7 recovers at least 2 of the 11 absent-from-PubChem identities.
* If read 2 exists: at least 1 of those recovered identities is not in vt0.
* The median number of M7 products not in PubChem per ±10 ppm window is at most 2,000. That is about vt0's own expected
  window load (47.7M/105.9M × 4,330 ≈ 1,950), so the VT stage's load at most doubles.

**Integration.** M7 rows enter the existing VT stage (K33) as a second virtual source: same scoring, same insertion rule
(kmax 1, fill [3,8], notrestpos), same per-query caps. The route prior for M7 rows is one fixed value, the median vt0 route
prior, with no tuning. Exact code points follow from the VT code read; nothing else changes. The parent kernel is TB-fix if it
has scored and is not worse than base by more than 0.005; otherwise TB-base v2.
* UltraMS is not part of TB-M7. It scored 0 on the leaderboard in Track A (V39z 0.383 and V39ac 0.383 against V39s 0.385).
  It needs its own addendum.
* The inverse peel is not a separate stage. The kernel uses the existing path (adduct → window → metric-key dedup →
  scoring → top-25 export), including the K17 adduct fix if the parent is TB-fix.

**Forecast:** TB-M7 − parent between −0.005 and +0.011, centre +0.002. The ceiling is set by the 3.7% of NP-DEV identities
that are absent from PubChem, together with the low conditional rank of positional isomers.

**Decision:**
* TB-M7 − parent ≥ +0.005: TB-M7 becomes the Track B line.
* TB-M7 − parent ≤ −0.005: the parent stays, and M7 is not resubmitted without a new addendum.
* In between: no decision; the parent stays the reference.

**Timing:** build after both reads (or after read 1 with the read-2 note). Push when a Kaggle GPU session is free. Submit
after an exact-SHA review by a reviewer other than Claude and a synced allowlist entry, not before 8 December.

## Addendum TB-531 (00:05 UTC 08-12 per date -u), registered before the TB-531 build
The owner asked (08-12, about 00:00 UTC) to prepare the next submission with what we learned on 07-12 (the micrOTOF-Q
brochure, the timsTOF PASEF paper, evgendvorkin's EDA notebook and our m_005e53 top-25 trace). The 08-12 slots are
shared, and this addendum claims none of them.

**Source.** `sanpier/casmi26-lb-0-531-neural-rank-1-swap`, version 2.
* Kaggle API get_kernel at 00:03:37Z: the current version is 2, and its source sha256 266918c6… equals the pulled file
  byte for byte.
* The title says public LB 0.531. That score was not read from the API.
* It has the same 23 dataset sources, kernel source, competition, T4 and internet off as kozykappa v36 (our TB-base).
* ozertuu/silver-medals-0-531 and mizeroluckygall/…-neural-rank-1-swap are byte-identical to each other (ed0d878b…).
  They are this source plus one final-checks cell.

**Byte-level diff against kozykappa v36: 40 code cells against 39.**
1. Cell 30, the embedded analog assets. In `analog_core.py`, `TOP_NEIGHBOURS` changes from 8 to 12. The other four
   embedded files are sha-identical, the LightGBM ranker `analog_ranker3.txt` among them. Cell 31 drops the override
   that set 12, so the net behaviour is unchanged (N12 in both).
2. Cell 35 (e160). The decoded body gains one line in its `finally` block, which exports `_C2_E160_STATE` (the V10, V9,
   CrossPhys, V11, ICE and GL member scores). Nothing else changes.
3. New cell 38, the NEURAL RANK-1 SWAP (C2, arm a).
   * It acts only on ICE-blind lists, where neither ICE nor GL scored any candidate.
   * The challenger has the same formula and a different metric key, and all four neural scorers rank it above the
     leader. It takes rank 1 and the leader moves to rank 2.
   * At most 15 lists, those with the largest agreed margin. Lists with library_max ≥ 0.825 are excluded.
   * It starts only before 8.80 h. On any error the CSV is left byte-identical.
   * In a commit run it is a dry run that writes c2_real_dryrun.csv.

No new input and no new weights.

**Build.** `build_tb_531.py`. All 40 code cells are byte for byte, and the builder asserts the three differences above.
The added cells are the same as TB-base: a provenance markdown cell, the stage receipts (plus a C2 row) and the audit
writer.

**Forecast and read.**
* Public 0.531 ± 0.01, the reproduction rule as for TB-base.
* Read paired with TB-base v2 (59513297, forecast 0.527). Forecast TB-531 − TB-base: +0.004, band −0.004 to +0.010. This
  is the C2 effect alone.

**Decision.**
* If TB-531 is within ±0.01 of 0.531 and not below TB-base − 0.005, it becomes the Track B parent. TB-fix, TB-M7 and
  TB-ours are then rebuilt on it, each with its own amendment and a new exact-SHA review.
* Otherwise, stop and diagnose before stacking anything on it.
* TB-531 waits for no other score (amendment 14:12 UTC 07-12).

**Commit-run checks (visible placeholder; not a score).**
* The run is COMPLETE and the tb-audit line says passed.
* The C2 dry run raised no exception. Its fire count is recorded, and C2_START_MAX_H was not reached.
* The submission.csv diff against the TB-base v2 commit output is recorded, not gated.

**Not changed, on purpose.**
* E180X stays. In m_005e53 it demoted a probably synthetic, train-copy truth from rank 1 to rank 23 (VT then pushed it
  out). That is one placeholder example against a stage that measured +0.005 on the public board.
* No weight or threshold retune.

**GPU.** One T4 session is free (`casmi26-l1-ultrams-finetune-20261207` is running). TB-531 takes it before TB-fix.

## Amendment TB-fix parent (00:09 UTC 08-12 per date -u), before any TB-531-fix build
TB-fix (nb 32c61cb8, parent TB-base) was never pushed: no GPU session was free. It is superseded by **TB-531-fix**, which
carries the same single fix, the ExtLib K17 adduct deltas for [M-2H2O+H]+ and [M-H2O-H]-, on the parent TB-531.
* K17 is byte-identical between kozykappa v36 and sanpier v2, and `build_tb_fix.py --parent 531` asserts the same
  decoded K17 sha.
* Read against TB-531, with the same forecast and rule as TB-fix: −0.005 to +0.015, centre +0.003, decision ±0.005.
* It is pushed on the next free T4 session and submitted after its own exact-SHA review. It does not wait for TB-531's
  score.
* If TB-531 fails its own reproduction check, TB-531-fix is not read as a fix effect.
* TB-fix on TB-base is not pushed. It stays in git as the record of the earlier build.

## Results at the deploy-scorer cut-off, and amendment TB-ours parent (03:47 UTC 08-12 per date -u), before any TB-ours-l2tims build
**All three registered candidates for the 06:00Z cut-off have a complete read.** L_tims was read at 07:34, ens_ltims at
21:49 and L2_tims at 22:18 UTC on 07-12 (node2 file times are CET; converted here). L3 is not part of the cut-off. Nothing
can enter before 06:00Z, so writing the decision now changes timing only. The TB-ours-l2tims build still waits for 06:00Z,
as registered.

**Extended read** (strata_ext, every validation identity, kit candidate rule; gap = train sample of 2,000 identities):
| arm | A | B | T | ALL | train | gap% |
|---|---|---|---|---|---|---|
| L_tims | 0.4105 | 0.7506 | 0.8214 | 0.7277 | 0.8371 | 13.08 |
| L_s2_tims | 0.4056 | 0.7491 | 0.8223 | 0.7253 | 0.8146 | 10.96 |
| ens_ltims | 0.4245 | 0.7645 | 0.8347 | 0.7426 | 0.8332 | 10.87 |
| L2_tims | 0.4678 | 0.7871 | 0.8495 | 0.7667 | 0.9050 | 15.28 |

Noise band n_L: T 0.0007, ALL 0.0013 (as registered).

**Decisions by the registered rules:**
* ens_ltims − L_tims: T +0.0133, ALL +0.0150. Both exceed n_L, so ens_ltims passes its rule.
* L2_tims − L_tims: T +0.0281, ALL +0.0390. Both exceed n_L, so L2_tims passes its rule.
* **The registered text does not say which wins when both pass.** Tie-break, stated here with all numbers known: the
  candidate that beats the other by more than n_L on T and on ALL. L2_tims − ens_ltims: T +0.0148, ALL +0.0241. So
  **L2_tims is the TB-ours deploy scorer.** An ensemble that includes L2_tims was never registered, so it is not
  considered.
* Reported, not decision criteria: the train/val gap of L2_tims is 15.28% (L_tims 13.08%, ens_ltims 10.87%). On the kit
  candidate set, A is 0.482 for L2_tims against 0.491 for L2.

**Deploy artefact.** L2_tims refit `final_model.pt` (sha256 9152c751…; refit 9 epochs; holdout best epoch 9,
diagnostic 0.856). Packaged by make_tb_scorer_dataset.py as develuse/casmi26-tb-scorer-l2tims (manifest sha 40eee411…).
`tb_model.py` and `tb_features.py` are byte-identical to those of ltims. All 10 test-adduct ids are > 0 (19-row
embedding).

**Runtime check** (bench_20261208/bench_scorer.py, sha f03ed23c…; encode_spectra, batches of 64, 96 peaks, 12,800
synthetic spectra, node2 A6000 under load average about 266, so these are upper bounds):
* v80-size model (kit v1: width 192, 3 layers): 1.97 ms per spectrum.
* L_tims (width 384, 6 layers, the registered default): 5.01 ms per spectrum.
* L2_tims (width 512, 8 layers): 5.32 ms per spectrum.

The visible test has 1,213 spectra for 12 molecules, about 100 per molecule. For 400 molecules and two passes (final lists
and outside candidates), L2_tims adds at most about 5 minutes over v80, and about 25 s over L_tims. Runtime does not
change the choice.

**Amendment: parent TB-531.** The TB-531 addendum named TB-531 the parent for TB-ours if TB-531 passes. TB-531 has no score
yet. As with TB-531-fix, TB-ours is built on TB-531 now and read against TB-531.
* `build_tb_ours.py --parent 531` asserts the K9 and VT cells by decoded sha, as for the base. In TB-531 they are cells
  11 and 35. The VT-keep cell resets the bundle to v80 before cell 35, so the VT, the e160 part of cell 35 and the C2 swap
  (cell 38, which does not reference the ours slot) all use v80, as in TB-531.
* Kernel develuse/casmi26-tb-531-ours-l2tims, label TB-531-ours-l2tims.
* Forecast and rule unchanged: ours − parent −0.01 to +0.03, centre +0.008; decision ±0.005.
* Slot order: TB-531, then TB-531-fix, then TB-531-ours-l2tims. None waits for another's score. Each needs its own
  exact-SHA review and allowlist entry from Codex or the owner.
* The new dataset needs an inventory entry from Codex or the owner. This builder does not write the guard inputs.

**L3 / TB-ours2 status.** On 08-12 the L3 refit (`tb_l3_ddp_adv_r3`) stopped at about 00:23 UTC. Epoch 17 took 1,692 s
instead of about 200 s, and then rank 1 raised "Nonfinite loss". nvidia-smi now reports the A5000 as "GPU requires
reset". L3 has no `training_result.json`, so the L3_tims refit stage (`TB_FT_WAIT_REFIT`) is still waiting. The L3_tims
holdout stage ended at about 23:16 UTC on 07-12 (best epoch diagnostic 0.846). No L3 read is used here.

## Addendum: L3 dropped; ens_l2l and the L2 seed ensemble for TB-ours2 (05:14 UTC 08-12 per date -u), before any of these arms trains or is read
Owner, 08-12 about 05:05 UTC: use the A5000 and A6000 to the full; prepare and upload everything that may be needed.

**L3 and L3_tims are dropped.**
* The L3 refit stopped on a hardware fault (A5000 Xid 62/154 "GPU Reset Required" at about 01:03 UTC; rank 1 raised
  "Nonfinite loss" first, at about 00:23 UTC) and has no refit result.
* On the kit set L3 reads below L2 (ALL 0.752 vs 0.762, T 0.814 vs 0.824). The L3_tims holdout diagnostic is 0.846,
  below L2_tims's 0.856.
* The waiting L3_tims refit (lane 0b) and the waiting L3_tims read (gpu1 lane) are stopped. No L3 read enters any
  decision.

**New arms** (s2_adv split and candidate sets; reads with tb_eval_strata.py, extended read; noise band n_L as registered):
1. **ens_l2l** = z-mean of L2_tims and L_tims (best_validation_model.pt of each, each with its own config). This needs no
   training, and the read takes about an hour.
2. **L2_s2** = L2 (width 512, 8 layers, 8 heads, embedding 256) with training seed 20261123, on ONE GPU (the A6000; the
   A5000 is down). The same global batch as L2 (384 = 1 × 384 instead of 2 × 192) via `TB_L_SINGLE=1` in
   tb_train_ddp.py; everything else as L2. It is a seed member, not a replication of L2.
3. **L2_s2_tims** = L2_s2 fine-tuned on timsTOF test-adduct spectra (tb_finetune.py, as l2_tims).
4. **ens_l2tims** = z-mean of L2_tims and L2_s2_tims.

**Rules:**
* An ensemble replaces the TB-ours scorer (L2_tims) only if it beats L2_tims by more than n_L on T and on ALL. If both
  ensembles pass, the one that beats the other by more than n_L on T and on ALL wins. Otherwise the one with the higher
  ALL wins.
* Deployment needs a change to K9 so that the second-scorer slot scores two bundles and z-means them, as in the read.
  That change is written only if an ensemble passes, and it gets its own exact-SHA review.
* TB-ours2 is read against TB-ours (TB-531-ours-l2tims) at ±0.005. The last useful read stays 10-12 06:00 UTC.

**Priors:** ens_l2l − L2_tims on ALL −0.01 to +0.01 (L_tims is clearly weaker); ens_l2tims − L2_tims on ALL 0 to +0.02
(ens_ltims gave +0.015 over L_tims).

**Not done, with reasons.** In-run training in TB-531 takes about 14 minutes: Engine 2 rankers 621 s (fit plus features),
APRIOR 99 s, NPX 80 s, Engine 1 27 s. That is about 3% of a 9-hour run; most of the run is inference on the hidden
molecules. Freezing these fits is CPU work. Each frozen model would be an uploaded intermediate artefact that needs its
generation code (host ruling #2063), an inventory entry and a new review. It is parked until the TB-base v2 rerun time
(submitted 22:57 UTC 07-12) shows whether runtime is binding.

## Addendum: node2 restart, GPU allocation and a third L2 seed (06:20 UTC 08-12 per date -u), before any of these arms trains or is read
**Context.** Owner, 08-12 about 06:15 UTC: node2 has been restarted; restart the trainings. This addendum changes only
where the registered arms run, and adds one seed member. Everything not mentioned stays as in the addendum of 05:14 UTC.

**Allocation**, valid only if both GPUs pass the step-0 health check of the GPU guard session (develuse-d6):
* **A6000:** L2_s2 → L2_s2_tims, exactly as registered: one GPU, `TB_L_SINGLE=1`, global batch 384.
* **A5000:** L2_s3 → L2_s3_tims.
  * L2_s3 is the same recipe with training seed 20261124 (one GPU, `TB_L_SINGLE=1`, global batch 384).
  * If batch 384 does not fit in the A5000's 24 GB, L2_s3 is not run. The recipe is not changed to make it fit.
* **Reads** (ens_l2l first) run in a second lane on the A6000.
* If the A5000 is not healthy, the 05:14 plan applies unchanged on the A6000 alone.

**New arm.** ens3_l2tims = z-mean of L2_tims, L2_s2_tims and L2_s3_tims (best_validation_model.pt of each, extended read).

**Rule** (extends the 05:14 rule, same noise band n_L):
* ens3_l2tims competes only if L2_s3_tims exists by 10-12 00:00 UTC.
* Among the candidates that beat L2_tims by more than n_L on T and on ALL, the one with the higher ALL wins. A
  three-model ensemble is chosen over a two-model one only if it is higher on ALL by more than n_L.

**Prior.** ens3_l2tims − ens_l2tims on ALL: 0 to +0.01.

## Addendum: NVLink is GREEN, so the seeds run as L2 did (06:29 UTC 08-12 per date -u), before any of these arms trains or is read
**Context.** develuse-d6 reported GREEN at 06:26 UTC after the power cycle:
* both GPUs show Recovery Action None;
* NVLink is 4/4 on both;
* the NCCL all_reduce smoke runs at 43.8 GB/s;
* there has been no Xid since boot.

That restores the recipe L2 was trained with. This addendum replaces the allocation part of the previous addendum. The
arms, the ens3 arm and the rules stay.

**Seeds.**
* **L2_s2** (seed 20261123), then **L2_s3** (seed 20261124). Each is identical to L2: two GPUs over NVLink, 2 × 192 =
  global batch 384, `tb_train_ddp.py` with resume per epoch. Only `TB_L_SEED` differs.
* They run one after the other in the two-GPU lane. L2 took 4 h 41 m for 50 holdout and 46 refit epochs.
* `TB_L_SINGLE` is not used. Being exactly L2's recipe makes them true seed members.

**Fine-tunes and reads.**
* L2_s2_tims, L2_s3_tims and the reads run on the A6000 while the next DDP job runs. The A6000 has spare capacity, because
  the A5000 paces each DDP step.
* Fine-tunes run under `timeout` at 2 × their measured time.

**Fallback.** If a GPU faults during a DDP run, the stopped seed is not resumed on one GPU. The world size would change.
The 05:14 single-GPU plan on the A6000 applies for L2_s2. L2_s3 is then dropped.

**Cut-off for ens3_l2tims.** 09-12 12:00 UTC, the latest decision that can still feed TB-ours2 (deploy and review time
before its slot). This replaces "10-12 00:00".

### Addendum 08-12 07:40 UTC (Claude): TB-ours2 build and slot gating, written before any seed result
**Builder.** `build_tb_ours_ens.py NAME ARM1,ARM2[,ARM3]`, parent TB-531, read against TB-531-ours-l2tims.
* The single change: the second scorer of Stage 2 and of the outside-candidate stage is the per-molecule z-mean of the
  own arms, the same formula as `tb_eval_strata.py`.
* The VT keeps v80.
* Further arms are scored with hard asserts: per-arm sha, adduct ids, and a neural_ok rate ≥ public − 0.01. Nothing
  falls back silently.
* Harness test: `test_tb_ours_ens.py`. The z-mean equals the strata reference within 1e-6; misaligned arms and failing
  arms raise.

**Arms.** These follow the registered ensemble rule at the decision line (about 16:00Z, cut-off 09-12 12:00):
* ens3 = l2tims, l2s2tims, l2s3tims if the ens3 read clears it;
* ens2 if L2_s3 slips;
* no TB-ours2 if no ensemble clears the rule.

**Slot gating.** TB-ours2 gets a claim only after TB-531-ours-l2tims has an LB score, read against TB-531. TB-ours2
compares ensemble with single, which only matters if our scorer holds up in the stack.

**Runtime caveat.** Each further arm adds one final-list pass and one outsider pass before the time-budgeted stages:
* analog loop end at 7.25 h;
* optional stages at 7.5 h;
* parallax/provenance at 8.55/8.65 h;
* C2 abort at 8.9 h.

The estimate is a few minutes per pass. It is unmeasured: fast commit runs skip these stages, and rerun logs are not
visible. An LB difference between TB-ours2 and TB-531-ours therefore confounds the seed effect with any later stage that
lost time. That is noted here before the read.

### Addendum 08-12 11:05 UTC (Claude): L2_s2 crash, L2_s3 hang, resume plan, written before any restart
**Events** (node2, date -u):
* L2_s2 DDP: `RuntimeError('Nonfinite loss')` on rank 1 in refit epoch 12 at 09:28:46Z.
  * The holdout stage was complete: 41 epochs, best epoch 37, diagnostic 0.7486, best_validation_model.pt at 08:48Z.
  * resume_refit.pt holds refit epoch 11 of 37, with a finite loss of 2.534.
* L2_s3 DDP: started at 09:30:11Z and hung without an epoch. I terminated it at 10:50:58Z.
* GPU guard: Xid 109 CTX SWITCH TIMEOUT on GPU0 at 09:40:03Z, raised by the council llama-server that shares GPU0.

**The registered fallback** (addendum 06:20: "a GPU faults during a DDP run → single-GPU L2_s2, drop L2_s3") **is not
applied as written.**
* It assumed a dead A5000. Here GPU0 shares compute with a resident second context, and the guard reports both cards
  OK.
* The resume below keeps the world size (2), so the reason given for that rule ("the world size would change") does not
  apply.

**Resume L2_s2** with `tb_train_ddp_resume.py` (sha 22391149…). It is tb_train_ddp.py (5b3de468…) plus a guard of two
lines, asserted by make_tb_train_ddp_resume.py, and runs as the same job otherwise (DDP 2 × 192, seed 20261123, port
29656).
* The holdout stage is restored and returns unchanged, because it had already stopped by patience: bad 4 ≥ 4.
* The refit resumes from epoch 11 and runs to 37.
* Not bitwise identical to an uninterrupted run: the data stream is restored from the RNG state, but the per-rank
  augmentation seed is re-seeded from the epoch. Both are noted in the arm's reproduction notebook.
* The registered read uses best_validation_model.pt, which predates both events, so **the read is unaffected**. Only
  the deploy checkpoint (final_model.pt) comes from the resumed refit.

**Gate.** No DDP restart until the GPU guard (develuse-d6) has given a go for GPU0 after the Xid 109 and the council
llama-server is unloaded for the DDP window (bus #2126).

**After the restart:**
* L2_s2_tims, its read, and ens_l2tims run as registered.
* L2_s3 starts again from scratch, with the exact recipe and seed 20261124.
* The ens3 cut-off stays 09-12 12:00 UTC.

**If nonfinite occurs again on the resume with GPU0 unshared:**
* That points to a numerical cause, not contention.
* L2_s2's deploy checkpoint is then not used.
* ens_l2tims is read and decided as registered, but deploying it would need L2_s2's refit. TB-ours2 then uses ens_l2l
  (registered pass, 08:00Z) instead.

#### Amendment 08-12 11:03 UTC (Claude): the owner lifted the gate
* **Owner instruction (~11:00 UTC):** "pickup the gpu work that got stalled from checkpoints". This replaces the gate
  of the 11:05 addendum, which was to wait for d6's go and an unloaded llama-server. The request to d6 (bus #2126)
  stays open as a request; it no longer gates the restart.
* **L2_s3** had already been restarted automatically by the queue worker (worker2.sh retry after an Xid since the
  start of the try; try 2 at 10:52:29Z). It runs from scratch with the exact recipe (seed 20261124, port 29657); no
  checkpoint existed. Holdout epoch 1 finished at 10:58:40Z (diagnostic 0.246, 154.6 s).
* **L2_s2 refit resume** runs in parallel with L2_s3: `tb_l2_s2_ddp_resume` (DDP 0,1, port 29656), queued at
  11:02Z in lane gpu1.
  * Both DDP jobs share both GPUs symmetrically, so neither job has a single starved rank.
  * Measured SM use of the L2_s3 ranks alone was 50–58%, so the two jobs should run at least as fast together as
    one after the other.
* **L2_s2_tims:** the registered fine-tune job is unchanged. It runs after the resume via waiter `tb_l2_s2_tims_w2`
  (lane gpu0c, GPU0).
* **Downstream jobs are unchanged.** The read waiter `tb_eval_l2_s2_tims_w` and `tb_eval_ens_l2tims` stay in lane
  gpu0b. The L2_s3 chain (`tb_l2_s3_tims_w`, the reads, ens3) also stays as queued.
* **If the nonfinite recurs, the rule of the 11:05 addendum applies as written.** One change: GPU0 is not unshared
  (the llama-server is resident), so the "numerical cause" conclusion is weaker.

### Addendum 08-12 11:35 UTC (Claude): CV5, cross-validation built into the L2_tims training (owner: "Bouw CV in in de trainingen")
Written before any build or run. It changes no earlier registered decision. TB-531-fix, today's slot and the seed
ensembles (L2_s2, L2_s3) are independent of this addendum.

**Folds.**
* The universe is all 273,833 molecules of `s2_adv/work`. All are competition identities; data_audit.json lists 0
  external-only identities.
* Grouping is by the metric key (InChIKey-14 after RemoveStereochemistry and the canonical tautomer, RDKit 2026.03.3,
  `keyjoin_e180x.keys`). An unparsed key falls back to the kit key.
* `fold = int(sha256('casmi26-cv5-20261208|' + metric14).hexdigest(), 16) % 5`.
* Asserts:
  * every molecule is in exactly one fold;
  * no metric key spans two folds (this also closes the single tautomer pair found by the IK14 check).
* Logged per fold: identities, T identities (≥ 1 competition spectrum on timsTOF with a test adduct), spectra, and the
  overlap with the original s2_adv validation split.

**Fold work dirs** (`cv5/fold{k}/work`):
* symlinks to peaks.bin, metadata.bin, fingerprints.npy, data_audit.json and trackb_spectrum_meta.parquet of
  `s2_adv/work`;
* molecules.parquet and spectra.parquet rewritten with **only** the `split` column changed (asserted column by column);
* validation_candidates.npz by the kit's own `candidate_sets` rule: truth + 255 hard-pool decoys, the first 1,000
  validation identities.

**Training, per fold k.**
1. **Base:** the L2 recipe, unchanged in model and optimiser.
   * DDP 2 × 192 (global 384), TB_L_OVR width 512 / 8 layers / 8 heads / embedding 256, kit seed 20261023 (the L2
     seed), port 29658.
   * **Holdout stage only:** early stopping on fold k's validation identities, patience 4. No refit.
     `final_model.pt` = `best_validation_model.pt`.
   * Trainer: `tb_train_cv.py`, generated from `tb_train_ddp_resume.py` by `make_tb_train_cv.py` with asserted
     replacements: work dir from TB_CV_WORK, no refit stage, fold metadata in the result.
2. **timsTOF fine-tune:** the tb_finetune recipe (lr 5e-5, ≤ 15 epochs, patience 3) from the fold's base model, on the
   fold's work dir, holdout stage only (`refit_full = False`). Script `tb_finetune_cv.py`, generated the same way.
3. **Read:** tb_eval_strata.py on fold k's validation identities, with fold k's work dir and candidate sets:
   * the kit set (1,000 identities);
   * the extended set (all validation identities of the fold);
   * the train gap (2,000 seeded train identities of the fold).

**CV score (out-of-fold).**
* Per stratum (A, B, T, ALL) of the extended read: the identity-weighted mean over the 5 folds, which equals the mean
  over all identities.
* Also reported: per-fold values, the SD across folds, and per fold the train MRR, validation MRR and gap % (owner
  rule).

**Consequence (binding).** Every fold model trains on about 80% of the original s2_adv validation identities.
* **No fold model or fold ensemble is ever read on the fixed s2_adv split.**
* Comparisons are OOF against OOF (CV recipes) or on the leaderboard only.
* The fixed-split decisions (ens_l2l, ens_l2tims, ens3) stay as registered.

**Deploy role (conditional).** TB-ours-CV5 is the z-mean of the 5 fold fine-tune scorers in the TB-531-ours chassis
(build_tb_ours_ens.py, extended to 5 arms). It is built only if all of these hold:
* all 5 folds complete;
* a Kaggle CPU smoke with 5 scorers passes, plus a runtime check;
* a Kaggle T4 session is available before the 09-12 12:00 UTC cut-off (both sessions have been QUEUED since about
  06:00 today);
* a non-builder exact-SHA review passes.
The slot comes only after TB-531-ours has scored. Fold bundles get public reproduction notebooks, as every dataset
does.

**Scheduling.**
* Fold DDPs start only after both seed DDPs have an rc file (`tb_l2_s2_ddp_resume`, `tb_l2_s3_ddp`). This avoids a third
  DDP context, the starved-rank stall diagnosed earlier.
* Folds run one after another in lane gpu0d.
* Fine-tunes run on GPU0 (lane gpu0c) after their fold's DDP.
* Reads run after all fold DDPs have finished (lanes gpu0 and gpu1b).

**Retry.** A nonfinite loss without an Xid gives up to 2 resumes from resume_holdout.pt. Evidence that this is
meaningful: the L2_s2 resume passed refit epoch 12, the epoch of the crash, with a finite loss of 2.456 at 11:15Z.
Resumes are not bitwise identical (the augmentation seed is re-seeded per epoch).

**Expected.** About 1–1.5 h per fold DDP after about 14:30Z, so the OOF result lands in the night of 08–09 December or
the morning of 09-12.

### Addendum 08-12 14:15 UTC (Claude): Xid 109, one training job at a time, watchdog; written before any of these jobs trains or is read

* **What happened (UTC).** L2_s3 try 2 slowed from about 90 s to 388 s per epoch, then stood still after epoch 9 (11:20:31Z,
  diagnostic MRR 0.619). The L2_s2 refit resume (started next to it on the same two GPUs) wrote nothing after refit epoch 12
  (resume_refit.pt 11:15Z). At 11:58:06Z the kernel logged Xid 109 (CTX SWITCH TIMEOUT) on GPU0 (3b:00, A6000), and the L2_s2
  resume aborted (SIGABRT, rc 1). The lane-gpu1 worker only watches af:00, so it did not retry. GPU0 also holds the council
  llama-server (17.8 GB, since about 09:38Z). L2_s3 try 1 (09:28–10:51Z) also hung, alone among our jobs, with the council server
  present.
* **Rule from now on.** One training job (DDP or fine-tune) at a time on node2. Order: L2_s3 (worker try 3, resumes from epoch 9) →
  L2_s3 fine-tune (tb_l2_s3_tims_w, unchanged) → L2_s2 refit resume attempt 2 (`tb_l2_s2_ddp_resume2`, up to 3 tries after GPU0+1
  smoke tests) → L2_s2 fine-tune (`tb_l2_s2_tims_w3`, the registered tb_l2_s2_tims.sh on GPU0, up to 2 tries) → L2_s3 follow-up
  (`tb_l2_s3_ddp_r`: only if tb_l2_s3_ddp did not end rc 0; resume with the resume-guard script, then its fine-tune) → CV5 fold 0
  DDP (after w3, the follow-up and the ens3 read, unless L2_s3 has no fine-tuned model) → fold 0 fine-tune → fold 1 DDP → … →
  fold 4 fine-tune. Reads keep their own lanes.
* **Watchdog** (`ops_20261208/watchdog_ddp.sh`). A torchrun of ours (ports 29656/29657/29658, trackb_20261207/tb_train*) whose job
  log has not grown for 30 min, counted from the later of log mtime and process start, gets SIGTERM, and SIGKILL after 90 s. It
  killed the hung L2_s3 try 2 at 14:05:13Z (log age 9,882 s).
* **No recipe change.** Seeds, configs, the fine-tune and the CV5 design (addendum 11:35) are unchanged; only order, retries and
  the hang watchdog are new. The CV5 OOF moves to the morning of 09-12 or later; the ens3 cut-off (09-12 12:00 UTC) is unchanged.

## Amendment: TB-531-ours-l2tims prior after the L2Lead score (16:53Z 09-12 per date -u), before any TB-ours score
**Submission.** Owner 09-12 about 12:00Z: "Je mag de toegevoegde waarde eerst als submissie meten voor de TB-chasis".
The owner waived the missing independent exact-SHA review (allowlist entry `owner-waiver`, single use). TB-531-ours-l2tims
v1 (nb 1667767e…) goes in as slot 4 of 09-12. The live run of 12:44Z crashed on a DNS error and submitted nothing (Kaggle
list: 3 that day). The retry started at 16:44Z. The guard window 0.521–0.561 stays as registered.

**New facts, read before any TB-ours score.**
* Finalist-1-Safe-L2Lead (ref 59597225) scored 0.179, against Safe v3's 0.382. The only change was L2_tims as the finalize
  leader.
* Claude session 2 found no wiring defect: a kit-Scorer recompute matches `l2tims_score` to 2e-6.
* On the visible test (train copies, in-sample for L2) L2 top-1 is 253/400 against E5's 380/400, and MRR is 0.754 against
  0.969.
* E1b's 0.49 is biased toward library-like structures.

**Changed prior.** The prior for ours − TB-531 moves below the registered centre of +0.008. New centre −0.005, band −0.03
to +0.01. The decision rule ±0.005 is unchanged.
* Below −0.005: v80 stays the second scorer, and our L2 does not enter a TB final.
* Within ±0.005: no measurable added value.
* Above +0.005: L2 replaces v80 only in a variant still to be registered.

**Scope of the reading.** TB-ours keeps the sanpier anchor, so the result says nothing about a chassis with only our own
scorers (F1). F1, with the anchor replaced by our L2, is expected to fall given L2's in-sample numbers; it is not built.

**COMMIT_MODE.** The notebook's `COMMIT_MODE='smoke'` ranks 12 visible molecules in the commit run. The hidden rerun
scores all molecules, the same as TB-531 (0.531). The stage coverage of 12/400 in the log is therefore not a defect.
