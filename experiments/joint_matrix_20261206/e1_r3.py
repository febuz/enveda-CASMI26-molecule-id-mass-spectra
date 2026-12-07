"""E0/E1 on the r3 joint matrix (Claude, 6 December 2026). Pre-registration: PREREG_P1_P3.md (10:21 UTC).

* Group = view (mid, cls); folds = 5-fold GroupKFold by identity (key) within R3TRAIN; R3DEV is read once.
* Data: prepare_e5_full.py output (C1's E5 reconstruction with every numeric column kept, r3 R3TRAIN/R3DEV + FRESHDEV T9);
  r3 rows must reproduce C1's baseline exactly (asserted).
* Features: union of the five production rankers' feature lists (P, B, S, R4b, R4s) + their per-view scores (_s*, _z*) +
  pop_e1 + _e5 + baseline (the meta-ranker sits on top of the existing ensemble).
  * E1     = these + UltraMS block (u, u_z, u_rank, u_gap, u_avail).
  * E1noU  = these only, same pipeline.
* E0 = C1 `baseline` order (anchor 0.5068 on R3DEV).
* LightGBM parameters = the pool harness's prm. Boosting rounds = mean best iteration over the inner folds
  (early stopping on ndcg@25).
* Metrics: MRR@25 per view over the C1 universe (views without truth count 0), per class; S1 = 0.97/0.02/0.01 (deciding);
  S2 = panel mixture (reported).
* Paired bootstrap over identities: 2,000 resamples, seed 20261206, lo90.
* Class-1 non-inferiority: d(class1) >= -0.002, and top-1 changes among class-1 views with a correct baseline top-1 <= 1%.
* Also writes R3TRAIN out-of-fold scores (for the P3 gate) and R3DEV scores.

CPU, Polars + LightGBM, no pandas.
Usage: POLARS_MAX_THREADS=8 python3 e1_r3.py OUTDIR U_R3.parquet E5FULL_DIR U_FRESHDEV.parquet
"""
import glob, hashlib, json, sys, time
from pathlib import Path

import numpy as np
import polars as pl
import lightgbm as lgb

T0 = time.monotonic(); OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True); UPQ = sys.argv[2]
R3 = '/mnt/pmem1/casmi26/runs/r3/panels'; C1 = '/mnt/pmem1/casmi26/runs/c1_residual_20261201/prepared'
PRM = dict(objective='lambdarank', metric='ndcg', ndcg_eval_at=[25], learning_rate=.05, num_leaves=15, min_data_in_leaf=50,
           bagging_fraction=.8, bagging_freq=1, seed=7, verbose=-1, num_threads=40, max_bin=1023, lambdarank_truncation_level=30)
MIX = {'S1': {'class1': .97, 'class2': .02, 'class3': .01}}
sha = lambda p: hashlib.file_digest(open(p, 'rb'), 'sha256').hexdigest()
log = lambda **k: print(json.dumps({'t': round(time.monotonic() - T0), **k}), flush=True)

E5F = sys.argv[3] if len(sys.argv) > 3 else '/media/knight2/claude-data/knight1/joint_matrix_20261206/e5full'
RANKERS = '/mnt/pmem1/casmi26/runs/s1v7/data'
# Features = the union of the five production rankers' feature lists (P, B, S, R4b, R4s; as read by prepare_e5_full.py) plus their
# per-view scores (_s*, _z*), pop_e1, _e5 and baseline. No truth_* / label-derived column can enter (explicit allow-list).
ROOTS = [('casmi26-audit-v4-analysis', 'Rplusfp'), ('casmi26-h2e-rkfix', 'E_bal'), ('casmi26-h2e-rkfix', 'E_spec'),
         ('casmi26-h2g-regularized-ranker', 'R4_extratrees_bal'), ('casmi26-h2g-regularized-ranker', 'R4_extratrees_spec')]   # = prepare.py roots
