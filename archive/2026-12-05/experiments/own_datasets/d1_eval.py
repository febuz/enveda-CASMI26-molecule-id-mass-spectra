"""D1 evaluation (Claude, 29-11): does the knownness prior v2 rank the truth higher than our current prior v1 inside the FRESHDEV
PubChem windows, on top of the A2 Pad57+v7 fusion? Input: runs/L350F/a2_dump/candidates.parquet (measured-mass windows, 297 queries,
truth present in 81.8%), smiles->ik14 map, d1 features per ik14.
Arms (LightGBM LambdaRank, grouped 5-fold CV by query, fixed params, same seed):
  F0   : fus only (reference ordering, no learning)
  LIN1 : z(fus) + 0.3*z(pop_v1)   (the V26g/X7 rule)
  C1   : learned on [z(fus), pop_v1, z(pop_v1)]
  C2   : learned on [z(fus)] + all v1+v2 knownness features (raw and z within query)
Metric: MRR@25 over all 297 queries (truth absent -> 0); paired bootstrap C2 - C1 and C2 - LIN1.
Pre-registered gate (AUDIT 29-11): C2 - C1 >= +0.01 with lo90 > 0 -> build the D1 Kaggle generator and a V26h candidate."""
from __future__ import annotations
import json, sys, time
from pathlib import Path
import numpy as np
import polars as pl
assert 'pandas' not in sys.modules
R = Path('/mnt/pmem1/casmi26/runs/L350F'); OUT = R/'d1_eval'; OUT.mkdir(exist_ok=True); NQ = 297


def zq(df, cols):
    return df.with_columns([((pl.col(c)-pl.col(c).mean().over('mid'))/(pl.col(c).std(ddof=0).over('mid')+1e-9)).fill_nan(0.).fill_null(0.).alias('z_'+c) for c in cols])


def mrr_by_query(df, col):
    d = df.with_columns(pl.col(col).rank('ordinal', descending=True).over('mid').alias('_r')).filter(pl.col('is_truth'))
    return {m: (1/r if r <= 25 else 0.) for m, r in zip(d['mid'].to_list(), d['_r'].to_list())}


def main():
    import lightgbm as lgb
    c = pl.read_parquet(R/'a2_dump/candidates.parquet'); m = pl.read_parquet(OUT/'smiles_ik14.parquet'); f = pl.read_parquet(OUT/'features.parquet')
    feat = [x for x in f.columns if x not in ('ik14',)]
    d = c.join(m, on='smiles', how='left').join(f, on='ik14', how='left')
    d = d.with_columns([pl.col(x).cast(pl.Float64).fill_null(0.) for x in feat]).with_columns(pl.col('year_first').replace(0., 2030.))
    d = d.with_columns(pl.col('fus').rank('ordinal', descending=True).over('mid').alias('_rf')).filter(pl.col('_rf') <= 2000).drop('_rf')   # fix 29-11: LambdaRank max 10k rows/query; same top-2000-by-fusion pool for every arm (as the V26g cap)
    d = zq(d, ['fus', 'pop_v1'] + [x for x in feat if x != 'pop_v1'])
    cover = float(d.filter(pl.col('is_truth'))['n_cids'].gt(0).mean())
    arms_learn = {'C1': ['z_fus', 'pop_v1', 'z_pop_v1'],
                  'C2': ['z_fus'] + feat + ['z_'+x for x in feat]}
    mids = sorted(d['mid'].unique().to_list()); rng = np.random.default_rng(20261129); fold = dict(zip(mids, rng.permutation(len(mids)) % 5))
    d = d.with_columns(pl.col('mid').replace_strict(fold, default=0).alias('_fold')).sort('mid')
    P = dict(objective='lambdarank', metric='ndcg', ndcg_eval_at=[25], learning_rate=0.05, num_leaves=15, min_data_in_leaf=100, feature_fraction=0.8,
             bagging_fraction=0.8, bagging_freq=1, lambdarank_truncation_level=30, seed=7, deterministic=True, num_threads=16, verbose=-1)
    y = d['is_truth'].cast(pl.Int8).to_numpy(); g = d['mid'].to_numpy(); fq = d['_fold'].to_numpy(); scores = {}
    for name, cols in arms_learn.items():
        X = d.select(cols).to_numpy(); s = np.zeros(len(y))
        for k in range(5):
            tr, te = fq != k, fq == k; _, cnt = np.unique(g[tr], return_counts=True)
            s[te] = lgb.train(P, lgb.Dataset(X[tr], y[tr], group=cnt), num_boost_round=300).predict(X[te])
        scores[name] = s
    d = d.with_columns([pl.Series('s_'+k, v) for k, v in scores.items()]).with_columns((pl.col('z_fus') + 0.3*pl.col('z_pop_v1')).alias('s_LIN1'), pl.col('fus').alias('s_F0'))
    per = {a: mrr_by_query(d, 's_'+a) for a in ('F0', 'LIN1', 'C1', 'C2')}
    vec = {a: np.array([per[a].get(q, 0.) for q in mids]) for a in per}
    rep = {'queries_total': NQ, 'queries_with_truth_in_window': len(per['F0']), 'truth_key_coverage': round(cover, 4),
           'mrr25': {a: round(float(v.sum()/NQ), 4) for a, v in vec.items()}}
    for a_, b_ in (('C2', 'C1'), ('C2', 'LIN1'), ('LIN1', 'F0'), ('C1', 'F0')):
        dd = vec[a_]-vec[b_]; bs = [rng.choice(dd, len(dd)).sum()/NQ for _ in range(4000)]
        rep[f'{a_}-{b_}'] = {'delta': round(float(dd.sum()/NQ), 4), 'lo90': round(float(np.quantile(bs, .05)), 4), 'hi90': round(float(np.quantile(bs, .95)), 4)}
    rep['gate_passed'] = bool(rep['C2-C1']['delta'] >= .01 and rep['C2-C1']['lo90'] > 0)
    imp = lgb.train(P, lgb.Dataset(d.select(arms_learn['C2']).to_numpy(), y, group=np.unique(g, return_counts=True)[1]), num_boost_round=300).feature_importance('gain')
    rep['top_features_C2'] = sorted(zip(arms_learn['C2'], [float(x) for x in imp]), key=lambda t: -t[1])[:12]
    (OUT/'report.json').write_text(json.dumps(rep, indent=1)); print(json.dumps(rep, indent=1))


if __name__ == '__main__':
    main()
