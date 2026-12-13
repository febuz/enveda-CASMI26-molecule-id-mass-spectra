# cap-0385 V3: signed ppm in the timsTOF mass calibration (09-12)

- `v3_signed_ppm_patch.py`: exact-once patch for the embedded `shared_matrix_runtime.py` (`apply_smr`) and the cell-13 call (`apply_call`).
- Evidence (node2 `cap0385_20261209/`, visible test = real timsTOF train spectra):
  - `signed_ppm_check.py` → `signed_ppm_check.json`: sign recovered exactly (residual 0.0 ppm, 400/400); truth signed error median −2.03 ppm, 98 % negative.
    Same in the 07-12 probe without the mass anchor (−2.09).
  - `signed_ppm_tail.py`: q01 −4.2 / q99 +0.55; window [−5.5, +1.5] keeps 397/400 truths; [M+H]+ −2.14, [M-H]- −1.36.
  - `v3_cal_eval.py` → `v3_cal_eval_safe_l2pc.json`: mass-only MRR@25 current 0.635, signed −2.0/1.1 0.752, naive signed +1.2 0.390.
    With z(E5) on the visible test 1/400 rank-1 change (E5 is in-sample there, so this count is a lower bound for the hidden test).
  - `test_v3_signed_ppm.py`: the patched method equals variant C exactly (max diff 0.0); the unpatched method equals variant A (0.0).
- `l2_recompute_check.py` → `l2_recompute_safe_l2pc.json`: the L2Lead 0.179 diagnosis (notebook L2 = kit Scorer, 2e-6).
