#!/usr/bin/env python3
"""The existing Z3 ranker on top of the V39cu lists (E5 as the last step) instead of the production lists, on U shards 0-34 and per group. No new
model and no Z4 number. Claude 0440f7, 12-12-2026."""
import json
from pathlib import Path

import numpy as np
import polars as pl

import z4_train as z

N = Path(__file__).resolve().parent


class A:
    cmd, z4, runs = 'z3_on_e5final', '/dev/shm/testcases15k/z4', '/dev/shm/testcases15k/runs/V39cp_v2_U'


U = z.baselines_u(A, list(range(35)), z.load_labels(str(N / 'U/U_labels.parquet')))
R = pl.read_parquet('/dev/shm/testcases15k/z4out/r3dev_z3_oof.parquet')
val = ['production', 'E5final', 'V39cp', 'V39cq', 'Z3_locked', 'Z3_unlocked', 'Z3_route']
key, res = U['metric_key'].to_list(), {'molecules': U.height, 'U': {}, 'R3DEV': {}}
for c in val:
    d, e = (U[c] - U['E5final']).to_numpy(), (U[c] - U['production']).to_numpy()
    res['U'][c] = {'mrr': round(float(U[c].mean()), 4), 'top1': round(float((U[c] == 1).mean()), 4), 'vs_E5final': [round(float(d.mean()), 4), *z.boot(key, d)], 'vs_production': [round(float(e.mean()), 4), *z.boot(key, e)]}
for c in ('E5', 'Z3_locked', 'Z3_unlocked', 'Z3_route'):
    d = (R[c] - R['E5']).to_numpy()
    res['R3DEV'][c] = {'mrr': round(float(R[c].mean()), 4), 'vs_E5': [round(float(d.mean()), 4), *z.boot(R['metric_key'].to_list(), d)], **{k: round(float(R.filter(pl.col('cls') == k)[c].mean()), 4) for k in sorted(R['cls'].unique())}}
G = z.subgroups(str(N / 'U/U_labels.parquet'), '/dev/shm/testcases15k/shardsU', list(range(35))).join(U, on='molecule_id', how='inner')
res['groups'] = {r['groep']: {k: round(v, 4) if isinstance(v, float) else v for k, v in r.items() if k != 'groep'} for r in G.group_by('groep').agg(pl.len().alias('n'), *[pl.col(c).mean() for c in val]).sort('groep').to_dicts()}
s = pl.read_parquet('/dev/shm/testcases15k/stage11_U.parquet').select('molecule_id', 'pool', pl.col('productie'), pl.col('alleen E5'))
s = s.with_columns((pl.col('alleen E5') - pl.col('productie')).alias('winst'), pl.col('pool').qcut(5, labels=['q1', 'q2', 'q3', 'q4', 'q5']).alias('kwint'))
res['winst_per_poolgrootte'] = [{'kwintiel': str(r['kwint']), 'pool': [r['lo'], r['hi']], 'n': r['n'], 'productie': round(r['p'], 4), 'E5': round(r['e'], 4), 'winst': round(r['w'], 4)}
                                for r in s.group_by('kwint').agg(pl.len().alias('n'), pl.col('pool').min().alias('lo'), pl.col('pool').max().alias('hi'), pl.col('productie').mean().alias('p'), pl.col('alleen E5').mean().alias('e'), pl.col('winst').mean().alias('w')).sort('lo').to_dicts()]
lab = pl.read_parquet(N / 'U/U_labels.parquet')
res['label_columns'] = lab.columns
x = U.join(s.select('molecule_id', 'pool', 'winst'), on='molecule_id')
res['spearman_pool_winst'] = round(float(np.corrcoef(x['pool'].rank().to_numpy(), x['winst'].rank().to_numpy())[0, 1]), 4)
(N / 'receipts/z3_on_e5final.json').write_text(json.dumps(res, indent=1, ensure_ascii=False) + '\n')
for k in ('U', 'R3DEV', 'groups'):
    print(k)
    for n, v in res[k].items():
        print(f'  {n:28s}', json.dumps(v))
for r in res['winst_per_poolgrootte']:
    print(r)
print('spearman', res['spearman_pool_winst'], res['label_columns'])
