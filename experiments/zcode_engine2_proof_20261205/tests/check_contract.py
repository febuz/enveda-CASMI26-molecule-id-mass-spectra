"""Synthetic checks of the frozen runtime contract (issue #56, train.py 7b792448, runtime 4da1b42c). Tiny arrays, no torch, no real data. Usage: python check_contract.py"""
import sys, json, hashlib
from pathlib import Path
import numpy as np
SRC = Path(__file__).resolve().parents[2]/'own_engine2_recovery_20261205'
assert hashlib.sha256((SRC/'train.py').read_bytes()).hexdigest() == '7b792448929257592a42a5902f8a6c0f2abb7cc7f05b78d0444f2dcad6871f3c', 'not the frozen source'
sys.path.insert(0, str(SRC))
from runtime_contract import (engine2_candidate_features, engine2_merge_peaks, engine2_sample_rows,
                              engine2_row_batch, engine2_fp_rows)
from recovered_prepare.common import own_peaks, own_structure, own_role, ADDUCTS

out = {}
# ---- 1. candidate features: reference formulas + edge cases
rng = np.random.default_rng(0)
nb = 40
prior = np.clip(rng.uniform(.02, .3, nb), 1e-5, 1-1e-5)
p = np.clip(prior + rng.normal(0, .15, nb), 1e-5, 1-1e-5); q = np.clip(prior + rng.normal(0, .15, nb), 1e-5, 1-1e-5)
c = (rng.uniform(size=(5, nb)) < prior).astype(float)
mass = np.array([300., 300.001, 300.003, 300.005, 299.99])
f = engine2_candidate_features(p, q, c, mass, 300., prior)
def ref(c, p, q, prior, m, qm):
    llp = np.mean(c*np.log(p)+(1-c)*np.log1p(-p)); llq = np.mean(c*np.log(q)+(1-c)*np.log1p(-q))
    mean = (p+q)/2
    llr = np.mean(c*np.log(mean/prior)+(1-c)*np.log((1-mean)/(1-prior)))
    tp = (c*p).sum()/(p.sum()+c.sum()-(c*p).sum())
    return [tp, llp, llr, abs(m-qm)/qm*1e6]
r = np.array([ref(c[i], p, q, prior, mass[i], 300.) for i in range(5)])
out['features_match_reference'] = {'tanimoto': bool(np.allclose(f[:, 0], r[:, 0], atol=1e-6)), 'loglik': bool(np.allclose(f[:, 2], r[:, 1], atol=1e-5)),
                                   'llr': bool(np.allclose(f[:, 4], r[:, 2], atol=1e-5)), 'ppm': bool(np.allclose(f[:, 5], r[:, 3]))}
# prior-only prediction: all candidates get the same loglik and the same llr -> no information
fp = engine2_candidate_features(prior, prior, c, mass, 300., prior)
out['prior_only_spread'] = {'loglik_ptp': float(np.ptp(fp[:, 2])), 'llr_ptp': float(np.ptp(fp[:, 4])), 'tanimoto_ptp': float(np.ptp(fp[:, 0]))}
# exact prior value 0 or 1 without clipping (bit with count 0 in train is impossible after the mask, but check the guard)
try:
    p0 = p.copy(); p0[0] = 1.0
    engine2_candidate_features(p0, q, c, mass, 300., prior); out['prob_exactly_1_rejected'] = False
except ValueError as e:
    out['prob_exactly_1_rejected'] = True
# fp32 rounding: can two different candidates get identical float32 features? (tie risk at the end of a list)
big = 6710; pr = np.clip(rng.uniform(.01, .2, big), 1e-5, 1-1e-5); pp = np.clip(pr + rng.normal(0, .1, big), 1e-5, 1-1e-5)
cc = (rng.uniform(size=(2000, big)) < pr).astype(float)
ff = engine2_candidate_features(pp, pp, cc, np.full(2000, 300.), 300., pr)
out['float32_loglik_distinct_of_2000'] = int(len(np.unique(ff[:, 2])))

