"""Training score, validation score and gap of one ranker arm in the mode of the notebook (mix50). Shards 0-34 only; no training.

Per fold the fold model scores 20 training molecules from each of the first 20 shards (the same sample as z4_train.py cv) and its own held-out molecules.
  train_gap.py --arm Z4be --mode mix50 --nthread 6 OUT.json
"""
import argparse
import json
import os
from pathlib import Path

import numpy as np

import z4_train as Z


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('out_json'), ap.add_argument('--arm', default='Z4be'), ap.add_argument('--mode', default='mix50'), ap.add_argument('--nthread', type=int, default=6)
    ap.add_argument('--z4', default='/dev/shm/testcases15k/z4'), ap.add_argument('--runs', default='/dev/shm/testcases15k/runs/V39cp_v2_U')
    ap.add_argument('--labels', default=str(Z.K / 'testcases15k_20261212/U/U_labels.parquet')), ap.add_argument('--models', default='/dev/shm/testcases15k/z4out/models')
    a = ap.parse_args()
    a.cmd = 'cv'
    import xgboost as xgb
    labels, (u, _), (blank, jev) = Z.load_labels(a.labels), Z.open_blocks(a, list(range(35)), r3dev=False), Z.columns(a.arm)
    res = {'arm': a.arm, 'mode': a.mode, 'folds': []}
    score = lambda b, idx, m: [Z.rr_of(Z.lists_u(b, i, s, a.mode), Z.truth_keys(b, i, labels)) for i, s in Z.predict([m], b, blank, jev, idx).items()]
    for k in range(5):
        m = xgb.Booster({'nthread': a.nthread})
        m.load_model(str(Path(a.models) / f'{a.arm}_fold{k}.json'))
        m.set_param({'nthread': a.nthread, 'device': 'cpu'})
        train = [x for b in u[:20] for x in score(b, [i for i in range(len(b.mids)) if b.fold[i] != k][:20], m)]
        held = [x for b in u for x in score(b, [i for i in range(len(b.mids)) if b.fold[i] == k], m)]
        res['folds'].append({'fold': k, 'train': round(float(np.mean(train)), 4), 'n_train': len(train), 'validation': round(float(np.mean(held)), 4), 'n_validation': len(held)})
        print(json.dumps(res['folds'][-1]), flush=True)
    t = float(np.mean([f['train'] for f in res['folds']]))
    v = float(np.average([f['validation'] for f in res['folds']], weights=[f['n_validation'] for f in res['folds']]))
    res.update(train=round(t, 4), validation=round(v, 4), gap_pct=round(100 * (t - v) / t, 1))
    Path(a.out_json).write_text(json.dumps(res, indent=1) + '\n')
    print(json.dumps({x: res[x] for x in ('arm', 'mode', 'train', 'validation', 'gap_pct')}))


if __name__ == '__main__':
    os.environ.setdefault('NUMPY_MADVISE_HUGEPAGE', '0')
    main()
