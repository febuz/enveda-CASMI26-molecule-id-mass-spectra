"""Run the PATCHED SharedCandidateMatrix.apply_bruker_timstof_error_correction on a real e5_dump and compare with
v3_cal_eval.py variant C (signed, -2.0, 1.1, no shrinkage) and with the unpatched method (variant A)."""
import importlib.util, json, sys, types
import numpy as np
import polars as pl
SMR_OLD, SMR_NEW, O = sys.argv[1:4]
d = pl.read_parquet(f'{O}/e5_dump.parquet', columns=['molecule_id', 'cand_key', 'mass', 'mass_error_ppm', '_e5']).rename({'_e5': 'e5_unbiased'})
gs = d.group_by('molecule_id', maintain_order=True).len()['len'].to_numpy()
def run(path, **kw):
    name = 'smr_' + str(abs(hash(path))); spec = importlib.util.spec_from_file_location(name, path); mod = importlib.util.module_from_spec(spec); sys.modules[name] = mod; spec.loader.exec_module(mod)
    o = object.__new__(mod.SharedCandidateMatrix); o.candidates = d; o.gsizes = gs; o.stage_timings = {}; o.diagnostics = {}; cap = {}
    o.add_evidence_channel = lambda name, arr, z_normalize=True: cap.__setitem__(name, np.asarray(arr))
    out = o.apply_bruker_timstof_error_correction(**kw)
    return np.asarray(out), o.candidates['mass_error_ppm_bruker_corr'].to_numpy(), o.diagnostics['bruker_timstof_correction']
a_old, c_old, dg_old = run(SMR_OLD, timstof_bias_ppm=1.20, timstof_sigma_ppm=2.40)
a_def, _, _ = run(SMR_NEW, timstof_bias_ppm=1.20, timstof_sigma_ppm=2.40, emp_weight_cap=0.50)
a_new, c_new, dg_new = run(SMR_NEW, timstof_bias_ppm=-2.0, timstof_sigma_ppm=1.1, emp_weight_cap=0.0)
# independent reference for variant C
sys.argv = ['x', O, 'pool_check_safe_v3.parquet', '/dev/null']
src = open('v3_cal_eval.py').read().split("V = {")[0]; ns = {}; exec(src, ns)
ref = ns['cal'](ns['signed'], -2.0, 1.1, False, 0, 0)
ref_old = ns['cal'](ns['ab'], 1.2, 2.4, True, -6, 8)
print(json.dumps(dict(old_matches_variantA=float(np.max(np.abs(a_old - ref_old))), new_matches_variantC=float(np.max(np.abs(a_new - ref))),
                      signed_groups=dg_new.get('signed_ppm_groups'), groups=len(gs), diag_new=dg_new,
                      patched_with_old_args_changes_scores=float(np.max(np.abs(a_def - a_old))),
                      corr_new_q=[round(float(x), 2) for x in np.quantile(c_new, [.05, .5, .95])])))
