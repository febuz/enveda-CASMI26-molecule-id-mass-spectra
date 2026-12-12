"""H3 comparison (lineage e5, 11-12-2026, Claude 0440f7): production E5 dump (Safe Stage 5) against the training frames.

Per frame it reports:
1. pool size and source mix per molecule/view;
2. for each of the 69 b0 columns, quantiles, NaN fraction and the two-sample KS statistic against production;
3. with --prod-nocap, the A/B difference per candidate between the Safe library cap and no cap.

No labels are used; the visible test has none. Output: JSON plus a short Markdown table.
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
import polars as pl
from scipy.stats import ks_2samp

ap = argparse.ArgumentParser()
ap.add_argument('--prod', required=True, type=Path)
ap.add_argument('--prod-nocap', type=Path)
ap.add_argument('--train', action='append', default=[], help='name=path/to/e5_dump.parquet')
ap.add_argument('--pool-only', action='append', default=[], help='name=path: frame used for pool size and source mix only')
ap.add_argument('--out', required=True, type=Path)
a = ap.parse_args()
sys.path.append('/media/knight2/claude-data/knight1/zoo_20261211/lineage')
import e5_contract as C  # noqa: E402

KEY = 'molecule_id'
SRC = {'pubchem': ('src_pubchem', 'pubchem'), 'catalog_vt': ('src_catalog_vt', 'catalog_vt'), 't2': ('src_t2', 't2'), 'expansion': ('expansion', 'expansion')}


def load(p):
    df = pl.read_parquet(p)
    if KEY not in df.columns and '_group' in df.columns:
        df = df.rename({'_group': KEY})
    return df


def qs(x):
    x = x[np.isfinite(x)]
    if not len(x):
        return None
    return {k: round(float(np.quantile(x, p)), 4) for k, p in (('p05', .05), ('p50', .5), ('p95', .95))}


def pool_stats(df):
    flags = {}
    for name, cands in SRC.items():
        c = next((c for c in cands if c in df.columns), None)
        if c is not None:
            flags[name] = c
    def flag(c):
        # harness panels carry t2 as a text tag ('' = no T2); everything else is boolean
        return ((pl.col(c).fill_null('') != '') if df.schema[c] == pl.String else pl.col(c).fill_null(False).cast(pl.Boolean)).cast(pl.Int64)
    per = df.group_by(KEY).agg([pl.len().alias('pool')] + [flag(c).sum().alias(n) for n, c in flags.items()])
    out = {'views': per.height, 'rows': df.height}
    for c in ['pool'] + list(flags):
        v = per[c].to_numpy().astype(float)
        out[c] = {k: round(float(np.quantile(v, p)), 1) for k, p in (('p05', .05), ('p25', .25), ('p50', .5), ('p75', .75), ('p95', .95))} | {'max': float(v.max())}
    return out


prod = load(a.prod)
frames = {'prod_safe': prod}
for t in a.train:
    n, p = t.split('=', 1)
    frames[n] = load(Path(p))
res = {'pool': {n: pool_stats(df) for n, df in frames.items()}, 'columns': {}}
for t in a.pool_only:
    n, p = t.split('=', 1)
    res['pool'][n] = pool_stats(load(Path(p)))
for col in C.B0:
    row = {}
    pv = prod[col].cast(pl.Float64).to_numpy() if col in prod.columns else None
    for n, df in frames.items():
        if col not in df.columns:
            row[n] = {'missing': True}
            continue
        v = df[col].cast(pl.Float64).to_numpy()
        row[n] = {'nan_frac': round(float(np.mean(~np.isfinite(v))), 4), 'q': qs(v)}
        if n != 'prod_safe' and pv is not None:
            x, y = pv[np.isfinite(pv)], v[np.isfinite(v)]
            if len(x) and len(y):
                row[n]['ks_vs_prod'] = round(float(ks_2samp(x, y).statistic), 4)
    res['columns'][col] = row
if a.prod_nocap:
    nc = load(a.prod_nocap)
    j = prod.join(nc, on=[KEY, 'cand_key'], how='inner', suffix='__nocap')
    ab = {'rows_cap': prod.height, 'rows_nocap': nc.height, 'rows_joined': j.height}
    for col in C.B0:
        if col in prod.columns and col + '__nocap' in j.columns:
            d = (j[col].cast(pl.Float64) - j[col + '__nocap'].cast(pl.Float64)).to_numpy()
            d = d[np.isfinite(d)]
            if len(d) and np.any(np.abs(d) > 1e-6):
                ab[col] = {'frac_changed': round(float(np.mean(np.abs(d) > 1e-6)), 4), 'mean_abs': round(float(np.mean(np.abs(d))), 5), 'max_abs': round(float(np.max(np.abs(d))), 5)}
    res['library_cap_ab'] = ab
a.out.mkdir(parents=True, exist_ok=True)
(a.out / 'h3_compare.json').write_text(json.dumps(res, indent=1))
names = [n for n in frames if n != 'prod_safe']
lines = ['| kolom | ' + ' | '.join(f'KS {n}' for n in names) + ' | p50 prod | ' + ' | '.join(f'p50 {n}' for n in names) + ' |',
         '|---|' + '---|' * (2 * len(names) + 1)]
for col, row in res['columns'].items():
    ks = [str(row.get(n, {}).get('ks_vs_prod', '—')) for n in names]
    p50 = [str((row.get(n, {}).get('q') or {}).get('p50', '—')) for n in ['prod_safe'] + names]
    lines.append(f'| `{col}` | ' + ' | '.join(ks) + ' | ' + ' | '.join(p50) + ' |')
(a.out / 'h3_compare_table.md').write_text('\n'.join(lines) + '\n')
print(json.dumps({'pool': res['pool'], 'library_cap_ab_cols': sorted(k for k in res.get('library_cap_ab', {}) if k not in ('rows_cap', 'rows_nocap', 'rows_joined'))}, indent=1))