FJ = [str(next(p for p in (Path(RANKERS) / r).rglob('features.json') if p.parent.name == n)) for r, n in ROOTS]
fe = pl.scan_parquet([f for f in sorted(glob.glob(f'{E5F}/*_p*.parquet')) if not f.endswith('_universe.parquet')]).filter(~pl.col('_group').is_null())
cols = list(fe.collect_schema().keys())
P = sorted({c for f in FJ for c in json.load(open(f))} & set(cols)) + [c for c in cols if c[:2] in ('_s', '_z')] + [c for c in ('pop_e1', '_e5', 'baseline') if c in cols]
assert not [c for c in P if c.startswith('truth') or c in ('label', 'exp_truth', 'truth_in_cands')], 'leaky feature'
u = pl.scan_parquet(UPQ).select('mid', 'cand_key', pl.col('score').alias('u'))
if len(sys.argv) > 4:   # FRESHDEV U scores (same scorer run)
    u = pl.concat([u, pl.scan_parquet(sys.argv[4]).select('mid', 'cand_key', pl.col('score').alias('u'))])
d = fe.select(['_group', 'key', 'cls', 'mid', 'cand_key', 'cohort', 'label'] + P).join(u, on=['mid', 'cand_key'], how='left').collect()
# parity with C1: the r3 rows must reproduce C1's baseline exactly
c1 = pl.scan_parquet(sorted(glob.glob(f'{C1}/p[0-9][0-9].parquet'))).select('_group', 'cand_key', pl.col('baseline').alias('b_c1')).collect()
par = d.filter(pl.col('cohort') != 'FRESHDEV').join(c1, on=['_group', 'cand_key'], how='full', coalesce=True)
PARITY = {'rows_e5full_r3': int(d.filter(pl.col('cohort') != 'FRESHDEV').height), 'rows_c1': c1.height,
          'unmatched': int(par.filter(pl.col('baseline').is_null() | pl.col('b_c1').is_null()).height),
          'max_abs_baseline_diff': float((par['baseline'] - par['b_c1']).abs().max() or 0.0)}
DIFFV = sorted(par.filter((pl.col('baseline') - pl.col('b_c1')).abs() > 1e-6)['_group'].unique().to_list())
PARITY['views_differing'] = len(DIFFV); PARITY['views_differing_ids'] = DIFFV
# PREREG addendum "baseline parity result": exactly the 41 deterministic query-level C1 differences are tolerated, nothing else
assert PARITY['unmatched'] == 0 and len(DIFFV) == 41, {k: v for k, v in PARITY.items() if k != 'views_differing_ids'}
d = d.with_columns(pl.col('u').is_not_null().cast(pl.Int8).alias('u_avail'))
d = d.with_columns(((pl.col('u') - pl.col('u').mean().over('_group')) / (pl.col('u').std().over('_group') + 1e-9)).alias('u_z'),
                   pl.col('u').rank('ordinal', descending=True).over('_group').alias('u_rank'),
                   (pl.col('u') - pl.col('u').max().over('_group')).alias('u_gap'))
d = d.sort('_group', 'cand_key')
UBLK = ['u', 'u_z', 'u_rank', 'u_gap', 'u_avail']
log(stage='data', rows=d.height, views=d['_group'].n_unique(), features=len(P), parity=PARITY,
    u_cov={c: round(float(d.filter(pl.col('cohort') == c)['u_avail'].mean()), 4) for c in ('R3TRAIN', 'R3DEV', 'FRESHDEV')})
uni = pl.scan_parquet(sorted(glob.glob(f'{E5F}/*_universe.parquet'))).select(pl.col('gid').alias('_group'), 'key', 'cls', 'cohort').unique().collect()


def fit_predict(tr, te_list, feats, rounds=None, save=None):
    def ds(x):
        x = x.sort('_group', 'cand_key'); g = x.group_by('_group', maintain_order=True).len()['len'].to_numpy()
        return x, lgb.Dataset(x.select(feats).to_numpy().astype(np.float32), x['label'].to_numpy(), group=g, free_raw_data=False)
    xt, dt = ds(tr)
    if rounds is None:   # inner GroupKFold by identity on tr only
        keys = np.array(sorted(tr['key'].unique().to_list())); rng = np.random.default_rng(20261206); rng.shuffle(keys)
        best = []
        for k in range(5):
            vk = set(keys[k::5].tolist()); a, b = ds(tr.filter(~pl.col('key').is_in(vk)))[1], ds(tr.filter(pl.col('key').is_in(vk)))[1]
            m = lgb.train(PRM, a, 2000, valid_sets=[b], callbacks=[lgb.early_stopping(100, verbose=False)])
            best.append(m.best_iteration)
        rounds = int(np.mean(best))
    m = lgb.train(PRM, dt, rounds)
    if save:   # the exact R3TRAIN model read on R3DEV/FRESHDEV, kept for a deploy notebook (feature order in the json)
        m.save_model(str(save)); Path(str(save) + '.features.json').write_text(json.dumps(feats))
    return rounds, [x.sort('_group', 'cand_key').with_columns(pl.Series('s', m.predict(x.sort('_group', 'cand_key').select(feats).to_numpy().astype(np.float32)))) for x in te_list]


