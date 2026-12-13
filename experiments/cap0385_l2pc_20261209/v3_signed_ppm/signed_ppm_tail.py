import sys, numpy as np, polars as pl
sys.argv = sys.argv[:1] + ['out_safe_l2pc_v1', 'pool_check_safe_v3.parquet', '/dev/null']
exec(open('signed_ppm_check.py').read().split("res = dict(")[0])
jj = j.unique(['molecule_id']).join(pl.read_parquet(PC).select('molecule_id', 'adducts'), on='molecule_id').with_columns(pl.col('adducts').list.first().alias('a0'))
t = jj['signed_ppm'].drop_nulls().to_numpy()
print('n', len(t), 'q01/05/50/95/99', np.round(np.quantile(t, [.01, .05, .5, .95, .99]), 2), 'min/max', round(t.min(), 2), round(t.max(), 2))
for lo, hi in [(-10, 10), (-6, 2), (-5.5, 1.5), (-5, 1), (-4.5, 0.5)]:
    print(f'window [{lo},{hi}] truth kept {(np.sum((t >= lo) & (t <= hi)))}/{len(t)}; all-cands share in window', round(float(((S["signed_ppm"] >= lo) & (S["signed_ppm"] <= hi)).sum() / ((S["signed_ppm"] >= -10) & (S["signed_ppm"] <= 10)).sum()), 3))
print(jj.group_by('a0').agg(pl.len(), pl.col('signed_ppm').median().round(2).alias('med'), pl.col('signed_ppm').quantile(0.1).round(2).alias('q10'), pl.col('signed_ppm').quantile(0.9).round(2).alias('q90')).sort('len', descending=True))
