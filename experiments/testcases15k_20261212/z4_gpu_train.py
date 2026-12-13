#!/usr/bin/env python3
"""Trains the Z4 rankers from the rows exported by `z4_train.py export`. Same rows, groups, weights, blanked columns, parameters and seeds as
`z4_train.py cv` and `final`; only the device differs. No score of any held-out molecule is computed here. Claude 0440f7, 12-12-2026.

Usage: z4_gpu_train.py EXPORT_DIR OUT_DIR ARMS(comma) DEVICE(cuda|cpu) [ROUNDS] [NTHREAD] [WHAT(folds,final)]"""
import hashlib
import json
import sys
import time
from pathlib import Path

import numpy as np
import xgboost as xgb

src, out, arms, device = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3].split(','), sys.argv[4]
spec = json.loads((src / 'spec.json').read_text())
rounds = int(sys.argv[5]) if len(sys.argv) > 5 else spec['rounds']
nthread = int(sys.argv[6]) if len(sys.argv) > 6 else 4
what = sys.argv[7].split(',') if len(sys.argv) > 7 else ['folds', 'final']
out.mkdir(parents=True, exist_ok=True)
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
for f, h in spec['files'].items():
    assert sha(src / f) == h, f'{f} differs from the export'
X, J, L, y, sizes = (np.load(src / f'{n}.npy', mmap_mode='r') for n in ('X', 'J', 'L', 'y', 'sizes'))
plans = np.load(src / 'plans.npz')
stop = np.cumsum(sizes)
start = stop - sizes
jobs = ([(k, spec['seeds'][0], f'fold{k}') for k in range(5)] if 'folds' in what else []) + ([('final', s, f'final_seed{s}') for s in spec['seeds']] if 'final' in what else [])
rec, t0 = [], time.time()
for arm in arms:
    s = spec['arms'][arm]
    last, d = None, None
    for k, seed, name in jobs:
        t = time.time()
        if last != k:
            g, w = plans[f"{s['plan']}_{k}_g"], plans[f"{s['plan']}_{k}_w"]
            rows = np.concatenate([np.arange(start[i], stop[i]) for i in g])
            A = np.array(X[rows], dtype=np.float32)
            A[:, s['blank']] = np.nan
            parts = [A] + [np.array(J[rows]) if e == 'J' else np.array(L[rows])[:, :5] if e == 'N' else np.array(L[rows]) for e in s['extra']]
            d = xgb.DMatrix(np.hstack(parts) if len(parts) > 1 else A, label=np.array(y[rows]), missing=np.nan)
            d.set_group(np.array(sizes[g]))
            d.set_weight(w)
            last, shape = k, [len(rows), sum(q.shape[1] for q in parts)]
            del A, parts
        b = xgb.train({**spec['params'], 'device': device, 'nthread': nthread, 'seed': seed}, d, num_boost_round=rounds)
        used = {int(f[1:]) for f in b.get_score(importance_type='weight')}
        assert not used & set(s['blank']), 'a blanked column is used'
        p = out / f'{arm}_{name}.json'
        b.save_model(str(p))
        rec.append({'file': p.name, 'sha256': sha(p), 'arm': arm, 'fit': name, 'rounds': rounds, 'groups': len(g), 'rows': shape[0], 'columns': shape[1], 'features_used': len(used), 'seconds': round(time.time() - t, 1)})
        print(json.dumps({'t': round(time.time() - t0, 1), **rec[-1]}), flush=True)
        (out / 'train_receipt.json').write_text(json.dumps({'xgboost': xgb.__version__, 'cuda_build': bool(xgb.build_info().get('USE_CUDA')), 'device': device, 'nthread': nthread, 'spec_sha256': sha(src / 'spec.json'),
                                                            'code_sha256': sha(__file__), 'export_code_sha256': spec['code_sha256'], 'models': rec}, indent=1) + '\n')
print(json.dumps({'stage': 'done', 'models': len(rec), 'seconds': round(time.time() - t0, 1)}))
