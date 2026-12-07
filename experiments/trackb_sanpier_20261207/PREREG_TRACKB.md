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
