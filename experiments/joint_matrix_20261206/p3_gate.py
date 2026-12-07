"""P3 confidence gate (Claude, 6 December 2026). Pre-registration: PREREG_P1_P3.md (10:21 UTC + addenda 10:34, 10:44).

* Gate model: P(baseline top-1 correct | view-level features), LightGBM binary.
  * Trained out-of-fold on R3TRAIN: 5 folds by identity, seed 20261208.
  * Features are available at test time only (no class label, no truth):
    * baseline margin (top-1 minus top-2);
    * dmax, dmargin and library of the baseline top-1;
    * E1 margin;
    * whether the E1 top-1 agrees with the baseline top-1;
    * U margin, and whether the U top-1 agrees with the baseline top-1;
    * number of candidates.
* Combined order: where P < theta, the E1 order is used. Elsewhere the baseline top-1 stays first and ranks 2+ follow E1.
* theta: grid over the R3TRAIN out-of-fold P quantiles (0, 1, ..., 100%). Pick the largest S1 gain on R3TRAIN OOF that
  meets class-1 non-inferiority there (d class1 >= -0.002, class-1 correct top-1 changed <= 1%). Never chosen on
  R3DEV / FRESHDEV / LB.
* Read once on R3DEV and FRESHDEV, with the same stats as e1_r3.py (identity bootstrap 2,000, seed 20261206).

Inputs: E1DIR from e1_r3.py (r3train_oof_E1.parquet, r3dev_scores_E1.parquet, freshdev_scores_E1.parquet) and the e5full frame.
CPU, Polars + LightGBM, no pandas.
Usage: POLARS_MAX_THREADS=8 python3 p3_gate.py E1DIR OUTDIR U_R3.parquet U_FRESHDEV.parquet [E5FULL_DIR]
"""
import glob, hashlib, json, sys, time
from pathlib import Path

import numpy as np
import polars as pl
import lightgbm as lgb

T0 = time.monotonic(); E1D, OUT = Path(sys.argv[1]), Path(sys.argv[2]); OUT.mkdir(parents=True, exist_ok=True)
E5F = sys.argv[5] if len(sys.argv) > 5 else '/media/knight2/claude-data/knight1/joint_matrix_20261206/e5full'
MIX = {'class1': .97, 'class2': .02, 'class3': .01}
sha = lambda p: hashlib.file_digest(open(p, 'rb'), 'sha256').hexdigest()
log = lambda **k: print(json.dumps({'t': round(time.monotonic() - T0), **k}), flush=True)

fe = pl.scan_parquet([f for f in sorted(glob.glob(f'{E5F}/*_p*.parquet')) if not f.endswith('_universe.parquet')]).select('_group', 'key', 'cls', 'mid', 'cand_key', 'cohort', 'label', 'baseline', 'dmax', 'dmargin', 'library')
u = pl.concat([pl.scan_parquet(p).select('mid', 'cand_key', pl.col('score').alias('u')) for p in sys.argv[3:5]])
s1 = pl.concat([pl.scan_parquet(E1D / f).select('_group', 'cand_key', 's_E1') for f in ('r3train_oof_E1.parquet', 'r3dev_scores_E1.parquet', 'freshdev_scores_E1.parquet')])
d = fe.join(s1, on=['_group', 'cand_key'], how='inner').join(u, on=['mid', 'cand_key'], how='left').collect()
uni = pl.scan_parquet(sorted(glob.glob(f'{E5F}/*_universe.parquet'))).select(pl.col('gid').alias('_group'), 'key', 'cls', 'cohort').unique().collect()


def rank_cols(x):
    return x.with_columns(*[pl.col(c).fill_null(-1e9).rank('ordinal', descending=True).over('_group').alias('r_' + c) for c in ('baseline', 's_E1', 'u')])


d = rank_cols(d)


