"""E0/E1 on the r3 joint matrix (Claude, 6 December 2026). Pre-registration: PREREG_P1_P3.md (10:21 UTC).

* Group = view (mid, cls); folds = 5-fold GroupKFold by identity (key) within R3TRAIN; R3DEV is read once.
* Features: the production E5 ranker P list (rankers_a2/P/features.json, ac1bd662, 42 columns) taken from the r3 panels.
  * E1     = P features + UltraMS block (u, u_z, u_rank, u_gap, u_avail).
  * E1noU  = P features only, same pipeline.
* E0 = C1 `baseline` order (anchor 0.5068 on R3DEV).
* LightGBM parameters = the pool harness's prm. Boosting rounds = mean best iteration over the inner folds
  (early stopping on ndcg@25).
* Metrics: MRR@25 per view over the C1 universe (views without truth count 0), per class; S1 = 0.97/0.02/0.01 (deciding);
  S2 = panel mixture (reported).
* Paired bootstrap over identities: 2,000 resamples, seed 20261206, lo90.
* Class-1 non-inferiority: d(class1) >= -0.002, and top-1 changes among class-1 views with a correct baseline top-1 <= 1%.
* Also writes R3TRAIN out-of-fold scores (for the P3 gate) and R3DEV scores.

CPU, Polars + LightGBM, no pandas.
Usage: POLARS_MAX_THREADS=8 python3 e1_r3.py OUTDIR U_SCORES.parquet
"""
import glob, hashlib, json, sys, time
from pathlib import Path

import numpy as np
import polars as pl
import lightgbm as lgb

T0 = time.monotonic(); OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True); UPQ = sys.argv[2]
R3 = '/mnt/pmem1/casmi26/runs/r3/panels'; C1 = '/mnt/pmem1/casmi26/runs/c1_residual_20261201/prepared'
FEAT_JSON = '/mnt/pmem1/casmi26/runs/r3/retrain_a2/rankers_a2/P/features.json'
PRM = dict(objective='lambdarank', metric='ndcg', ndcg_eval_at=[25], learning_rate=.05, num_leaves=15, min_data_in_leaf=50,
           bagging_fraction=.8, bagging_freq=1, seed=7, verbose=-1, num_threads=16, max_bin=1023, lambdarank_truncation_level=30)
MIX = {'S1': {'class1': .97, 'class2': .02, 'class3': .01}}
sha = lambda p: hashlib.file_digest(open(p, 'rb'), 'sha256').hexdigest()
log = lambda **k: print(json.dumps({'t': round(time.monotonic() - T0), **k}), flush=True)

P = json.load(open(FEAT_JSON))
c1 = pl.scan_parquet(sorted(glob.glob(f'{C1}/p[0-9][0-9].parquet'))).select('_group', 'key', 'cls', 'mid', 'cand_key', 'cohort', 'label', 'baseline')
DERIVED = {'fp_mlp_gap'}   # production (casmi_final_v26g.py:455): fp_mlp - max(fp_mlp) over the query panel; here the panel = the view
r3 = pl.scan_parquet(sorted(glob.glob(f'{R3}/p*/panels/*.parquet'))).select(['mid', 'cls', 'cand_key'] + [c for c in P if c not in DERIVED])
u = pl.scan_parquet(UPQ).select('mid', 'cand_key', pl.col('score').alias('u'))
d = c1.join(r3, on=['mid', 'cls', 'cand_key'], how='left').join(u, on=['mid', 'cand_key'], how='left').collect()
assert d.height == c1.select(pl.len()).collect().item(), 'join changed row count'
d = d.with_columns((pl.col('fp_mlp') - pl.col('fp_mlp').max().over('_group')).alias('fp_mlp_gap'), pl.col('u').is_not_null().cast(pl.Int8).alias('u_avail'))
d = d.with_columns(((pl.col('u') - pl.col('u').mean().over('_group')) / (pl.col('u').std().over('_group') + 1e-9)).alias('u_z'),
                   pl.col('u').rank('ordinal', descending=True).over('_group').alias('u_rank'),
                   (pl.col('u') - pl.col('u').max().over('_group')).alias('u_gap'))
d = d.sort('_group', 'cand_key')
UBLK = ['u', 'u_z', 'u_rank', 'u_gap', 'u_avail']
miss = {c: int(d[c].null_count()) for c in P + ['u']}
log(stage='data', rows=d.height, views=d['_group'].n_unique(), p_features=len(P), nulls={k: v for k, v in miss.items() if v})
uni = pl.scan_parquet(sorted(glob.glob(f'{C1}/*_universe.parquet'))).select(pl.col('gid').alias('_group'), 'key', 'cls', 'cohort').unique().collect()


