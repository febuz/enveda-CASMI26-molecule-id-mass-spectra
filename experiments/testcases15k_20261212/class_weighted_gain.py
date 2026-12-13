"""A9.3: gain of the chosen mode over E5 on R3DEV per class, weighted to the expected classes of the hidden test. Only a mention, no gate."""
import json
import numpy as np
import polars as pl
R = pl.read_parquet('/dev/shm/testcases15k/z4out/report_R3DEV.parquet')
key, cls = R['metric_key'].to_numpy(), R['cls'].to_numpy()
u, inv = np.unique(key, return_inverse=True)
rng = np.random.default_rng(20261212)
W = np.stack([np.bincount(rng.integers(0, len(u), len(u)), minlength=len(u)) for _ in range(4000)]).astype(float)
out = {}
for c in ('Z4be_mix50', 'Z4be_unlocked', 'Z3_mix50', 'Z4j_mix30'):
    d = (R[c] - R['E5']).to_numpy()
    m, b = {}, {}
    for k in ('class1', 'class2', 'class3'):
        q = cls == k
        s, n = np.bincount(inv[q], weights=d[q], minlength=len(u)), np.bincount(inv[q], minlength=len(u)).astype(float)
        m[k], b[k] = float(d[q].mean()), (W @ s) / np.maximum(W @ n, 1)
    G = lambda x, q: 0.12 * x['class1'] + 0.88 * ((1 - q) * x['class2'] + q * x['class3'])
    out[c] = {'per_klasse': {k: round(v, 4) for k, v in m.items()}, **{f'G({q})': [round(G(m, q), 4), [round(float(v), 4) for v in np.percentile(G(b, q), [2.5, 97.5])]] for q in (0.5, 0.81)}}
json.dump(out, open('/dev/shm/testcases15k/z4out/gq.json', 'w'), indent=1)
print(json.dumps(out))
