"""Arms E2 / E1S and their gates under the LB-calibrated scenario S3 (Claude, 6 December 2026).

Pre-registration: PREREG_P1_P3.md, addendum "LB-calibrated deciding scenario S3 and arms E2 / E1S", written before any
E2, E1S, U2 or S number existed.
* Same data, features, folds, LightGBM parameters and rounds rule as e1_r3.py (E1). Blocks:
  * E1S = E5 features + U block (v1) + S block (Search kNN; view_lib 'class1' for class1 views, 'class2_3' otherwise);
  * E2  = E5 features + U2 block (v2 head); U2 replaces U (one UltraMS family).
  A block = score, per-view z, rank, gap to the view max, availability.
* Gate per arm = the P3 design (LightGBM binary P(E0 top-1 correct), R3TRAIN OOF, seed 20261208) with the arm's own score
  and its UltraMS block. Theta = the largest S3 gain on R3TRAIN OOF under class-1 non-inferiority.
* Strata per view from its E0 top-1: lock_c1 / lock_c23 / unlocked (dmax >= 0.7). S3 = 0.128 / 0.842 / 0.030; a cohort
  without a stratum renormalises over the strata present (FRESHDEV: 0.966 / 0.034). S1 and per-class deltas reported.
* Read once on R3DEV and FRESHDEV; identity bootstrap 2,000, seed 20261206.
Usage: POLARS_MAX_THREADS=16 ARMS=E1S,E2 python3 e_arms.py OUTDIR
  env: E5F, U_R3, U_FD (v1 scores_long), S_R3, S_FD (scores_long_s), U2_R3, U2_FD (v2 scores_long). CPU only, no pandas.
"""
import glob, hashlib, json, os, sys, time
from pathlib import Path

import numpy as np
import polars as pl
import lightgbm as lgb

T0 = time.monotonic(); OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
J = '/media/knight2/claude-data/knight1/joint_matrix_20261206'
E5F = os.environ.get('E5F', f'{J}/e5full')
ARMS = os.environ.get('ARMS', 'E1S').split(',')
PRM = dict(objective='lambdarank', metric='ndcg', ndcg_eval_at=[25], learning_rate=.05, num_leaves=15, min_data_in_leaf=50,
           bagging_fraction=.8, bagging_freq=1, seed=7, verbose=-1, num_threads=int(os.environ.get('EARMS_THREADS', '40')), max_bin=1023, lambdarank_truncation_level=30)
GP = dict(objective='binary', learning_rate=.05, num_leaves=15, min_data_in_leaf=50, bagging_fraction=.8, bagging_freq=1, seed=11, verbose=-1, num_threads=16)
S1W = {'class1': .97, 'class2': .02, 'class3': .01}
S3W = {'lock_c1': .128, 'lock_c23': .842, 'unlocked': .030}
sha = lambda p: hashlib.file_digest(open(p, 'rb'), 'sha256').hexdigest()
log = lambda **k: print(json.dumps({'t': round(time.monotonic() - T0), **k}), flush=True)

RANKERS = '/mnt/pmem1/casmi26/runs/s1v7/data'
ROOTS = [('casmi26-audit-v4-analysis', 'Rplusfp'), ('casmi26-h2e-rkfix', 'E_bal'), ('casmi26-h2e-rkfix', 'E_spec'),
         ('casmi26-h2g-regularized-ranker', 'R4_extratrees_bal'), ('casmi26-h2g-regularized-ranker', 'R4_extratrees_spec')]
FJ = [str(next(p for p in (Path(RANKERS) / r).rglob('features.json') if p.parent.name == n)) for r, n in ROOTS]
parts = [f for f in sorted(glob.glob(f'{E5F}/*_p*.parquet')) if not f.endswith('_universe.parquet')]
cols = list(pl.scan_parquet(parts).collect_schema().keys())
P = sorted({c for f in FJ for c in json.load(open(f))} & set(cols)) + [c for c in cols if c[:2] in ('_s', '_z')] + [c for c in ('pop_e1', '_e5', 'baseline') if c in cols]
assert not [c for c in P if c.startswith('truth') or c in ('label', 'exp_truth', 'truth_in_cands')], 'leaky feature'
d = pl.scan_parquet(parts).filter(~pl.col('_group').is_null()).select(['_group', 'key', 'cls', 'mid', 'cand_key', 'cohort', 'label', 'dmax', 'dmargin', 'library'] + [c for c in P if c not in ('dmax', 'dmargin', 'library')]).collect()
d = d.with_columns(pl.when(pl.col('cls') == 'class1').then(pl.lit('class1')).otherwise(pl.lit('class2_3')).alias('view_lib'))


