"""G-test legs G2 (label-free test-side checks) and G3 (pooled magnitude). Claude, 6 December 2026.

Pre-registration: PREREG_P1_P3.md, addendum 22:17 UTC "G-test". Diagnostics only: no pre-registered decision changes.
Data: dev frames e5full (R3TRAIN OOF + R3DEV + FRESHDEV arm scores from e_arms), test = V39aa output (arm_views_E1S.parquet,
400 views; no labels exist or are used on the test side).
* PIN(arm) = keep the E0 top-1 and order ranks 2.. by the arm. On the test V39aa kept all 400 views (p >= theta), so
  PIN(E1S) is exactly V39aa's test behaviour; it is evaluated on every dev view, without the gate.
* G2a: does the E0 top-1 dmax/library separate lock_c1 from lock_c23 (dev, AUC)? Binned mixture fit of the class-1 share
  q among the test's locked views (bins dmax x library); compared with the S3 assumption (lock_c1 0.128 of all views).
* G2b: domain classifier dev views vs test views on the gate features (E1S); 5-fold AUC; importance weights (odds, clip 20,
  mean 1); Kish ESS; implied class-1 share; importance-weighted delta MRR@25 per arm and PIN(arm).
* G3: pooled delta per stratum over all cohorts (lock_c23: about 352 views), identity bootstrap 1,000, seed 20261206;
  per-cohort lock_c23 deltas shown for heterogeneity. Post hoc magnitude.
Usage: POLARS_MAX_THREADS=8 python3 g_test.py OUT_JSON TEST_DIR. CPU only, no pandas.
"""
import glob, hashlib, json, os, sys, time
from pathlib import Path

import numpy as np
import polars as pl
import lightgbm as lgb

T0 = time.monotonic(); OUT = Path(sys.argv[1]); TEST = Path(sys.argv[2])
J = '/media/knight2/claude-data/knight1/joint_matrix_20261206'
E5F, EA = os.environ.get('E5F', f'{J}/e5full'), os.environ.get('EA', f'{J}/e_arms')
ARMS = os.environ.get('ARMS', 'E1S,E1U,E2,E1UD').split(',')
S3W = {'lock_c1': .128, 'lock_c23': .842, 'unlocked': .030}
GF = ['b_margin', 'a_margin', 'u_margin', 'b1_dmax', 'b1_dmargin', 'b1_library', 'agree_a', 'agree_u', 'n_cand']
sha = lambda p: hashlib.file_digest(open(p, 'rb'), 'sha256').hexdigest()[:16]
log = lambda **k: print(json.dumps({'t': round(time.monotonic() - T0), **k}), flush=True)
rng0 = lambda: np.random.default_rng(20261206)

parts = [f for f in sorted(glob.glob(f'{E5F}/*_p*.parquet')) if not f.endswith('_universe.parquet')]
d = (pl.scan_parquet(parts).filter(~pl.col('_group').is_null())
     .select('_group', 'key', 'cls', 'cohort', 'mid', 'cand_key', 'label', 'baseline', 'dmax', 'dmargin', 'library').collect())
inputs = {}
for a in ARMS:
    fs = [f'{EA}/{n}_scores_{a}.parquet' for n in ('r3train_oof', 'r3dev', 'freshdev')]
    s = pl.concat([pl.read_parquet(f, columns=['_group', 'cand_key', f's_{a}']) for f in fs])
    assert s.select(pl.struct('_group', 'cand_key').n_unique()).item() == s.height
    d = d.join(s, on=['_group', 'cand_key'], how='left'); inputs[a] = {Path(f).name: sha(f) for f in fs}
uf = [f'{J}/u_r3/scores_long_u_r3.parquet', f'{J}/u_r3/scores_long_u_FRESHDEV.parquet']
d = d.join(pl.concat([pl.read_parquet(f, columns=['mid', 'cand_key', 'score']) for f in uf]).rename({'score': 'u'}), on=['mid', 'cand_key'], how='left')
inputs['u'] = {Path(f).name: sha(f) for f in uf}
log(stage='loaded', rows=d.height, views=d['_group'].n_unique())

rk = lambda c: pl.col(c).fill_null(-1e18).rank('ordinal', descending=True).over('_group')
d = d.sort('_group', 'cand_key').with_columns(rk('baseline').alias('r0'))
for a in ARMS:
    d = d.with_columns(rk(f's_{a}').alias(f'ra_{a}'),
                       pl.when(pl.col('r0') == 1).then(pl.lit(1e30)).otherwise(pl.col(f's_{a}').fill_null(-1e18)).alias(f'_p_{a}'))
    d = d.with_columns(rk(f'_p_{a}').alias(f'rp_{a}')).drop(f'_p_{a}')