# ---- 2. merge: order invariance, weighting, 0.01 Da binning
v1m, v1i = own_peaks([50., 75., 100.], [.2, 1., .5], 150.); v2m, v2i = own_peaks([75.001, 120.], [1., .3], 150.)
a = engine2_merge_peaks([v1m, v2m], [v1i, v2i], 150.); b = engine2_merge_peaks([v2m, v1m], [v2i, v1i], 150.)
out['merge_order_invariant'] = bool(np.array_equal(a[0], b[0]) and np.array_equal(a[1], b[1]))
out['merge_75Da_relative_to_50Da'] = [float(x) for x in (a[1][np.argmin(abs(a[0]-75))], a[1][np.argmin(abs(a[0]-50))], a[1][np.argmin(abs(a[0]-100))], a[1][np.argmin(abs(a[0]-120))])]
# a view with ONE strong peak gets the same weight as a view with 30 weaker peaks (max-normalisation per view)
many_m, many_i = own_peaks(np.linspace(50, 140, 91).tolist(), (np.ones(91)*.5).tolist(), 150.)
one_m, one_i = own_peaks([100.], [1.], 150.)
mm = engine2_merge_peaks([many_m, one_m], [many_i, one_i], 150.)
out['merge_one_peak_view_vs_91_peak_view'] = {'intensity_at_100': float(mm[1][np.argmin(abs(mm[0]-100))]), 'intensity_at_50': float(mm[1][np.argmin(abs(mm[0]-50))])}
# merge of one view with itself doubles intensity scale but keeps relative intensities
s1 = engine2_merge_peaks([v1m, v1m], [v1i, v1i], 150.)
out['merge_view_with_itself_keeps_shape'] = bool(len(s1[0]) == len(v1m) and np.allclose(s1[1], v1i))

# ---- 3. own_peaks vs the architecture's own prep_peaks (parity on random spectra)
src = (SRC/'vendor/fpmodel.py').read_text()
body = src[src.index('def prep_peaks'):src.index('class SinEmb')]   # verbatim upstream function (needs no torch)
ns = {'np': np, 'MAX_PEAKS': 128}; exec(body, ns); prep_peaks = ns['prep_peaks']
diff = 0; n = 0; stats = []
for t in range(400):
    k = int(rng.integers(1, 400)); prec = float(rng.uniform(150, 900))
    m = np.sort(rng.uniform(20, prec*1.05, k)); v = rng.uniform(0, 1, k)**3
    if rng.random() < .3:   # realistic dirt: a peak above the precursor, zero intensity, exact ties
        m = np.append(m, [prec+2.0, prec-30.]); v = np.append(v, [1., 0.])
    if rng.random() < .3:
        m = np.append(m, m[:6] + 1e-9); v = np.append(v, v[:6])
    x = own_peaks(m.tolist(), v.tolist(), prec); y = prep_peaks(np.asarray(m, float), np.asarray(v, float), prec)
    same = x[0].shape == y[0].shape and np.array_equal(x[0], y[0]) and np.array_equal(x[1], y[1])
    diff += not same; n += 1; stats.append(len(x[0]))
out['own_peaks_vs_prep_peaks'] = {'spectra': n, 'different': diff, 'mean_peaks_kept': round(float(np.mean(stats)), 1)}

# ---- 4. role split sizes and the dev validation sample (512 rows with replacement)
keys = [hashlib.sha256(f'k{i}'.encode()).hexdigest()[:14] for i in range(91004)]
roles = [own_role(k, 'own-fp-canonical-20261204-v1') for k in keys]
counts = {r: roles.count(r) for r in ('train', 'ranker', 'dev', 'holdout')}
devpos = np.flatnonzero(np.array([('train','ranker','dev','holdout').index(r) for r in roles]) == 2)
u = [len(np.unique(np.random.default_rng(s).choice(devpos, 512, replace=True))) for s in range(200)]
out['roles_at_91004'] = counts
out['dev_validation_sample'] = {'rows_drawn': 512, 'unique_identities_mean': round(float(np.mean(u)), 1), 'share_of_dev': round(float(np.mean(u))/counts['dev'], 3)}

# ---- 5. learning-rate schedule under the 7200 s cap (measured 0.18 s/step, bus #1683)
lr = 2e-4
def sched(step, target):
    warm = min(1., (step+1)/2000); cos = .5*(1+np.cos(np.pi*min(step, target)/target)); return lr*warm*cos
plan = {}
for name, target in (('single', 24000), ('merged', 50000)):
    reach = min(target, int((7200-30)/0.18))
    plan[name] = {'target_steps': target, 'steps_reachable_at_0.18s': reach, 'truncated': reach < target,
                  'lr_at_end_rel': round(sched(reach, target)/lr, 4), 'seconds_at_target': round(target*0.18)}
out['lr_schedule'] = plan
# if the merged phase is slower (merges + larger effective load), e.g. 0.20 s/step
reach = int((7200-30)/0.20); out['lr_schedule']['merged_at_0.20s'] = {'steps': reach, 'lr_at_end_rel': round(sched(reach, 50000)/lr, 4)}
# the invariants this review relies on
assert all(out['features_match_reference'].values()) and out['prior_only_spread']['llr_ptp'] == 0.
assert out['merge_order_invariant'] and out['merge_view_with_itself_keeps_shape']
assert out['own_peaks_vs_prep_peaks']['different'] == 0, out['own_peaks_vs_prep_peaks']
assert out['lr_schedule']['single']['truncated'] is False and out['lr_schedule']['merged']['truncated'] is True
print(json.dumps(out, indent=1))
