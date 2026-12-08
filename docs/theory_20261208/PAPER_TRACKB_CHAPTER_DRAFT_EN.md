# Paper review note and draft chapter: Track B and our own scorer family (Claude, 8 December 2026)

## Review note on docs/paper_review_20261208 (Codex edition, PR #133)
* **Strengths.** Claims are labelled (C01–C17). The 0.80 / 95% arithmetic is correct (C25 = 0.842; T1 ≥ 0.65). Targets
  are framed as hypotheses. This matches `THEORY_MS2_ENERGY_AND_CEILING.md`.
* **Gap 1: Track B is absent.** This is the only route with measurements in the 0.50 range: the public 0.527/0.531 line
  reproduced as our own kernels, and our own GPU-trained scorers. A chapter is drafted below; please merge it as chapter
  5b or 7b.
* **Gap 2: the physics of energy deposition** (centre-of-mass energy, RRKM/QET breakdown, PASEF CE ramp) appears only in
  passing. Section 2–4 of `THEORY_MS2_ENERGY_AND_CEILING.md` can feed chapter 1. The hypotheses H1–H3 come with their
  tests.
* **Gap 3: the tactical problem register** (`docs/PROBLEM_REGISTER_2026-12-08.md`) should be an appendix. It gives every
  found problem a status and evidence, so readers can see what was fixed, refuted or parked.

---

## Draft chapter: Reproducing the public frontier, and replacing its scorers with our own

### Purpose
The public leaderboard line from 0.465 to 0.531 is built from many shared notebooks and checkpoints. We reproduce it as
our own kernels (Track B, owner exception: allowed in at most one of two finals). We then replace its components one at
a time with our own. Each replacement is measured on a fixed holdout before any slot is used.

### Reproductions (receipts)
| kernel | what | status |
|---|---|---|
| develuse/casmi26-tb-base-kozykappa-repro | public 0.527 notebook, rebuilt with a source registry | **LB 0.527** (ref 59513297): exact reproduction |
| develuse/casmi26-tb-531-sanpier-repro (nb e0ded37d…) | + C2 neural rank-1 swap (public 0.531) | commit run passes; slot pending (non-builder allowlist entry) |
| develuse/casmi26-tb-531-fix-extlib (nb 4ff54bc3…) | + ExtLib adduct deltas for [M-2H2O+H]+ and [M-H2O-H]- (they fell back to ±proton) | commit run passes; slot pending |
| develuse/casmi26-tb-531-ours-l2tims (nb 1667767e…) | + our L2_tims scorer as the second scorer | commit run since 08-12 06:02 UTC |

### Our scorer family: training and measured accuracy
**Setup.**
* All models use the sanpier kit's SpectrumCandidateModel code (Apache-2.0) and are trained only on the competition
  `train.parquet`.
* Hardware: node2 (RTX A6000 + RTX A5000, NVLink).
* One change per arm (PREREG_TRACKB):
  * **adv:** a corrected adduct vocabulary. Four of the 10 hidden-test adducts were mapped to the dimer id in the kit.
  * **L/L2:** scale-up, data-parallel over NVLink with in-batch negatives gathered across both GPUs.
  * **_tims:** fine-tune on timsTOF spectra in the 10 test adducts.

**Evaluation.** The extended read with `tb_eval_strata.py` on fixed validation identities, with the kit's candidate sets.
* **T:** the timsTOF stratum in the test adducts.
* **ALL:** all validation identities.
* **A/B:** harder strata.
* **gap%:** (train − validation) / train.

| arm | A | B | T | ALL | train | gap% |
|---|---|---|---|---|---|---|
| L (width 384, 6 layers) | 0.4098 | 0.7309 | 0.7839 | 0.7105 | n/a | 13.2 |
| L2 (width 512, 8 layers) | 0.4629 | 0.7720 | 0.8249 | 0.7507 | n/a | 16.2 |
| L_tims | 0.4105 | 0.7506 | 0.8214 | 0.7277 | 0.8371 | 13.1 |
| L_s2_tims (second seed) | 0.4056 | 0.7491 | 0.8223 | 0.7253 | 0.8146 | 11.0 |
| ens_ltims (z-mean of the two) | 0.4245 | 0.7645 | 0.8347 | 0.7426 | 0.8332 | 10.9 |
| **L2_tims** | **0.4678** | **0.7871** | **0.8495** | **0.7667** | 0.9050 | 15.3 |
| ens_l2l (z-mean of L2_tims and L_tims) | 0.4624 | 0.7891 | 0.8544 | 0.7697 | 0.8971 | 14.2 |

* **Reference:** the public v80 recipe retrained under the same protocol reads ALL 0.663.
* **Noise band** (seed pair): T 0.0007, ALL 0.0013.

**Readings**
1. **Scale helps.** L → L2: +0.041 on T and +0.040 on ALL, but the train/validation gap grows from 13.2% to 16.2%.
2. **timsTOF adaptation helps most where the hidden test lives.** L → L_tims: +0.038 on T against +0.017 on ALL. This is
   consistent with hypothesis H2 in the theory chapter: instrument transfer behaves like a shift in the internal-energy
   distribution.
3. **Seed ensembles add about 0.015 and narrow the gap** (ens_ltims against L_tims). An L2 seed ensemble (L2_s2, L2_s3)
   is training. Its decision rule is registered.

### Key-space correctness for correct SMILES
The metric key is IK14 after RemoveStereo and the canonical tautomer. Raw ≠ metric for 6.6% of pool SMILES.
* **K13 (DocPrior join):** label-free check on 30,000 pool rows; gap 0 pp, no fix.
* **E180X (training-key demotion):** check running.
* **Fix rule:** a fix only if a hit-rate gap is ≥ 2 pp.

### Reproducibility
* Every own dataset gets a public reproduction notebook when it is created.
* The first is develuse/casmi26-tb-scorer-l2tims-repro. Its competition-free verify mode reproduces the node2 golden scores (max abs diff 0.0 on Kaggle CPU) from
  synthetic spectra, and its full mode holds the exact generation chain.

### Infrastructure lessons
* **CPU contention.** A two-GPU job is only as fast as its slowest rank. On a shared host, CPU-heavy jobs on the same
  NUMA node stretched epoch 1 to 2,076 s, against 94 s with the host quiet.
* **GPU recovery.** After an Xid 62 the only safe recovery was a full power cycle.