def fit_predict(tr, te_list, feats, rounds=None):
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
        for c in ('class1', 'class2', 'class3'):
            m = cls_ == c; res[c] = float((w[m] * dlt[m]).sum() / max(w[m].sum(), 1e-12))
        res['S1'] = sum(MIX['S1'][c] * res[c] for c in MIX['S1'])
        res['S2'] = float((w * dlt).sum() / w.sum())
        return res
    point = mix(np.ones(len(keys))); rng = np.random.default_rng(20261206); boots = []
    for _ in range(B):
        boots.append(mix(np.bincount(rng.integers(0, len(keys), len(keys)), minlength=len(keys)).astype(float)))
    ci = {k: [round(float(np.percentile([x[k] for x in boots], 5)), 4), round(float(np.percentile([x[k] for x in boots], 95)), 4)] for k in point}
    c1ok = t.filter((pl.col('cls') == 'class1') & pl.col('ok_b').fill_null(False))
    flips = int((c1ok['top1'] != c1ok['top1_b']).sum())
    return {'delta': {k: round(v, 4) for k, v in point.items()}, 'ci90': ci,
            'class1_correct_top1_changed': [flips, c1ok.height, round(flips / max(c1ok.height, 1), 4)],
            'class1_noninferior': bool(point['class1'] >= -0.002 and flips <= 0.01 * max(c1ok.height, 1))}


def levels(tabs):
    o = {}
    for n, t in tabs.items():
        per = t.group_by('cls').agg(pl.col('rr').mean()).sort('cls'); pc = dict(zip(per['cls'].to_list(), per['rr'].to_list()))
        o[n] = {**{c: round(v, 4) for c, v in pc.items()}, 'S1': round(sum(MIX['S1'][c] * pc[c] for c in MIX['S1']), 4), 'S2': round(float(t['rr'].mean()), 4)}
    return o


tr = d.filter(pl.col('cohort') == 'R3TRAIN'); te = d.filter(pl.col('cohort') == 'R3DEV')
res = {'what': 'E0/E1 on r3 joint matrix (PREREG_P1_P3.md)', 'p_features_sha256': sha(FEAT_JSON), 'u_scores_sha256': sha(UPQ),
       'script_sha256': sha(__file__), 'u_coverage_rows': round(float(d['u_avail'].mean()), 4)}
arms = {'E1': P + UBLK, 'E1noU': P}
views_dev = {'E0': view_metrics(te, 'baseline')}
oof = []
for arm, feats in arms.items():
    rounds, (pdev,) = fit_predict(tr, [te], feats)
    views_dev[arm] = view_metrics(pdev, 's'); res[f'{arm}_rounds'] = rounds
    pdev.select('_group', 'key', 'cls', 'mid', 'cand_key', pl.col('s').alias(f's_{arm}')).write_parquet(OUT / f'r3dev_scores_{arm}.parquet')
    keys = np.array(sorted(tr['key'].unique().to_list())); rng = np.random.default_rng(20261207); rng.shuffle(keys); parts = []
    for k in range(5):   # R3TRAIN out-of-fold scores (same rounds) for the P3 gate
        vk = set(keys[k::5].tolist()); _, (p,) = fit_predict(tr.filter(~pl.col('key').is_in(vk)), [tr.filter(pl.col('key').is_in(vk))], feats, rounds)
        parts.append(p.select('_group', 'key', 'cls', 'mid', 'cand_key', pl.col('s').alias(f's_{arm}')))
    pl.concat(parts).write_parquet(OUT / f'r3train_oof_{arm}.parquet'); log(stage='arm', arm=arm, rounds=rounds)
tabs = summarize(views_dev, 'R3DEV')
res['levels_R3DEV'] = levels(tabs)
res['paired_R3DEV'] = {'E1-E0': stats(tabs, 'E1', 'E0'), 'E1noU-E0': stats(tabs, 'E1noU', 'E0'), 'E1-E1noU (UltraMS leg)': stats(tabs, 'E1', 'E1noU')}
res['seconds'] = round(time.monotonic() - T0, 1); res['pandas_imported'] = 'pandas' in sys.modules
(OUT / 'e1_r3_report.json').write_text(json.dumps(res, indent=1)); print(json.dumps(res, indent=1), flush=True)