def add_block(d, name, files, by_view=False):
    keys = ['mid', 'cand_key'] + (['view_lib'] if by_view else [])
    s = pl.concat([pl.read_parquet(f, columns=keys + ['score']) for f in files]).rename({'score': name})
    assert s.select(pl.struct(keys).n_unique()).item() == s.height, f'{name}: duplicate keys'
    d = d.join(s, on=keys, how='left')
    return d.with_columns(pl.col(name).is_not_null().cast(pl.Int8).alias(f'{name}_avail'),
                          ((pl.col(name) - pl.col(name).mean().over('_group')) / (pl.col(name).std().over('_group') + 1e-9)).alias(f'{name}_z'),
                          pl.col(name).rank('ordinal', descending=True).over('_group').alias(f'{name}_rank'),
                          (pl.col(name) - pl.col(name).max().over('_group')).alias(f'{name}_gap'))


BLK = lambda n: [n, f'{n}_z', f'{n}_rank', f'{n}_gap', f'{n}_avail']
BLOCKS = {'E1S': ['u', 's'], 'E2': ['u2'], 'E1U': ['u'], 'E1UD': ['u', 'd'], 'E1SD': ['u', 's', 'd'], 'E1SA': ['u', 's', 'a'], 'E1SF': ['u', 's', 'f']}   # E1SA: PREREG A4 addendum; E1SF: PREREG E1SF addendum (16:09 UTC 06-12)
SPEC = {a: ('u2' if a == 'E2' else 'u', sum((BLK(b) for b in bl), [])) for a, bl in BLOCKS.items()}   # gate channel, block features
need = {'u': ('U_R3', 'U_FD', False), 's': ('S_R3', 'S_FD', True), 'u2': ('U2_R3', 'U2_FD', False), 'd': ('D_R3', 'D_FD', True), 'a': ('A_R3', 'A_FD', False), 'f': ('F_R3', 'F_FD', False)}
inputs = {}
for b in sorted({x for a in ARMS for x in BLOCKS[a.split('.')[0]]}):   # 'X.ens' = arm X + H2O XGBoost ensemble (PREREG 8f48cdf)
    e_r3, e_fd, byv = need[b]; files = [os.environ[e_r3], os.environ[e_fd]]
    d = add_block(d, b, files, byv); inputs[b] = {Path(f).name: sha(f) for f in files}
d = d.sort('_group', 'cand_key')
# strata from the E0 top-1 (observable at test time, identical for every arm)
d = d.with_columns(pl.col('baseline').rank('ordinal', descending=True).over('_group').alias('_r0'))
st = d.filter(pl.col('_r0') == 1).select('_group', pl.when(pl.col('dmax') < 0.7).then(pl.lit('unlocked')).when(pl.col('cls') == 'class1')
                                          .then(pl.lit('lock_c1')).otherwise(pl.lit('lock_c23')).alias('stratum'))
uni = pl.scan_parquet(sorted(glob.glob(f'{E5F}/*_universe.parquet'))).select(pl.col('gid').alias('_group'), 'key', 'cls', 'cohort').unique().collect()
uni = uni.join(st, on='_group', how='left').with_columns(pl.col('stratum').fill_null('unlocked'))   # views without rows: no lock
if not os.environ.get('EARMS_SMOKE'):
    uni.write_parquet(OUT / 'views_universe.parquet')   # for addover.py
if os.environ.get('EARMS_SMOKE'):   # code-path smoke only: R3TRAIN split into pseudo cohorts; R3DEV/FRESHDEV are never touched
    ps = lambda c: pl.when(pl.col('key').hash(7) % 5 == 0).then(pl.lit('R3DEV')).when(pl.col('key').hash(7) % 5 == 1).then(pl.lit('FRESHDEV')).otherwise(pl.lit('R3TRAIN'))
    d = d.filter(pl.col('cohort') == 'R3TRAIN').with_columns(ps('key').alias('cohort'))
    if os.environ.get('EARMS_SMOKE_MOD'):   # smoke only: keep 1/MOD of the R3TRAIN keys (code path on a small frame)
        d = d.filter(pl.col('key').hash(11) % int(os.environ['EARMS_SMOKE_MOD']) == 0)
    uni = uni.filter(pl.col('cohort') == 'R3TRAIN').with_columns(ps('key').alias('cohort'))
