"""Stop conditions a-e of the PREREG deploy addendum (15:29 UTC) on a V39aa Kaggle output (Claude, 6 December 2026).

Reads the kernel output directory (e5_dump.parquet, arm_views_E1S.parquet, submission_audit.json) and the dev frames
(e5full R3DEV + FRESHDEV with the dev U/S scores, as e_arms.py), and reports:
a. arm-order views (p < theta) <= 10% of test views;
b. _e5 recomputed from the dumped _z* and pop_e1 equals the dumped _e5 (max |diff| <= 1e-6);
c. for the arm's 10 highest-gain features: test median inside the dev [p1, p99];
d. U and S coverage >= 90% of candidates;
e. E0 (baseline) top-1 vs production (prod) top-1 differ in <= 10% of views.
Exit code 0 only if all pass. Labels are not read.
Usage: python3 check_v39aa_output.py OUTDIR ARMDIR E5FULL U_R3 U_FD S_R3 S_FD
"""
import glob, json, sys
from pathlib import Path

import lightgbm as lgb
import numpy as np
import polars as pl

sys.path.insert(0, str(Path(__file__).parent))
import arm_step as A

OUT, ADIR, E5F, U_R3, U_FD, S_R3, S_FD = sys.argv[1:8]; OUT, ADIR = Path(OUT), Path(ADIR)
audit = json.loads((OUT / 'submission_audit.json').read_text()); st = audit['arm_step']
dump = pl.read_parquet(OUT / 'e5_dump.parquet'); V = pl.read_parquet(OUT / 'arm_views_E1S.parquet')
res = {'views': V.height, 'dump_rows': dump.height}
# a
res['a_arm_order_share'] = float((~V['keep']).mean()); res['a_pass'] = res['a_arm_order_share'] <= 0.10
# b
W = {'P': .40, 'B': .20, 'S': .15, 'R4b': .10, 'R4s': .15}
e5 = sum(W[k] * dump['_z' + k].to_numpy() for k in W) + .15 * dump['pop_e1'].to_numpy()
res['b_e5_max_abs'] = float(np.max(np.abs(e5 - dump['_e5'].to_numpy()))); res['b_pass'] = res['b_e5_max_abs'] <= 1e-6
# d
res['d_coverage'] = st['block_coverage']; res['d_pass'] = all(v >= 0.90 for v in st['block_coverage'].values())
# e
t = dump.group_by('molecule_id').agg(pl.col('cand_key').sort_by('baseline').last().alias('b'), pl.col('cand_key').sort_by('prod').last().alias('p'))
res['e_e0_vs_prod_top1_differ_share'] = float((t['b'] != t['p']).mean()); res['e_pass'] = res['e_e0_vs_prod_top1_differ_share'] <= 0.10
# c: dev frames with the same blocks, test frame as arm_step builds it
model = lgb.Booster(model_file=str(ADIR / 'model_E1S.txt')); feats = json.loads((ADIR / 'model_E1S.txt.features.json').read_text())
gain = dict(zip(model.feature_name(), model.feature_importance('gain'))); names = model.feature_name()
top = [feats[names.index(n)] if n.startswith('Column_') else n for n in sorted(gain, key=gain.get, reverse=True)[:10]]
parts = [f for f in sorted(glob.glob(f'{E5F}/*_p*.parquet')) if not f.endswith('_universe.parquet')]
dev = pl.concat([pl.read_parquet(f) for f in parts], how='vertical_relaxed').filter(pl.col('cohort').is_in(['R3DEV', 'FRESHDEV']))
dev = dev.with_columns(pl.col('_group').cast(pl.String).alias('molecule_id'),
                       pl.when(pl.col('cls') == 'class1').then(pl.lit('class1')).otherwise(pl.lit('class2_3')).alias('view_lib'))
dev = A.add_block(dev, 'u', pl.concat([pl.read_parquet(f, columns=['mid', 'cand_key', 'score']) for f in (U_R3, U_FD)]).rename({'score': 'u'}), on=('mid', 'cand_key'))
dev = A.add_block(dev, 's', pl.concat([pl.read_parquet(f, columns=['mid', 'cand_key', 'view_lib', 'score']) for f in (S_R3, S_FD)]).rename({'score': 's'}), on=('mid', 'cand_key', 'view_lib'))
tst = dump.sort(['molecule_id', 'baseline', 'cand_key'], descending=[False, True, False], maintain_order=True).unique(subset=['molecule_id', 'cand_key'], keep='first', maintain_order=True)
ch = pl.read_parquet(OUT / 'arm_channels_E1S.parquet')
tst = tst.join(ch.select('molecule_id', 'cand_key', pl.col('chan_u').alias('u'), pl.col('chan_s').alias('s')), on=['molecule_id', 'cand_key'], how='left')
for b in ('u', 's'):
    tst = tst.with_columns(pl.col(b).is_not_null().cast(pl.Int8).alias(f'{b}_avail'),
                           ((pl.col(b) - pl.col(b).mean().over('molecule_id')) / (pl.col(b).std().over('molecule_id') + 1e-9)).alias(f'{b}_z'),
                           pl.col(b).rank('ordinal', descending=True).over('molecule_id').alias(f'{b}_rank'),
                           (pl.col(b) - pl.col(b).max().over('molecule_id')).alias(f'{b}_gap'))
rows = {}
for f in top:
    dv = dev[f].drop_nulls().cast(pl.Float64).to_numpy(); tv = tst[f].drop_nulls().cast(pl.Float64).to_numpy()
    lo, hi = np.quantile(dv, [.01, .99]); med = float(np.median(tv)) if len(tv) else float('nan')
    rows[f] = {'test_median': med, 'dev_p1': float(lo), 'dev_p99': float(hi), 'dev_median': float(np.median(dv)), 'inside': bool(lo <= med <= hi)}
res['c_top10_gain'] = rows; res['c_pass'] = all(r['inside'] for r in rows.values())
res['report'] = {k: st.get(k) for k in ('kept_views', 'arm_order_views', 'top1_changed_vs_driver', 'arm_top1_differs_from_e0', 'n_cand_quantiles', 'p_quantiles', 'seconds')}
res['all_pass'] = all(res[k] for k in ('a_pass', 'b_pass', 'c_pass', 'd_pass', 'e_pass'))
print(json.dumps(res, indent=1))
sys.exit(0 if res['all_pass'] else 1)
