"""Replication test of arm_step.rerank against e_arms.py on the FRESHDEV harness frames (Claude, 6 December 2026).

arm_step.py must reproduce the decision object that e_arms.py evaluated. This runs arm_step's dedup, add_block and
rerank on the FRESHDEV e5full frame with the same U/S score files and the saved model/gate, then checks:
1. arm score s equals e_arms's saved freshdev_scores_<ARM>.parquet (max abs diff);
2. the number of views in arm order (p < theta) equals the report's gated_views.FRESHDEV;
3. the per-class MRR@25 delta (gated order vs E0 baseline) equals the report's gate FRESHDEV_vs_E0 delta.
Labels are read only for check 3 (FRESHDEV, already read by e_arms.py; no new information).
Usage: ARM=E1S python3 test_arm_step_parity.py J/e5full J/e_arms U_FD S_FD
"""
import glob, json, os, sys
from pathlib import Path

import lightgbm as lgb
import numpy as np
import polars as pl

sys.path.insert(0, str(Path(__file__).parent))
import arm_step as A

E5F, EA, U_FD, S_FD = sys.argv[1:5]; ARM = os.environ.get('ARM', 'E1S')
rep = json.load(open(f'{EA}/e_arms_report_{ARM}.json'))['arms'][ARM]; theta = rep['gate']['theta']
feats = json.load(open(f'{EA}/model_{ARM}.txt.features.json')); gf = json.load(open(f'{EA}/gate_{ARM}.features.json'))
model = lgb.Booster(model_file=f'{EA}/model_{ARM}.txt'); gate = lgb.Booster(model_file=f'{EA}/gate_{ARM}.txt')
parts = [f for f in sorted(glob.glob(f'{E5F}/FRESHDEV_*.parquet')) if not f.endswith('_universe.parquet')]
d = pl.concat([pl.read_parquet(f) for f in parts], how='vertical_relaxed').filter(pl.col('cohort') == 'FRESHDEV')
d = d.with_columns(pl.col('_group').cast(pl.String).alias('molecule_id'),
                   pl.when(pl.col('cls') == 'class1').then(pl.lit('class1')).otherwise(pl.lit('class2_3')).alias('view_lib'))
d = d.sort(['molecule_id', 'baseline', 'cand_key'], descending=[False, True, False], maintain_order=True).unique(subset=['molecule_id', 'cand_key'], keep='first', maintain_order=True)
blocks = {'E1S': ['u', 's'], 'E2': ['u2']}[ARM]; ub = {'E1S': 'u', 'E2': 'u2'}[ARM]
src = {'u': (U_FD, ('mid', 'cand_key')), 's': (S_FD, ('mid', 'cand_key', 'view_lib')), 'u2': (U_FD, ('mid', 'cand_key'))}
for b in blocks:
    f, on = src[b]
    d = A.add_block(d, b, pl.read_parquet(f, columns=list(on) + ['score']).rename({'score': b}), on=on)
x, V, p = A.rerank(d, model, gate, feats, gf, theta, ub)
ref = pl.read_parquet(f'{EA}/freshdev_scores_{ARM}.parquet').select(pl.col('_group').cast(pl.String).alias('molecule_id'), 'cand_key', f's_{ARM}')
j = x.select('molecule_id', 'cand_key', 's').join(ref, on=['molecule_id', 'cand_key'], how='full', coalesce=True)
out = {'rows': x.height, 'ref_rows': ref.height, 'unmatched': int(j['s'].null_count() + j[f's_{ARM}'].null_count()),
       's_max_abs_diff': float((j['s'] - j[f's_{ARM}']).abs().max()), 'arm_order_views': int((~V['keep']).sum()),
       'report_gated_views': rep['gate']['gated_views']['FRESHDEV']}
# MRR@25 (cand_key ranks, as e_arms per_view) over the FRESHDEV universe
uni = pl.concat([pl.read_parquet(f) for f in sorted(glob.glob(f'{E5F}/FRESHDEV_*_universe.parquet'))]).filter(pl.col('cohort') == 'FRESHDEV') \
    .select(pl.col('gid').cast(pl.String).alias('molecule_id'), 'cls').unique()
rr = lambda col: x.with_columns(pl.col(col).rank('ordinal', descending=True).over('molecule_id').alias('_k')).group_by('molecule_id').agg(
    pl.when(pl.col('label') > 0).then(pl.col('_k')).otherwise(None).min().alias('tr')).with_columns(
    pl.when(pl.col('tr') <= 25).then(1.0 / pl.col('tr')).otherwise(0.0).alias(col + '_rr')).select('molecule_id', col + '_rr')
t = uni.join(rr('_g'), on='molecule_id', how='left').join(rr('baseline'), on='molecule_id', how='left').fill_null(0.0)
out['delta_by_class'] = {r['cls']: round(r['d'], 4) for r in t.group_by('cls').agg((pl.col('_g_rr') - pl.col('baseline_rr')).mean().alias('d')).to_dicts()}
out['report_delta'] = {k: v for k, v in rep['gate']['FRESHDEV_vs_E0']['delta'].items() if k.startswith('class')}
out['pass'] = bool(out['unmatched'] == 0 and out['s_max_abs_diff'] < 1e-9 and out['arm_order_views'] == out['report_gated_views']
                   and all(abs(out['delta_by_class'].get(c, 0.) - (v or 0.)) < 1e-4 for c, v in out['report_delta'].items() if v is not None))
print(json.dumps(out, indent=1))