log(stage='data', rows=d.height, views=d['_group'].n_unique(), features=len(P), arms=ARMS, inputs=inputs,
    cov={b: round(float(d[f'{b}_avail'].mean()), 4) for b in inputs})


def fit_predict(tr, te_list, feats, rounds=None, save=None):
    def ds(x):
        x = x.sort('_group', 'cand_key'); g = x.group_by('_group', maintain_order=True).len()['len'].to_numpy()
        return x, lgb.Dataset(x.select(feats).to_numpy().astype(np.float32), x['label'].to_numpy(), group=g, free_raw_data=False)
    xt, dt = ds(tr)
    if rounds is None:
        keys = np.array(sorted(tr['key'].unique().to_list())); rng = np.random.default_rng(20261206); rng.shuffle(keys); best = []
        for k in range(5):
            vk = set(keys[k::5].tolist()); a, b = ds(tr.filter(~pl.col('key').is_in(vk)))[1], ds(tr.filter(pl.col('key').is_in(vk)))[1]
            best.append(lgb.train(PRM, a, 2000, valid_sets=[b], callbacks=[lgb.early_stopping(100, verbose=False)]).best_iteration)
        rounds = int(np.mean(best))
    m = lgb.train(PRM, dt, rounds)
    if save:
        m.save_model(str(save)); Path(str(save) + '.features.json').write_text(json.dumps(feats))
    return rounds, [x.sort('_group', 'cand_key').with_columns(pl.Series('s', m.predict(x.sort('_group', 'cand_key').select(feats).to_numpy().astype(np.float32)))) for x in te_list]


H2O = dict(max_depth=6, learn_rate=0.05, sample_rate=0.8, col_sample_rate_per_tree=0.8, seed=7, booster='gbtree')


def _h2o():
    """H2O on a private localhost port; pandas blocked first so the client never imports it (project rule)."""
    sys.modules.setdefault('pandas', None)
    import h2o
    global _H2O_UP
    if not globals().get('_H2O_UP'):
        _H2O_UP = True
        h2o.init(ip='127.0.0.1', port=int(os.environ.get('H2O_PORT', '54521')), nthreads=int(os.environ.get('H2O_THREADS', '24')),
                 max_mem_size=os.environ.get('H2O_MEM', '96G'), bind_to_localhost=True, verbose=False)
    return h2o


def h2o_fit_predict(tr, te_list, feats, ntrees=None):
    """H2O XGBoost binomial (label > 0) on the same features; returns (ntrees, [p per te frame in ('_group','cand_key') order]).
    ntrees: mean best iteration of 5 key-grouped early-stopped fits (logloss, stopping_rounds 20, max 2000), as the LightGBM rule."""
    h2o = _h2o(); from h2o.estimators import H2OXGBoostEstimator
    tmp = OUT / '_h2o'; tmp.mkdir(exist_ok=True)

    def frame(x, name):
        f = tmp / f'{name}.parquet'
        x.sort('_group', 'cand_key').select(feats + ['label']).with_columns(pl.when(pl.col('label') > 0).then(pl.lit('1')).otherwise(pl.lit('0')).alias('y')).drop('label').write_parquet(f)
        h = h2o.import_file(str(f), destination_frame=name); h['y'] = h['y'].asfactor(); return h

    def pred(m, h, name):
        o = tmp / f'{name}_pred.csv'; h2o.export_file(m.predict(h)['p1'], str(o), force=True)
        return pl.read_csv(o)['p1'].to_numpy()
    if ntrees is None:
        keys = np.array(sorted(tr['key'].unique().to_list())); rng = np.random.default_rng(20261206); rng.shuffle(keys); best = []
        for k in range(5):
            vk = set(keys[k::5].tolist())
            a, b = frame(tr.filter(~pl.col('key').is_in(vk)), f'cv{k}a'), frame(tr.filter(pl.col('key').is_in(vk)), f'cv{k}b')
            m = H2OXGBoostEstimator(ntrees=2000, stopping_rounds=20, stopping_metric='logloss', score_tree_interval=10, **H2O)
            m.train(x=feats, y='y', training_frame=a, validation_frame=b)
            ms = m._model_json['output']['model_summary']; best.append(int(ms.cell_values[0][ms.col_header.index('number_of_trees')])); h2o.remove_all()
        ntrees = max(1, int(np.mean(best)))
    m = H2OXGBoostEstimator(ntrees=ntrees, **H2O); m.train(x=feats, y='y', training_frame=frame(tr, 'full'))
    out = [pred(m, frame(x, f'te{i}'), f'te{i}') for i, x in enumerate(te_list)]
    h2o.remove_all()
    return ntrees, out


