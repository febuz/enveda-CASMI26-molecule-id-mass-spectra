#!/usr/bin/env python3
"""E5 blended with the out-of-fold L2-tims score on R3DEV (development views), per class. Same blends as `l2_oof_u.py read` on set U. Claude 0440f7, 12-12-2026."""
from pathlib import Path

import numpy as np
import polars as pl

import z4_train as z

Z = Path('/dev/shm/testcases15k/z4')
b = z.Block(Z, 'r3dev')
L = np.load(Z / 'r3dev_L2.npy')
iE, iM = z.A2.index('_e5'), z.A2.index('F_H_ctx_abs_ppm') if 'F_H_ctx_abs_ppm' in z.A2 else None
zs = lambda v: (np.nan_to_num(v, nan=np.nanmin(v)) - np.nanmean(v)) / (np.nanstd(v) + 1e-9)
rows = []
for i, m in enumerate(b.mids):
    q, w = b.start[i], b.stop[i]
    l2, nul = L[q:w, 0] / 0.1 + 2.0 * L[q:w, 1], L[q:w, 2] / 0.1 + 2.0 * L[q:w, 3]
    ok = bool(np.isfinite(l2).all())
    e5 = zs(np.asarray(b.X[q:w, iE], np.float64))
    rr = lambda s: z.rr_r3dev(b, i, s, False)
    r = {'molecule_id': m, 'metric_key': b.metric[i], 'cls': b.cls[i], 'l2': ok, 'in_pool': bool(b.y[q:w].max() > 0), 'E5': rr(e5)}
    if not ok:
        l2 = nul = np.zeros(w - q)
    r.update({'L2': rr(zs(l2)), 'null': rr(zs(nul)), 'L2-null': rr(zs(l2 - nul))})
    for x in (0.1, 0.2, 0.3, 0.4, 0.5, 0.6):
        r[f'E5+{x}L2'] = rr((1 - x) * e5 + x * zs(l2))
    for x in (0.3, 0.5):
        r[f'E5+{x}(L2-null)'] = rr((1 - x) * e5 + x * zs(l2 - nul))
    rows.append(r)
D = pl.DataFrame(rows)
D.write_parquet(Z / 'l2_read_r3dev.parquet')
val = [c for c in D.columns if c not in ('molecule_id', 'metric_key', 'cls', 'l2', 'in_pool')]
print('views', D.height, 'met L2-score', int(D['l2'].sum()))
for name, S in [('alle', D), *[(c, D.filter(pl.col('cls') == c)) for c in sorted(D['cls'].unique())], ('klasse 3 in pool', D.filter((pl.col('cls') == 'class3') & pl.col('in_pool')))]:
    print(f'{name:18s} n={S.height:4d}', ' '.join(f'{c}={float(S[c].mean()):.4f}' for c in val))
for c in ('E5+0.3L2', 'E5+0.5L2', 'E5+0.5(L2-null)'):
    for name, S in [('alle', D), *[(k, D.filter(pl.col('cls') == k)) for k in sorted(D['cls'].unique())]]:
        d = (S[c] - S['E5']).to_numpy()
        print(f'{c:18s} {name:8s} verschil {d.mean():+.4f}  95%-interval {z.boot(S["metric_key"].to_list(), d)}')
