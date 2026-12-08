"""Class-3 catalogue-record leak check for the V39ag BASE features (Claude, 8 December 2026). No model fit; polars/numpy only.

Why: in e5full class-3 (novel) views every truth row is the truth's catalogue record; HX-00 corrected only coconut and
pop_e1. At test time a novel truth enters through PubChem or expansion and has no library spectra of its own. If a
feature separates class-3 truths from the rows of the channel they would arrive through much better than it separates
class-2 truths from catalogue rows, V39ag carries the same leak.

Per group with a truth row: the truth's mid-rank percentile among non-truth rows of the comparison channel
(class 3: PubChem rows when truth_pc_rank > 0, else expansion rows; class 2 and 1: catalogue rows), averaged over groups.
Also the share of truths / comparison rows with the feature > 0, and the pop_e1 source test.
Usage: python3 class3_leak_check.py E5FULL_DIR SPEC_JSON OUT_JSON
"""
import json, sys
from pathlib import Path

import numpy as np
import polars as pl

d, spec, out = Path(sys.argv[1]), json.loads(Path(sys.argv[2]).read_text()), Path(sys.argv[3])
BASE = list(spec['base']) + [c for c in spec.get('degenerate', []) if c not in spec['base']]
EXTRA = ['_group', 'cls', 'catv', 'label', 'pc_rank', 'truth_pc_rank', 'parent_pop', 'truth_parent_pop', 'pop', 'pop_e1', 'pc_pop', 'truth_pc_pop']
files = sorted(p for p in d.glob('*.parquet') if 'universe' not in p.name)
frames = []
for p in files:
    have = pl.read_parquet_schema(p)
    cols = [c for c in dict.fromkeys(EXTRA + BASE) if c in have]
    frames.append(pl.read_parquet(p, columns=cols).with_columns(pl.lit(p.stem).alias('src')))
D = pl.concat(frames, how='diagonal_relaxed').with_columns((pl.col('src') + '_' + pl.col('_group').cast(pl.String)).alias('qg'))
eps = 1e-6
D = D.with_columns(
    pl.when(pl.col('pc_rank') > 0).then(pl.lit('pc'))
      .when((pl.col('parent_pop') > 0) | ((pl.col('pop_e1') - (pl.col('parent_pop') - 1.0)).abs() < eps)).then(pl.lit('exp'))
      .when((pl.col('pop_e1') - pl.col('pop')).abs() < eps).then(pl.lit('cat'))
      .otherwise(pl.lit('other')).alias('ch'),
    (~(((pl.col('pop_e1') - pl.col('pop')).abs() < eps) | ((pl.col('pop_e1') - (pl.col('parent_pop') - 1.0)).abs() < eps)
       | (((pl.col('pop_e1') - pl.col('pc_pop')).abs() < eps) & (pl.col('pc_rank') > 0)))).alias('pop_e1_unexplained'))
R = {'files': [p.name for p in files], 'rows': D.height, 'features': BASE}
# channel table and the pop_e1 source test per class x label
R['channels'] = {f'{c}|{l}': dict(D.filter((pl.col('cls') == c) & (pl.col('label') == l)).group_by('ch').len().iter_rows())
                 for c in ('class1', 'class2', 'class3') for l in (0, 1)}
R['pop_e1_unexplained'] = {f'{c}|{l}': int(D.filter((pl.col('cls') == c) & (pl.col('label') == l))['pop_e1_unexplained'].sum())
                           for c in ('class1', 'class2', 'class3') for l in (0, 1)}
T = D.filter(pl.col('label') == 1)
R['truth_pc_rank_class3'] = {'gt0': int((T.filter(pl.col('cls') == 'class3')['truth_pc_rank'] > 0).sum()), 'n': int((T['cls'] == 'class3').sum())}
pct = {c: {f: [] for f in BASE} for c in ('class1', 'class2', 'class3')}
pos = {c: {f: [0, 0, 0.0, 0] for f in BASE} for c in pct}   # truths>0, truths, comp share>0 sum, groups
for (qg,), g in D.group_by(['qg']):
    t = g.filter(pl.col('label') == 1)
    if t.height != 1:
        continue
    cls = t['cls'][0]
    if cls not in pct:
        continue
    want = ('pc' if (t['truth_pc_rank'][0] or 0) > 0 else 'exp') if cls == 'class3' else 'cat'
    comp = g.filter((pl.col('label') == 0) & (pl.col('ch') == want))
    if comp.height < 5:
        continue
    for f in BASE:
        if f not in g.columns:
            continue
        x = np.nan_to_num(comp[f].to_numpy().astype(np.float64)); tv = float(np.nan_to_num(t[f].to_numpy().astype(np.float64))[0])
        pct[cls][f].append(float((x < tv).mean() + 0.5 * (x == tv).mean()))
        s = pos[cls][f]; s[0] += tv > 0; s[1] += 1; s[2] += float((x > 0).mean()); s[3] += 1
R['groups_used'] = {c: len(pct[c][BASE[0]]) for c in pct}
rows = []
for f in BASE:
    r = {'feature': f}
    for c in pct:
        v = pct[c][f]
        r[c] = round(float(np.mean(v)), 4) if v else None
        s = pos[c][f]
        r[c + '_truth_gt0'] = round(s[0] / s[1], 4) if s[1] else None
        r[c + '_comp_gt0'] = round(s[2] / s[3], 4) if s[3] else None
    r['excess_c3_vs_c2'] = round(abs((r['class3'] or .5) - .5) - abs((r['class2'] or .5) - .5), 4)
    rows.append(r)
R['table'] = sorted(rows, key=lambda r: -r['excess_c3_vs_c2'])
out.write_text(json.dumps(R, indent=1))
print(json.dumps({k: R[k] for k in ('rows', 'channels', 'pop_e1_unexplained', 'truth_pc_rank_class3', 'groups_used')}))
for r in R['table'][:24]:
    print(json.dumps(r))
