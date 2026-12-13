"""V3 (cap-0385, 09-12): signed ppm in the Stage-9 Bruker timsTOF mass calibration.

Defect: numeric_contract.pair_features writes mass_error_ppm = |m_cand - M_query| / M_query * 1e6 (abs).
shared_matrix_runtime.apply_bruker_timstof_error_correction treats it as signed (prior bias +1.2,
asymmetric window -6..+8), so the channel cannot tell +2 ppm from -2 ppm.

Measured (visible test = real timsTOF train spectra, safe-l2pc v1 + probe 07-12 e5_dumps):
the truth's signed error (cand - query)/query is median -2.03 ppm, 98 % negative, q01 -4.2 / q99 +0.55.
The +1.2 prior therefore has the wrong sign as well; a "signed fix" that keeps +1.2 lowers the
mass-only MRR from 0.635 to 0.390 (v3_cal_eval.py variant E). Signed with prior -2.0 / sigma 1.1 and no
E5-top-15 shrinkage: mass-only MRR 0.635 -> 0.752 (variant C).

The sign is recovered exactly per query: every candidate shares one query mass M, so M is the root of
|m_i - M| / M = e_i that fits all candidates (residual 0.0 ppm on 400/400 molecules).

PATCH_SMR applies to the embedded shared_matrix_runtime.py; PATCH_CALL to the notebook cell that calls
CTX.apply_bruker_timstof_error_correction. Every anchor must occur exactly once.
"""

SIGNED_BLOCK = '''neginf=0.0,
        )
        # V3 cap-0385: mass_error_ppm arrives as |ppm| (numeric_contract.pair_features uses abs()).
        # Recover the sign exactly per query: all candidates share one query mass M, so M is the root of
        # |m_i - M| / M = e_i that fits every candidate. Groups that do not fit (> 0.5 ppm) keep |ppm|.
        signed_groups = 0
        if "mass" in df.columns and n and float(np.min(raw_ppm)) >= 0.0:
            m_all = np.nan_to_num(df["mass"].to_numpy().astype(np.float64), nan=0.0, posinf=0.0, neginf=0.0)
            p0 = 0
            for sz0 in self.gsizes:
                sz0 = int(sz0)
                m_g, e_g = m_all[p0 : p0 + sz0], raw_ppm[p0 : p0 + sz0] * 1e-6
                ok_g = (m_g > 0.0) & (e_g < 50e-6)
                if ok_g.any():
                    j0 = int(np.argmax(np.where(ok_g, e_g, -1.0)))
                    best = None
                    for M0 in (m_g[j0] / (1.0 + e_g[j0]), m_g[j0] / (1.0 - e_g[j0])):
                        r0 = float(np.median(np.abs(np.abs(m_g[ok_g] - M0) / M0 - e_g[ok_g])))
                        if best is None or r0 < best[0]:
                            best = (r0, M0)
                    if best[0] <= 0.5e-6:
                        raw_ppm[p0 : p0 + sz0] = np.where(m_g > 0.0, (m_g - best[1]) / best[1] * 1e6, raw_ppm[p0 : p0 + sz0])
                        signed_groups += 1
                p0 += sz0
        inst_list'''

PATCH_SMR = [
    ('signature',
     'timstof_sigma_ppm: float = 2.40,',
     'timstof_sigma_ppm: float = 2.40,\n        emp_weight_cap: float = 0.50,'),
    ('signed recovery',
     'neginf=0.0,\n        )\n        inst_list',
     SIGNED_BLOCK),
    ('shrinkage window centred on the prior',
     'in_win = in_win[(in_win >= -6.0) & (in_win <= 8.0)]',
     'in_win = in_win[np.abs(in_win - prior_bias) <= 7.0]'),
    ('shrinkage weight cap',
     'w_emp = min(len(in_win) / 15.0, 0.50)',
     'w_emp = min(len(in_win) / 15.0, emp_weight_cap)'),
    ('diagnostics',
     '"prior_bias_ppm": timstof_bias_ppm,',
     '"prior_bias_ppm": timstof_bias_ppm,\n            "signed_ppm_groups": signed_groups,\n            "emp_weight_cap": emp_weight_cap,'),
]

CALL_OLD = 'CTX.apply_bruker_timstof_error_correction(timstof_bias_ppm=1.20, timstof_sigma_ppm=2.40)'
CALL_NEW = 'CTX.apply_bruker_timstof_error_correction(timstof_bias_ppm=-2.0, timstof_sigma_ppm=1.1, emp_weight_cap=0.0)'


def _once(s, old, new, what):
    c = s.count(old)
    if c != 1:
        raise AssertionError(f'V3 anchor {what!r}: found {c}x, expected exactly 1')
    return s.replace(old, new)


def apply_smr(src):
    for what, old, new in PATCH_SMR:
        src = _once(src, old, new, what)
    return src


def apply_call(cell_src):
    return _once(cell_src, CALL_OLD, CALL_NEW, 'calibration call')
