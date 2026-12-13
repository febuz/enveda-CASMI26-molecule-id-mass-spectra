#!/usr/bin/env python3
"""How much does the score on set U depend on similarity to the training molecules? (Claude 0440f7, 12-12-2026)

U is a random hold-out, so many U molecules have a close analogue in the training data. The hidden test scores far lower (E5 line
0.385 on the leaderboard, about 0.30 on molecules without a library hit; U 0.67). This script measures the gradient:
  nn      for every labelled U molecule of shards 00-34: highest Tanimoto (Morgan radius 2, 2048 bits) to a training identity
          outside U, over all 273,833 identities and over the timsTOF identities only -> U/U_nn.parquet
  table   MRR per similarity band for E5, production and the three Z3 modes on the shards that have features
Shards 35-44 are not read.   nn_strata.py nn | nn_strata.py table --shards 0-20"""
import argparse
import json
from pathlib import Path

import numpy as np
import polars as pl

N = Path('/media/knight2/claude-data/knight1/testcases15k_20261212')
W = Path('/media/knight2/claude-data/knight1/trackb_20261207/cv5')
EDGES = (0.0, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 1.01)


def nn():
    import torch
    torch.set_num_threads(16)
    ids = pl.concat([pl.read_parquet(f'/dev/shm/testcases15k/shardsU/shard_{s:02d}/test.parquet', columns=['molecule_id']).unique() for s in range(35)])['molecule_id'].to_list()
    lab = pl.read_parquet(N / 'U/U_labels.parquet')
    allu = set(lab['metric_key'].to_list())
    lab = lab.filter(pl.col('molecule_id').is_in(ids))
    mol = pl.read_parquet(W / 'fold0/work/molecules.parquet', columns=['key', 'smiles', 'mass'])
    tims = dict(pl.read_parquet(W / 'cv5_folds.parquet', columns=['key', 't_identity']).iter_rows())
    fp = np.load(W / 'fold0/work/fingerprints.npy', mmap_mode='r')
    print('fingerprints', fp.shape, fp.dtype, flush=True)
    bits = (lambda a: np.unpackbits(np.asarray(a), axis=1)) if fp.shape[1] == 256 else np.asarray
    row = {k: i for i, k in enumerate(mol['key'].to_list())}
    q = [row[k] for k in lab['metric_key'].to_list()]
    keep = np.array([i for i, k in enumerate(mol['key'].to_list()) if k not in allu])
    t = np.array([tims[k] for k in mol['key'].to_list()])[keep]
    Q = torch.from_numpy(bits(fp[sorted(q)]).astype(np.float32))[torch.from_numpy(np.argsort(np.argsort(q)))]
    nq = Q.sum(1)
    best, best_t, arg = torch.zeros(len(q)), torch.zeros(len(q)), torch.zeros(len(q), dtype=torch.long)
    for a in range(0, len(keep), 8192):
        idx = keep[a:a + 8192]
        B = torch.from_numpy(bits(fp[idx]).astype(np.float32))
        inter = Q @ B.T
        sim = inter / (nq[:, None] + B.sum(1)[None] - inter).clamp(min=1)
        m, j = sim.max(1)
        u = m > best
        best[u], arg[u] = m[u], torch.from_numpy(idx)[j[u]]
        tt = torch.from_numpy(t[a:a + 8192])
        if tt.any():
            best_t = torch.maximum(best_t, sim[:, tt].max(1).values)
    out = pl.DataFrame({'molecule_id': lab['molecule_id'], 'nn_all': best.numpy(), 'nn_tims': best_t.numpy(), 'nn_key': [mol['key'][int(i)] for i in arg], 'nn_smiles': [mol['smiles'][int(i)] for i in arg]})
    out.write_parquet(N / 'U/U_nn.parquet')
    print(json.dumps({'molecules': out.height, 'quantiles': {str(p): round(float(out['nn_all'].quantile(p)), 3) for p in (0.05, 0.1, 0.25, 0.5, 0.75, 0.9)}}))


def table(a):
    import z4_train as z
    a.shards = [i for p in a.shards.split(',') for x, _, y in [p.partition('-')] for i in range(int(x), int(y or x) + 1)]
    assert max(a.shards) < 35
    a.cmd, a.z4, a.runs = 'table', '/dev/shm/testcases15k/z4', '/dev/shm/testcases15k/runs/V39cp_v2_U'
    T = z.baselines_u(a, a.shards, z.load_labels(str(N / 'U/U_labels.parquet'))).join(pl.read_parquet(N / 'U/U_nn.parquet'), on='molecule_id', how='left')
    val = ['E5', 'production', *[f'Z3_{m}' for m in z.MODES]]
    res = {'molecules': T.height, 'all': {c: round(float(T[c].mean()), 4) for c in val}, 'bands': []}
    for col in ('nn_all', 'nn_tims'):
        for lo, hi in zip(EDGES[:-1], EDGES[1:]):
            S = T.filter((pl.col(col) >= lo) & (pl.col(col) < hi))
            if S.height:
                res['bands'].append({'similarity': col, 'band': f'{lo:.1f}-{min(hi, 1.0):.1f}', 'n': S.height, 'in_pool': round(float(S['in_pool'].mean()), 3), **{c: round(float(S[c].mean()), 4) for c in val}})
    print(json.dumps(res, indent=0))


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('cmd', choices=('nn', 'table'))
    ap.add_argument('--shards', default='0-34')
    a = ap.parse_args()
    nn() if a.cmd == 'nn' else table(a)