def fit_predict_any(arm, tr, te_list, feats, rounds=None, ntrees=None, save=None):
    """LightGBM lambdarank (fit_predict); for 'X.ens' also H2O XGBoost, s = within-view mean of the two percentile ranks."""
    rounds, outs = fit_predict(tr, te_list, feats, rounds, save)
    if not arm.endswith('.ens'):
        return rounds, None, outs
    ntrees, ps = h2o_fit_predict(tr, te_list, feats, ntrees)
    pr = lambda c: pl.col(c).rank('average').over('_group') / pl.len().over('_group')
    outs = [x.with_columns(pl.Series('s_lgb', x['s']), pl.Series('s_xgb', p)).with_columns(((pr('s_lgb') + pr('s_xgb')) / 2).alias('s')) for x, p in zip(outs, ps)]
    return rounds, ntrees, outs


def per_view(x, order_col):
    """reciprocal rank@25 of the truth and the top-1 key under order_col (descending)."""
    r = x.with_columns(pl.col(order_col).rank('ordinal', descending=True).over('_group').alias('_r'))
    return r.group_by('_group').agg(pl.when(pl.col('label') > 0).then(pl.col('_r')).otherwise(None).min().alias('tr'),
                                    pl.col('cand_key').sort_by('_r').first().alias('top1'),
                                    (pl.col('label').sort_by('_r').first() > 0).alias('top1_ok')).with_columns(
        pl.when(pl.col('tr') <= 25).then(1.0 / pl.col('tr')).otherwise(0.0).alias('rr'))


def stats(va, vb, cohort, B=2000):
    """paired deltas a - b over the cohort universe: classes, strata, S1, S3 (renormalised over present strata), CI90, class-1 rule."""
    u = uni.filter(pl.col('cohort') == cohort)
    t = u.join(va.select('_group', 'rr', 'top1'), on='_group', how='left').join(
        vb.select('_group', pl.col('rr').alias('rr_b'), pl.col('top1').alias('top1_b'), pl.col('top1_ok').alias('ok_b')), on='_group', how='left'
    ).with_columns(pl.col('rr').fill_null(0.0), pl.col('rr_b').fill_null(0.0))
    keys = sorted(set(t['key'].to_list())); kidx = {k: i for i, k in enumerate(keys)}; ki = np.array([kidx[k] for k in t['key'].to_list()])
    dl = (t['rr'] - t['rr_b']).to_numpy(); cl = t['cls'].to_numpy(); sr = t['stratum'].to_numpy()

    def mix(w):
        ww = w[ki]; r = {}
        for c in S1W:
            m = cl == c; r[c] = float((ww[m] * dl[m]).sum() / ww[m].sum()) if m.any() else None
        for s in S3W:
            m = sr == s; r[s] = float((ww[m] * dl[m]).sum() / ww[m].sum()) if m.any() and ww[m].sum() > 0 else None
        r['S1'] = sum(S1W[c] * r[c] for c in S1W) if all(r[c] is not None for c in S1W) else None
        pres = [s for s in S3W if r[s] is not None]; r['S3'] = sum(S3W[s] * r[s] for s in pres) / sum(S3W[s] for s in pres)
        return r
    pt = mix(np.ones(len(keys))); rng = np.random.default_rng(20261206)
    bs = [mix(np.bincount(rng.integers(0, len(keys), len(keys)), minlength=len(keys)).astype(float)) for _ in range(B)]
    ci = {k: [round(float(np.percentile([x[k] for x in bs if x[k] is not None], 5)), 4), round(float(np.percentile([x[k] for x in bs if x[k] is not None], 95)), 4)]
          for k in pt if pt[k] is not None}
    c1 = t.filter((pl.col('cls') == 'class1') & pl.col('ok_b').fill_null(False)); flips = int((c1['top1'] != c1['top1_b']).sum())
    return {'delta': {k: (round(v, 4) if v is not None else None) for k, v in pt.items()}, 'ci90': ci, 'class1_correct_top1_changed': [flips, c1.height],
            'class1_noninferior': None if pt['class1'] is None else bool(pt['class1'] >= -0.002 and flips <= 0.01 * max(c1.height, 1)),
            'strata_views': {s: int((sr == s).sum()) for s in S3W}}