RR = lambda r: pl.when(pl.col('label').cast(pl.Boolean) & (pl.col(r) <= 25)).then(1.0 / pl.col(r)).otherwise(0.0).max()
f1 = lambda c, r: pl.col(c).filter(pl.col(r) == 1).first()
f2 = lambda c, r: pl.col(c).filter(pl.col(r) == 2).first()
V = d.group_by('_group').agg(
    pl.col('key').first(), pl.col('cls').first(), pl.col('cohort').first(), pl.len().alias('n_cand'),
    RR('r0').alias('rr_E0'), *[RR(f'ra_{a}').alias(f'rr_{a}') for a in ARMS], *[RR(f'rp_{a}').alias(f'rr_PIN_{a}') for a in ARMS],
    (f1('baseline', 'r0') - f2('baseline', 'r0')).alias('b_margin'),
    (f1('s_E1S', 'ra_E1S') - f2('s_E1S', 'ra_E1S')).alias('a_margin'),
    f1('dmax', 'r0').alias('b1_dmax'), f1('dmargin', 'r0').alias('b1_dmargin'), f1('library', 'r0').alias('b1_library'),
    (f1('cand_key', 'ra_E1S') == f1('cand_key', 'r0')).cast(pl.Int8).alias('agree_a'),
    pl.col('u').max().alias('_umax'), f1('cand_key', 'r0').alias('_b1'),
    pl.col('cand_key').sort_by(pl.col('u').fill_null(-1e18), descending=True).first().alias('_u1'),
    pl.col('u').fill_null(-1e18).sort(descending=True).slice(1, 1).first().alias('_u2'))
V = V.with_columns((pl.col('_umax') - pl.col('_u2')).alias('u_margin'), (pl.col('_u1') == pl.col('_b1')).cast(pl.Int8).alias('agree_u'),
                   pl.when(pl.col('b1_dmax') < 0.7).then(pl.lit('unlocked')).when(pl.col('cls') == 'class1').then(pl.lit('lock_c1'))
                   .otherwise(pl.lit('lock_c23')).alias('stratum')).drop('_umax', '_b1', '_u1', '_u2').sort('_group')
uni = pl.scan_parquet(sorted(glob.glob(f'{E5F}/*_universe.parquet'))).select(pl.col('gid').alias('_group'), 'key', 'cls', 'cohort').unique().collect()
miss = uni.join(V.select('_group'), on='_group', how='anti')   # views with no rows: RR 0 for every arm, unlocked
log(stage='views', views=V.height, views_without_rows=miss.height)
T = pl.read_parquet(TEST / 'arm_views_E1S.parquet')
res = {'what': 'G-test G2/G3 (PREREG 22:17 UTC)', 'inputs': inputs, 'test_dir': str(TEST), 'test_views': T.height,
       'test_arm_views_sha': sha(TEST / 'arm_views_E1S.parquet'), 'dev_views': V.height, 'dev_views_without_rows': miss.height}