def view_metrics(x, score):
    """Per view: reciprocal rank@25 of the truth and the top-1 candidate key; universe views without rows get rr 0."""
    r = x.with_columns(pl.col(score).rank('ordinal', descending=True).over('_group').alias('_r'))
    v = r.group_by('_group').agg(pl.when(pl.col('label') > 0).then(pl.col('_r')).otherwise(None).min().alias('tr'),
                                 pl.col('cand_key').sort_by('_r').first().alias('top1'),
                                 (pl.col('label').sort_by('_r').first() > 0).alias('top1_ok'))
    return v.with_columns(pl.when(pl.col('tr') <= 25).then(1.0 / pl.col('tr')).otherwise(0.0).alias('rr'))


def summarize(views, cohort):
    u_ = uni.filter(pl.col('cohort') == cohort)
    out = {}
    for name, v in views.items():
        out[name] = u_.join(v.select('_group', 'rr', 'top1', 'top1_ok'), on='_group', how='left').with_columns(pl.col('rr').fill_null(0.0))
    return out


def stats(tabs, a, b, B=2000):
    ta, tb = tabs[a], tabs[b].select('_group', pl.col('rr').alias('rr_b'), pl.col('top1').alias('top1_b'), pl.col('top1_ok').alias('ok_b'))
    t = ta.join(tb, on='_group'); keys = np.array(sorted(t['key'].unique().to_list())); kidx = {k: i for i, k in enumerate(keys)}
    cls_ = t['cls'].to_numpy(); ki = np.array([kidx[k] for k in t['key'].to_list()]); dlt = (t['rr'] - t['rr_b']).to_numpy()
    def mix(w_counts):   # per-class mean deltas for identity weights w_counts (len keys)
        w = w_counts[ki]; res = {}
        for c in ('class1', 'class2', 'class3'):   # a class absent from the cohort (FRESHDEV has no class1) gives None
            m = cls_ == c; res[c] = float((w[m] * dlt[m]).sum() / max(w[m].sum(), 1e-12)) if m.any() else None
        res['S1'] = sum(MIX['S1'][c] * res[c] for c in MIX['S1']) if all(res[c] is not None for c in MIX['S1']) else None
        res['mean_c2_c3'] = (res['class2'] + res['class3']) / 2 if res['class2'] is not None and res['class3'] is not None else None
        res['S2'] = float((w * dlt).sum() / w.sum())
        return res
    point = mix(np.ones(len(keys))); rng = np.random.default_rng(20261206); boots = []
    for _ in range(B):
        boots.append(mix(np.bincount(rng.integers(0, len(keys), len(keys)), minlength=len(keys)).astype(float)))
    ci = {k: [round(float(np.percentile([x[k] for x in boots], 5)), 4), round(float(np.percentile([x[k] for x in boots], 95)), 4)] for k in point if point[k] is not None}
    c1ok = t.filter((pl.col('cls') == 'class1') & pl.col('ok_b').fill_null(False))
    flips = int((c1ok['top1'] != c1ok['top1_b']).sum())
    return {'delta': {k: (round(v, 4) if v is not None else None) for k, v in point.items()}, 'ci90': ci,
            'class1_correct_top1_changed': [flips, c1ok.height, round(flips / max(c1ok.height, 1), 4)],
            'class1_noninferior': None if point['class1'] is None else bool(point['class1'] >= -0.002 and flips <= 0.01 * max(c1ok.height, 1))}


def levels(tabs):
    o = {}
    for n, t in tabs.items():
        per = t.group_by('cls').agg(pl.col('rr').mean()).sort('cls'); pc = dict(zip(per['cls'].to_list(), per['rr'].to_list()))
        s1 = round(sum(MIX['S1'][c] * pc[c] for c in MIX['S1']), 4) if all(c in pc for c in MIX['S1']) else None
        o[n] = {**{c: round(v, 4) for c, v in pc.items()}, 'S1': s1, 'S2': round(float(t['rr'].mean()), 4)}
    return o


