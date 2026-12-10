"""Label-free sanity of the L2 channel in Safe v3: where do strong library hits land in the L2 order?"""
import json, sys
import numpy as np
import polars as pl
safe = sys.argv[1]
e5 = pl.read_parquet(f'{safe}/e5_dump.parquet', columns=['molecule_id', 'cand_key', '_e5', 'dmax', 'library', 'fp_mlp'])
l2 = pl.read_parquet(f'{safe}/l2tims_score.parquet')
p = (e5.group_by(['molecule_id', 'cand_key']).agg(pl.col('_e5').max(), pl.col('dmax').max(), pl.col('fp_mlp').max())
     .join(l2.group_by(['molecule_id', 'cand_key']).agg(pl.col('l2tims_score').max()), on=['molecule_id', 'cand_key'], how='left'))
p = p.with_columns(
    pl.col('l2tims_score').rank('ordinal', descending=True).over('molecule_id').alias('r_l2'),
    pl.col('_e5').rank('ordinal', descending=True).over('molecule_id').alias('r_e5'),
    pl.col('fp_mlp').rank('ordinal', descending=True).over('molecule_id').alias('r_fp'),
    pl.len().over('molecule_id').alias('n'))
def summ(frame, label):
    r = frame['r_l2'].to_numpy(); n = frame['n'].to_numpy()
    return {label: {'rows': frame.height, 'l2_rank_median': float(np.median(r)) if len(r) else None,
                    'l2_rank_le5': int((r <= 5).sum()), 'l2_rank_rel_median': round(float(np.median(r / n)), 3) if len(r) else None}}
strong = p.filter(pl.col('dmax') >= 0.9)
top_e5 = p.filter(pl.col('r_e5') == 1)
out = {}
out.update(summ(strong, 'library_hits_dmax_ge_0.9'))
out.update(summ(top_e5, 'e5_leaders'))
out.update(summ(p.filter(pl.col('r_fp') == 1), 'fpnet_leaders'))
corr = []
for (mid,), g in p.group_by('molecule_id'):
    a, b = g['r_l2'].to_numpy().astype(float), g['r_fp'].to_numpy().astype(float)
    if len(a) > 5: corr.append(np.corrcoef(a, b)[0, 1])
out['spearman_l2_vs_fpnet_median'] = round(float(np.nanmedian(corr)), 3)
corr = []
for (mid,), g in p.group_by('molecule_id'):
    a, b = g['r_l2'].to_numpy().astype(float), g['r_e5'].to_numpy().astype(float)
    if len(a) > 5: corr.append(np.corrcoef(a, b)[0, 1])
out['spearman_l2_vs_e5_median'] = round(float(np.nanmedian(corr)), 3)
print(json.dumps(out, indent=1))