def _pt(va, vb, cohort):
    u = uni.filter(pl.col('cohort') == cohort)
    t = u.join(va.select('_group', 'rr', 'top1'), on='_group', how='left').join(
        vb.select('_group', pl.col('rr').alias('rr_b'), pl.col('top1').alias('top1_b'), pl.col('top1_ok').alias('ok_b')), on='_group', how='left'
    ).with_columns(pl.col('rr').fill_null(0.0), pl.col('rr_b').fill_null(0.0), (pl.col('rr') - pl.col('rr_b')).alias('dl'))
    g = {r['stratum']: r['m'] for r in t.group_by('stratum').agg(pl.col('dl').mean().alias('m')).to_dicts()}
    c = {r['cls']: r['m'] for r in t.group_by('cls').agg(pl.col('dl').mean().alias('m')).to_dicts()}
    s3 = sum(S3W[s] * g[s] for s in g) / sum(S3W[s] for s in g)
    c1 = t.filter((pl.col('cls') == 'class1') & pl.col('ok_b').fill_null(False)); flips = int((c1['top1'] != c1['top1_b']).sum())
    ok = c.get('class1') is not None and c['class1'] >= -0.002 and flips <= 0.01 * max(c1.height, 1)
    return {'S3': s3, 'class1': c.get('class1'), 'flips': [flips, c1.height], 'class1_noninferior': bool(ok)}