tr = d.filter(pl.col('cohort') == 'R3TRAIN'); te = d.filter(pl.col('cohort') == 'R3DEV')
res = {'what': 'E0/E1 on r3 joint matrix (PREREG_P1_P3.md)', 'ranker_feature_files_sha256': {f: sha(f) for f in FJ}, 'u_scores_sha256': sha(UPQ),
       'script_sha256': sha(__file__), 'u_coverage_rows': round(float(d['u_avail'].mean()), 4)}
arms = {'E1': P + UBLK, 'E1noU': P}
views_dev = {'E0': view_metrics(te, 'baseline')}
oof = []
for arm, feats in arms.items():
    rounds, (pdev,) = fit_predict(tr, [te], feats, save=OUT / f'model_{arm}.txt')
    views_dev[arm] = view_metrics(pdev, 's'); res[f'{arm}_rounds'] = rounds
    pdev.select('_group', 'key', 'cls', 'mid', 'cand_key', pl.col('s').alias(f's_{arm}')).write_parquet(OUT / f'r3dev_scores_{arm}.parquet')
    keys = np.array(sorted(tr['key'].unique().to_list())); rng = np.random.default_rng(20261207); rng.shuffle(keys); parts = []
    for k in range(5):   # R3TRAIN out-of-fold scores (same rounds) for the P3 gate
        vk = set(keys[k::5].tolist()); _, (p,) = fit_predict(tr.filter(~pl.col('key').is_in(vk)), [tr.filter(pl.col('key').is_in(vk))], feats, rounds)
        parts.append(p.select('_group', 'key', 'cls', 'mid', 'cand_key', pl.col('s').alias(f's_{arm}')))
    pl.concat(parts).write_parquet(OUT / f'r3train_oof_{arm}.parquet'); log(stage='arm', arm=arm, rounds=rounds)
fd = d.filter(pl.col('cohort') == 'FRESHDEV')
views_fd = {'E0': view_metrics(fd, 'baseline')} if fd.height else {}
for arm, feats in (arms.items() if fd.height else []):
    _, (pf,) = fit_predict(tr, [fd], feats, res[f'{arm}_rounds'])
    views_fd[arm] = view_metrics(pf, 's')
    pf.select('_group', 'key', 'cls', 'mid', 'cand_key', pl.col('s').alias(f's_{arm}')).write_parquet(OUT / f'freshdev_scores_{arm}.parquet')
tabs = summarize(views_dev, 'R3DEV')
res['levels_R3DEV'] = levels(tabs)
res['paired_R3DEV'] = {'E1-E0': stats(tabs, 'E1', 'E0'), 'E1noU-E0': stats(tabs, 'E1noU', 'E0'), 'E1-E1noU (UltraMS leg)': stats(tabs, 'E1', 'E1noU')}
tabs_x = {k: v.filter(~pl.col('_group').is_in(DIFFV)) for k, v in tabs.items()}   # sensitivity: without the 41 parity views
res['paired_R3DEV_excl_parity_views'] = {'E1-E0': stats(tabs_x, 'E1', 'E0'), 'E1noU-E0': stats(tabs_x, 'E1noU', 'E0'), 'E1-E1noU (UltraMS leg)': stats(tabs_x, 'E1', 'E1noU')}
v_c1 = view_metrics(te.join(c1, on=['_group', 'cand_key'], how='left'), 'b_c1')   # E0 with C1's own baseline, reported only
res['levels_R3DEV_E0_c1_baseline'] = levels(summarize({'E0_c1': v_c1}, 'R3DEV'))
if views_fd:
    tf = summarize(views_fd, 'FRESHDEV'); res['levels_FRESHDEV'] = levels(tf)
    res['paired_FRESHDEV'] = {'E1-E0': stats(tf, 'E1', 'E0'), 'E1noU-E0': stats(tf, 'E1noU', 'E0'), 'E1-E1noU (UltraMS leg)': stats(tf, 'E1', 'E1noU')}
res['features'] = P; res['parity_vs_c1'] = PARITY
res['seconds'] = round(time.monotonic() - T0, 1); res['pandas_imported'] = 'pandas' in sys.modules
(OUT / 'e1_r3_report.json').write_text(json.dumps(res, indent=1)); print(json.dumps(res, indent=1), flush=True)