V = d.group_by('_group').agg(
    pl.col('key').first(), pl.col('cls').first(), pl.col('cohort').first(), pl.len().alias('n_cand'),
    (pl.col('baseline').filter(pl.col('r_baseline') == 1).first() - pl.col('baseline').filter(pl.col('r_baseline') == 2).first()).alias('b_margin'),
    (pl.col('s_E1').filter(pl.col('r_s_E1') == 1).first() - pl.col('s_E1').filter(pl.col('r_s_E1') == 2).first()).alias('e1_margin'),
    (pl.col('u').filter(pl.col('r_u') == 1).first() - pl.col('u').filter(pl.col('r_u') == 2).first()).alias('u_margin'),
    pl.col('dmax').filter(pl.col('r_baseline') == 1).first().alias('b1_dmax'), pl.col('dmargin').filter(pl.col('r_baseline') == 1).first().alias('b1_dmargin'),
    pl.col('library').filter(pl.col('r_baseline') == 1).first().alias('b1_library'),
    (pl.col('cand_key').filter(pl.col('r_s_E1') == 1).first() == pl.col('cand_key').filter(pl.col('r_baseline') == 1).first()).cast(pl.Int8).alias('agree_e1'),
    (pl.col('cand_key').filter(pl.col('r_u') == 1).first() == pl.col('cand_key').filter(pl.col('r_baseline') == 1).first()).cast(pl.Int8).alias('agree_u'),
    (pl.col('label').filter(pl.col('r_baseline') == 1).first() > 0).cast(pl.Int8).alias('y'))
GF = ['b_margin', 'e1_margin', 'u_margin', 'b1_dmax', 'b1_dmargin', 'b1_library', 'agree_e1', 'agree_u', 'n_cand']
GP = dict(objective='binary', learning_rate=.05, num_leaves=15, min_data_in_leaf=50, bagging_fraction=.8, bagging_freq=1, seed=11, verbose=-1, num_threads=16)
X = lambda v: v.select(GF).to_numpy().astype(np.float32)
tr = V.filter(pl.col('cohort') == 'R3TRAIN')
keys = np.array(sorted(tr['key'].unique().to_list())); rng = np.random.default_rng(20261208); rng.shuffle(keys); oof = np.zeros(tr.height)
kk = tr['key'].to_numpy()
for k in range(5):
    vk = np.isin(kk, keys[k::5]); m = lgb.train(GP, lgb.Dataset(X(tr.filter(pl.Series(~vk))), tr['y'].to_numpy()[~vk]), 300)
    oof[vk] = m.predict(X(tr.filter(pl.Series(vk))))
gate = lgb.train(GP, lgb.Dataset(X(tr), tr['y'].to_numpy()), 300)
gate.save_model(str(OUT / 'gate_model.txt')); (OUT / 'gate_model.features.json').write_text(json.dumps(GF))   # kept for a deploy notebook
V = V.with_columns(pl.Series('p', np.zeros(V.height)))
V = V.with_columns(pl.when(pl.col('cohort') == 'R3TRAIN').then(pl.lit(0.0)).otherwise(pl.Series(gate.predict(X(V)))).alias('p'))
V = V.join(tr.select('_group').with_columns(pl.Series('p_oof', oof)), on='_group', how='left').with_columns(pl.coalesce('p_oof', 'p').alias('p')).drop('p_oof')
brier = float(np.mean((oof - tr['y'].to_numpy()) ** 2))
log(stage='gate', views=V.height, train_views=tr.height, oof_brier=round(brier, 4), base_rate=round(float(tr['y'].mean()), 4))


def combined_rr(cohort, theta):
    """Per view reciprocal rank@25 of the gated order, plus the top-1 key; universe views without rows score 0."""
    x = d.filter(pl.col('cohort') == cohort).join(V.select('_group', 'p'), on='_group')
    x = x.with_columns(pl.when((pl.col('p') >= theta) & (pl.col('r_baseline') == 1)).then(pl.lit(1e9)).otherwise(pl.col('s_E1')).alias('_g'))
    r = x.with_columns(pl.col('_g').rank('ordinal', descending=True).over('_group').alias('_r'))
    v = r.group_by('_group').agg(pl.when(pl.col('label') > 0).then(pl.col('_r')).otherwise(None).min().alias('tr'),
                                 pl.col('cand_key').sort_by('_r').first().alias('top1'))
    return v.with_columns(pl.when(pl.col('tr') <= 25).then(1.0 / pl.col('tr')).otherwise(0.0).alias('rr'))