def auc(y, s):
    o = np.argsort(s, kind='mergesort'); r = np.empty(len(s)); r[o] = np.arange(1, len(s) + 1)
    # average ranks for ties
    _, inv, cnt = np.unique(s, return_inverse=True, return_counts=True); sums = np.bincount(inv, r); r = (sums / cnt)[inv]
    n1 = y.sum(); n0 = len(y) - n1
    return float((r[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0)) if n1 and n0 else None


# ---------------- G2a: dmax / library separation and the test class-1 share ----------------
L = V.filter(pl.col('stratum') != 'unlocked')
y1 = (L['stratum'] == 'lock_c1').to_numpy().astype(int)
g2a = {'dev_locked_views': {'lock_c1': int(y1.sum()), 'lock_c23': int(len(y1) - y1.sum())},
       'auc_b1_dmax_c1_vs_c23': auc(y1, L['b1_dmax'].to_numpy()), 'auc_b1_library_c1_vs_c23': auc(y1, L['b1_library'].fill_null(0).to_numpy().astype(float))}
for nm, x in (('dev_lock_c1', L.filter(pl.col('stratum') == 'lock_c1')), ('dev_lock_c23', L.filter(pl.col('stratum') == 'lock_c23')), ('test', T)):
    g2a[f'{nm}_dmax_ge_0.99'] = round(float((x['b1_dmax'] >= .99).mean()), 4); g2a[f'{nm}_dmax_eq_1'] = round(float((x['b1_dmax'] >= .99999).mean()), 4)
    g2a[f'{nm}_library_mean'] = round(float(x['b1_library'].fill_null(0).mean()), 4)
g2a['test_locked_share'] = round(float((T['b1_dmax'] >= .7).mean()), 4)
EDG = [.7, .8, .9, .95, .99, .99999, 1.01]
binid = lambda x: np.digitize(x['b1_dmax'].to_numpy(), EDG[1:-1]) * 2 + (x['b1_library'].fill_null(0).to_numpy() > 0.5).astype(int)
nb = (len(EDG) - 1) * 2
h1 = np.bincount(binid(L.filter(pl.col('stratum') == 'lock_c1')), minlength=nb) + .5; h1 /= h1.sum()
h2 = np.bincount(binid(L.filter(pl.col('stratum') == 'lock_c23')), minlength=nb) + .5; h2 /= h2.sum()
TL = T.filter(pl.col('b1_dmax') >= .7); tb = binid(TL); grid = np.linspace(0, 1, 1001)
mle = lambda b: float(grid[np.argmax([np.log(q * h1[b] + (1 - q) * h2[b]).sum() for q in grid])])
q = mle(tb); r = rng0(); qb = [mle(tb[r.integers(0, len(tb), len(tb))]) for _ in range(300)]
g2a['test_class1_share_among_locked_q'] = q; g2a['q_ci90_test_resampling'] = [float(np.percentile(qb, 5)), float(np.percentile(qb, 95))]
g2a['implied_lock_c1_weight'] = round(q * g2a['test_locked_share'], 4); g2a['S3_lock_c1_weight'] = S3W['lock_c1']
res['G2a'] = g2a; log(stage='G2a', **{k: v for k, v in g2a.items() if not isinstance(v, dict)})

# ---------------- G2b: domain classifier dev vs test, importance weights ----------------
DP = dict(objective='binary', learning_rate=.05, num_leaves=7, min_data_in_leaf=30, bagging_fraction=.8, bagging_freq=1,
          feature_fraction=.9, seed=13, verbose=-1, num_threads=8)


def domain(Vd, Tt, tag):
    Xd = Vd.select(GF).to_numpy().astype(np.float64); Xt = Tt.select(GF).to_numpy().astype(np.float64)
    X = np.vstack([Xd, Xt]); y = np.r_[np.zeros(len(Xd)), np.ones(len(Xt))]
    keys = np.array(sorted(Vd['key'].unique().to_list())); r = rng0(); r.shuffle(keys)
    kf ={k: i % 5 for i, k in enumerate(keys)}
    fold = np.r_[np.array([kf[k] for k in Vd['key'].to_list()]), r.integers(0, 5, len(Xt))]
    p = np.zeros(len(X))
    for k in range(5):
        tr, te = fold != k, fold == k
        p[te] = lgb.train(DP, lgb.Dataset(X[tr], y[tr]), 200).predict(X[te])
    pd_ = np.clip(p[:len(Xd)], 1e-4, 1 - 1e-4)
    w = pd_ / (1 - pd_) * (len(Xd) / len(Xt)); w = np.minimum(w, 20.0); w = w / w.mean()
    imp = lgb.train(DP, lgb.Dataset(X, y), 200).feature_importance('gain'); imp = imp / imp.sum()
    out = {'n_dev': len(Xd), 'n_test': len(Xt), 'auc_cv': auc(y.astype(int), p), 'kish_ess': round(float(w.sum() ** 2 / (w ** 2).sum()), 1),
           'w_max': round(float(w.max()), 2), 'clipped_share': round(float((w >= 20.0 / w.mean() - 1e-9).mean()), 4),
           'gain_importance': {g: round(float(v), 3) for g, v in zip(GF, imp)},
           'weighted_class_mix': {c: round(float(w[(Vd['cls'] == c).to_numpy()].sum() / w.sum()), 4) for c in ('class1', 'class2', 'class3')},
           'weighted_strata_mix': {s: round(float(w[(Vd['stratum'] == s).to_numpy()].sum() / w.sum()), 4) for s in S3W}}
    deltas = {}
    keyv = Vd['key'].to_numpy(); uk, inv = np.unique(keyv, return_inverse=True)
    for a in ARMS + [f'PIN_{a}' for a in ARMS]:
        dl = (Vd[f'rr_{a}'] - Vd['rr_E0']).to_numpy()
        num = np.bincount(inv, w * dl, len(uk)); den = np.bincount(inv, w, len(uk))
        r = rng0(); bs = []
        for _ in range(1000):
            c = np.bincount(r.integers(0, len(uk), len(uk)), minlength=len(uk)); bs.append((c * num).sum() / (c * den).sum())
        deltas[a] = {'weighted_delta': round(float(num.sum() / den.sum()), 4), 'ci90': [round(float(np.percentile(bs, 5)), 4), round(float(np.percentile(bs, 95)), 4)],
                     'unweighted_delta': round(float(dl.mean()), 4)}
    out['delta_vs_E0'] = deltas
    log(stage='G2b', tag=tag, auc=out['auc_cv'], ess=out['kish_ess'], mix=out['weighted_strata_mix'])
    return out


res['G2b'] = {'all_dev_vs_test': domain(V, T, 'all'),
              'locked_dev_vs_locked_test': domain(V.filter(pl.col('b1_dmax') >= .7), T.filter(pl.col('b1_dmax') >= .7), 'locked')}

# ---------------- G3: pooled per-stratum deltas over all cohorts ----------------
Z = pl.concat([V.select('_group', 'key', 'cls', 'cohort', 'stratum', 'rr_E0', *[f'rr_{a}' for a in ARMS], *[f'rr_PIN_{a}' for a in ARMS]),
               miss.with_columns(pl.lit('unlocked').alias('stratum'), *[pl.lit(0.0).alias(c) for c in ['rr_E0'] + [f'rr_{a}' for a in ARMS] + [f'rr_PIN_{a}' for a in ARMS]])
               .select('_group', 'key', 'cls', 'cohort', 'stratum', 'rr_E0', *[f'rr_{a}' for a in ARMS], *[f'rr_PIN_{a}' for a in ARMS])])
g3 = {'views': {s: int((Z['stratum'] == s).sum()) for s in S3W}, 'E0': {s: round(float(Z.filter(pl.col('stratum') == s)['rr_E0'].mean()), 4) for s in S3W}, 'arms': {}}
keyv = Z['key'].to_numpy(); uk, inv = np.unique(keyv, return_inverse=True)
for a in ARMS + [f'PIN_{a}' for a in ARMS]:
    dl = (Z[f'rr_{a}'] - Z['rr_E0']).to_numpy(); A = {}
    sums = {s: (np.bincount(inv, dl * (Z['stratum'] == s).to_numpy(), len(uk)), np.bincount(inv, (Z['stratum'] == s).to_numpy().astype(float), len(uk))) for s in S3W}
    r = rng0(); bs = {s: [] for s in S3W}; bs3 = []
    for _ in range(1000):
        c = np.bincount(r.integers(0, len(uk), len(uk)), minlength=len(uk)); m = {s: (c * sums[s][0]).sum() / max((c * sums[s][1]).sum(), 1) for s in S3W}
        for s in S3W:
            bs[s].append(m[s])
        bs3.append(sum(S3W[s] * m[s] for s in S3W))
    pt = {s: sums[s][0].sum() / max(sums[s][1].sum(), 1) for s in S3W}
    for s in S3W:
        A[s] = {'delta': round(float(pt[s]), 4), 'ci90': [round(float(np.percentile(bs[s], 5)), 4), round(float(np.percentile(bs[s], 95)), 4)]}
    A['S3'] = {'delta': round(float(sum(S3W[s] * pt[s] for s in S3W)), 4), 'ci90': [round(float(np.percentile(bs3, 5)), 4), round(float(np.percentile(bs3, 95)), 4)]}
    A['lock_c23_by_cohort'] = {c: {'n': int(((Z['stratum'] == 'lock_c23') & (Z['cohort'] == c)).sum()),
                                   'delta': round(float(dl[((Z['stratum'] == 'lock_c23') & (Z['cohort'] == c)).to_numpy()].mean()), 4)}
                               for c in ('R3TRAIN', 'R3DEV', 'FRESHDEV') if ((Z['stratum'] == 'lock_c23') & (Z['cohort'] == c)).sum()}
    A['lock_c1_top1_lost'] = int(((Z['stratum'] == 'lock_c1') & (Z['rr_E0'] == 1.0) & (Z[f'rr_{a}'] < 1.0)).sum())
    g3['arms'][a] = A
    log(stage='G3', arm=a, S3=A['S3'], lock_c23=A['lock_c23'])
res['G3'] = g3
res['seconds'] = round(time.monotonic() - T0, 1); res['pandas_imported'] = 'pandas' in sys.modules
OUT.write_text(json.dumps(res, indent=1))
log(stage='done', out=str(OUT))