tr = d.filter(pl.col('cohort') == 'R3TRAIN'); dev = d.filter(pl.col('cohort') == 'R3DEV'); fd = d.filter(pl.col('cohort') == 'FRESHDEV')
res = {'what': 'arms E2/E1S + S3 gates (PREREG_P1_P3.md S3 addendum)', 'script_sha256': sha(__file__), 'features_P': P, 'inputs': inputs, 'S3_weights': S3W, 'arms': {}}
v0 = {c: per_view(x, 'baseline') for c, x in (('R3TRAIN', tr), ('R3DEV', dev), ('FRESHDEV', fd))}
for arm in ARMS:
    ub, feats = SPEC[arm.split('.')[0]]; feats = P + feats
    rounds, ntrees, (pdev, pfd) = fit_predict_any(arm, tr, [dev, fd], feats, save=OUT / f'model_{arm}.txt')
    keys = np.array(sorted(tr['key'].unique().to_list())); rng = np.random.default_rng(20261207); rng.shuffle(keys); oof = []
    for k in range(5):
        vk = set(keys[k::5].tolist()); _, _, (p,) = fit_predict_any(arm, tr.filter(~pl.col('key').is_in(vk)), [tr.filter(pl.col('key').is_in(vk))], feats, rounds, ntrees); oof.append(p)
    ptr = pl.concat(oof).sort('_group', 'cand_key')
    for nm, x in (('r3train_oof', ptr), ('r3dev', pdev), ('freshdev', pfd)):
        x.select('_group', 'key', 'cls', 'mid', 'cand_key', pl.col('s').alias(f's_{arm}')).write_parquet(OUT / f'{nm}_scores_{arm}.parquet')
    A = {'rounds': rounds, 'h2o_ntrees': ntrees, 'R3DEV_vs_E0': stats(per_view(pdev, 's'), v0['R3DEV'], 'R3DEV'), 'FRESHDEV_vs_E0': stats(per_view(pfd, 's'), v0['FRESHDEV'], 'FRESHDEV')}
    log(stage='arm', arm=arm, rounds=rounds, dev=A['R3DEV_vs_E0']['delta'], fd=A['FRESHDEV_vs_E0']['delta'])
    # ---- gate (P3 design) on this arm, theta under S3 ----
    def views(x):
        x = x.with_columns(*[pl.col(c).fill_null(-1e9).rank('ordinal', descending=True).over('_group').alias('r_' + c) for c in ('baseline', 's', ub)])
        f1 = lambda c, r: pl.col(c).filter(pl.col(r) == 1).first()
        return x, x.group_by('_group').agg(
            pl.col('key').first(), pl.len().alias('n_cand'),
            (f1('baseline', 'r_baseline') - pl.col('baseline').filter(pl.col('r_baseline') == 2).first()).alias('b_margin'),
            (f1('s', 'r_s') - pl.col('s').filter(pl.col('r_s') == 2).first()).alias('a_margin'),
            (f1(ub, 'r_' + ub) - pl.col(ub).filter(pl.col('r_' + ub) == 2).first()).alias('u_margin'),
            f1('dmax', 'r_baseline').alias('b1_dmax'), f1('dmargin', 'r_baseline').alias('b1_dmargin'), f1('library', 'r_baseline').alias('b1_library'),
            (f1('cand_key', 'r_s') == f1('cand_key', 'r_baseline')).cast(pl.Int8).alias('agree_a'),
            (f1('cand_key', 'r_' + ub) == f1('cand_key', 'r_baseline')).cast(pl.Int8).alias('agree_u'),
            (f1('label', 'r_baseline') > 0).cast(pl.Int8).alias('y')).sort('_group')
    GF = ['b_margin', 'a_margin', 'u_margin', 'b1_dmax', 'b1_dmargin', 'b1_library', 'agree_a', 'agree_u', 'n_cand']
    X = lambda v: v.select(GF).to_numpy().astype(np.float32)
    xtr, Vtr = views(ptr); xdv, Vdv = views(pdev); xfd, Vfd = views(pfd)
    gk = np.array(sorted(Vtr['key'].unique().to_list())); rng = np.random.default_rng(20261208); rng.shuffle(gk); goof = np.zeros(Vtr.height); kk = Vtr['key'].to_numpy()
    for k in range(5):
        vk = np.isin(kk, gk[k::5]); goof[vk] = lgb.train(GP, lgb.Dataset(X(Vtr.filter(pl.Series(~vk))), Vtr['y'].to_numpy()[~vk]), 300).predict(X(Vtr.filter(pl.Series(vk))))
    gate = lgb.train(GP, lgb.Dataset(X(Vtr), Vtr['y'].to_numpy()), 300)
    gate.save_model(str(OUT / f'gate_{arm}.txt')); (OUT / f'gate_{arm}.features.json').write_text(json.dumps(GF))

    def gated(x, V, p, th):
        x = x.join(V.select('_group').with_columns(pl.Series('p', p)), on='_group')
        return per_view(x.with_columns(pl.when((pl.col('p') >= th) & (pl.col('r_baseline') == 1)).then(pl.lit(1e9)).otherwise(pl.col('s')).alias('_g')), '_g')
    scan = [{'theta': th, **_pt(gated(xtr, Vtr, goof, th), v0['R3TRAIN'], 'R3TRAIN')} for th in sorted(set(np.quantile(goof, np.linspace(0, 1, 101)).round(6).tolist())) + [1.01]]
    ok = [s for s in scan if s['class1_noninferior']]
    best = max(ok, key=lambda s: (s['S3'], -s['theta'])) if ok else None
    A['gate'] = {'theta': best['theta'] if best else None, 'oof_brier': float(np.mean((goof - Vtr['y'].to_numpy()) ** 2)), 'scan_R3TRAIN_oof': scan}
    if best:
        th = best['theta']
        A['gate']['R3DEV_vs_E0'] = stats(gated(xdv, Vdv, gate.predict(X(Vdv)), th), v0['R3DEV'], 'R3DEV')
        A['gate']['FRESHDEV_vs_E0'] = stats(gated(xfd, Vfd, gate.predict(X(Vfd)), th), v0['FRESHDEV'], 'FRESHDEV')
        A['gate']['gated_views'] = {'R3DEV': int((gate.predict(X(Vdv)) < th).sum()), 'FRESHDEV': int((gate.predict(X(Vfd)) < th).sum())}
        for nm, (xx, VV) in (('r3dev', (xdv, Vdv)), ('freshdev', (xfd, Vfd))):   # per-view gated result, for the add-over rule (addover.py)
            gated(xx, VV, gate.predict(X(VV)), th).write_parquet(OUT / f'{nm}_gated_views_{arm}.parquet')
    log(stage='gate', arm=arm, theta=A['gate']['theta'], dev=A['gate'].get('R3DEV_vs_E0', {}).get('delta'), fd=A['gate'].get('FRESHDEV_vs_E0', {}).get('delta'))
    res['arms'][arm] = A
res['seconds'] = round(time.monotonic() - T0, 1); res['pandas_imported'] = 'pandas' in sys.modules
(OUT / f'e_arms_report_{"_".join(ARMS)}.json').write_text(json.dumps(res, indent=1))
print(json.dumps({a: {k: v for k, v in x.items() if k != 'gate'} | {'gate': {k: v for k, v in x['gate'].items() if k != 'scan_R3TRAIN_oof'}} for a, x in res['arms'].items()}, indent=1), flush=True)