def base_rr(cohort):
    x = d.filter(pl.col('cohort') == cohort)
    v = x.group_by('_group').agg(pl.when(pl.col('label') > 0).then(pl.col('r_baseline')).otherwise(None).min().alias('tr'),
                                 pl.col('cand_key').sort_by('r_baseline').first().alias('top1'),
                                 (pl.col('label').sort_by('r_baseline').first() > 0).alias('ok'))
    return v.with_columns(pl.when(pl.col('tr') <= 25).then(1.0 / pl.col('tr')).otherwise(0.0).alias('rr'))


def compare(cohort, theta, B=0):
    u_ = uni.filter(pl.col('cohort') == cohort)
    a = u_.join(combined_rr(cohort, theta).select('_group', 'rr', 'top1'), on='_group', how='left')
    b = base_rr(cohort).select('_group', pl.col('rr').alias('rr_b'), pl.col('top1').alias('top1_b'), 'ok')
    t = a.join(b, on='_group', how='left').with_columns(pl.col('rr').fill_null(0.0), pl.col('rr_b').fill_null(0.0))
    dl = (t['rr'] - t['rr_b']).to_numpy(); cl = t['cls'].to_numpy(); kidx = {k: i for i, k in enumerate(sorted(set(t['key'].to_list())))}
    ki = np.array([kidx[k] for k in t['key'].to_list()])
    def mix(w):
        ww = w[ki]; r = {}
        for c in MIX:
            m = cl == c; r[c] = float((ww[m] * dl[m]).sum() / ww[m].sum()) if m.any() else None
        r['S1'] = sum(MIX[c] * r[c] for c in MIX) if all(r[c] is not None for c in MIX) else None
        r['S2'] = float((ww * dl).sum() / ww.sum()); return r
    pt = mix(np.ones(len(kidx)))
    c1 = t.filter((pl.col('cls') == 'class1') & pl.col('ok').fill_null(False)); flips = int((c1['top1'] != c1['top1_b']).sum())
    out = {'delta': {k: (round(v, 4) if v is not None else None) for k, v in pt.items()}, 'class1_correct_top1_changed': [flips, c1.height],
           'gated_views': int(V.filter((pl.col('cohort') == cohort) & (pl.col('p') < theta)).height)}
    out['class1_noninferior'] = None if pt['class1'] is None else bool(pt['class1'] >= -0.002 and flips <= 0.01 * max(c1.height, 1))
    if B:
        rng_ = np.random.default_rng(20261206); bs = [mix(np.bincount(rng_.integers(0, len(kidx), len(kidx)), minlength=len(kidx)).astype(float)) for _ in range(B)]
        out['ci90'] = {k: [round(float(np.percentile([x[k] for x in bs], 5)), 4), round(float(np.percentile([x[k] for x in bs], 95)), 4)] for k in pt if pt[k] is not None}
    return out


grid = sorted(set(np.quantile(oof, np.linspace(0, 1, 101)).round(6).tolist())) + [1.01]
scan = []
for th in grid:
    r = compare('R3TRAIN', th); scan.append({'theta': th, **r})
ok = [s for s in scan if s['class1_noninferior']]
best = max(ok, key=lambda s: (s['delta']['S1'], -s['theta'])) if ok else None
res = {'what': 'P3 confidence gate (PREREG_P1_P3.md)', 'gate_features': GF, 'oof_brier': brier, 'theta_scan_R3TRAIN_oof': scan,
       'theta': best['theta'] if best else None, 'script_sha256': sha(__file__)}
if best:
    res['R3DEV'] = compare('R3DEV', best['theta'], B=2000)
    if V.filter(pl.col('cohort') == 'FRESHDEV').height:
        res['FRESHDEV'] = compare('FRESHDEV', best['theta'], B=2000)
res['seconds'] = round(time.monotonic() - T0, 1); res['pandas_imported'] = 'pandas' in sys.modules
(OUT / 'p3_gate_report.json').write_text(json.dumps(res, indent=1))
print(json.dumps({k: v for k, v in res.items() if k != 'theta_scan_R3TRAIN_oof'}, indent=1), flush=True)
