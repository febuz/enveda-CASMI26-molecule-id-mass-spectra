"""Identity-grouped exploratory ranking replay; see PREREGISTRATION.md."""
import hashlib
import json
import math
from collections import defaultdict
from pathlib import Path

import numpy as np
import polars as pl
from scipy.optimize import minimize
from scipy.special import expit

EXPECTED = {
    'v35_base.parquet': 'fee11bf77d0d49057bf9df1f252faae8687884220c179061f052d131361e9fba',
    'scores_ice.jsonl': '21dc8591618a2a364b58452324ec833756a1212dcfbdda5dea8141a2e4721da9',
    'scores_gl.jsonl': '8503a311459e00e8476a0b5e922ce1b68baef0b124304601b245e110bdbc31c7',
}
root = next(Path('/kaggle/input').rglob('v35_base.parquet')).parent
for name, expected in EXPECTED.items():
    assert hashlib.sha256((root / name).read_bytes()).hexdigest() == expected, name
scores = {}
for model in ('ice', 'gl'):
    acc = defaultdict(list)
    with (root / f'scores_{model}.jsonl').open() as fh:
        for line in fh:
            row = json.loads(line)
            if row['cos'] is not None and math.isfinite(row['cos']):
                acc[(row['gid'], row['smiles'])].append(float(row['cos']))
    scores[model] = {k: sum(v) / len(v) for k, v in acc.items()}

raw = defaultdict(list)
for row in pl.read_parquet(root / 'v35_base.parquet').sort('gid', 'rank').iter_rows(named=True):
    if not row['truth_in_msg']:
        raw[row['gid']].append(row)
assert len(raw) == 216
groups = {}
for gid, rows in raw.items():
    assert [int(r['rank']) for r in rows] == list(range(1, len(rows) + 1))
    assert len({r['cand_key'] for r in rows}) == len(rows)
    assert sum(int(r['label'] == 1) for r in rows) <= 1
    formulas = defaultdict(list)
    for i, row in enumerate(rows):
        formulas[row['formula'] if row['formula'] is not None else f'unknown:{i}'].append(i)
    base = np.zeros(len(rows)); x = np.zeros((len(rows), 2)); shuffled = np.zeros_like(x)
    for formula, indices in formulas.items():
        if len(indices) < 2:
            continue
        vectors = [[float(rows[i]['sc']) for i in indices]]
        vectors += [[scores[m].get((gid, rows[i]['smiles'])) for i in indices] for m in ('ice', 'gl')]
        for col, values in enumerate(vectors):
            finite = [v for v in values if v is not None and math.isfinite(v)]
            if len(finite) < 2:
                continue
            mean = np.mean(finite); std = np.std(finite, ddof=1)
            zs = [(v - mean) / std if v is not None and math.isfinite(v) and std > 0 else 0. for v in values]
            if col == 0:
                base[indices] = zs
            else:
                x[indices, col - 1] = zs
        seed = int(hashlib.sha256((gid + '|' + str(formula) + '|20261206').encode()).hexdigest()[:16], 16)
        shuffled[indices] = x[indices][np.random.default_rng(seed).permutation(len(indices))]
    truth = next((i for i, row in enumerate(rows) if row['label'] == 1), None)
    sc = np.asarray([float(r['sc']) for r in rows]); sd = float(sc.std(ddof=1)) if len(sc) > 1 else 0.
    gap = float((sc[0] - sc[1]) / sd) if len(sc) > 1 and sd > 0 else float('inf')
    groups[gid] = dict(rows=rows, key=rows[0]['key'], cls=rows[0]['cls'], truth=truth,
                       formulas=list(formulas.values()), base=base, x=x, shuffled=shuffled, gap=gap)
keys = sorted({g['key'] for g in groups.values()})
assert len(keys) == 108
assert all({g['cls'] for g in groups.values() if g['key'] == key} == {'class2', 'class3'} for key in keys)
fold_of = {str(k): i % 5 for i, k in enumerate(np.random.default_rng(20261206).permutation(keys))}


def fit(train, field):
    xx, bb, ww = [], [], []
    for g in train:
        t = g['truth']
        if t is None:
            continue
        ids = next(ids for ids in g['formulas'] if t in ids)
        other = [i for i in ids if i != t]
        if not other:
            continue
        xx.extend(g[field][t] - g[field][other]); bb.extend(g['base'][t] - g['base'][other])
        ww.extend([1 / len(other)] * len(other))
    x = np.asarray(xx); b = np.asarray(bb); w = np.asarray(ww); w /= w.sum()
    def objective(beta):
        z = b + x @ beta
        return float(np.sum(w * np.logaddexp(0, -z)) + .1 * beta @ beta), -(x.T @ (w * expit(-z))) + .2 * beta
    result = minimize(objective, np.zeros(2), jac=True, method='L-BFGS-B', options={'maxiter': 500, 'ftol': 1e-12})
    assert result.success and np.isfinite(result.x).all()
    return result.x


def order_for(g, field, weights):
    order = list(range(len(g['rows']))); fused = g['base'] + g[field] @ weights
    for ids in g['formulas']:
        moved = [ids[k] for k in np.argsort(-fused[ids], kind='stable')]
        for slot, i in zip(ids, moved):
            order[slot] = i
    assert sorted(order) == list(range(len(order)))
    return order


def rank(g, order):
    return 0 if g['truth'] is None else order.index(g['truth']) + 1


records = []; coefficients = []
for fold in range(5):
    train = [g for g in groups.values() if fold_of[g['key']] != fold]
    test = [g for g in groups.values() if fold_of[g['key']] == fold]
    assert not ({g['key'] for g in train} & {g['key'] for g in test})
    beta = fit(train, 'x'); beta_shuffle = fit(train, 'shuffled')
    coefficients.append({'fold': fold, 'weights': beta.tolist(), 'shuffle_weights': beta_shuffle.tolist(),
                         'train_identities': len({g['key'] for g in train}), 'test_identities': len({g['key'] for g in test})})
    for g in test:
        base = list(range(len(g['rows']))); learned = order_for(g, 'x', beta)
        protected = [0] + [i for i in learned if i != 0]
        low_gap = learned if g['gap'] <= .1 else protected
        shuffled = order_for(g, 'shuffled', beta_shuffle)
        zeroed = order_for(g, 'x', np.zeros(2))
        arms = {'baseline': base, 'learned': learned, 'protect_top1': protected,
                'gap_exception': low_gap, 'score_shuffle': shuffled, 'zero_forward': zeroed}
        record = {'key': g['key'], 'class': g['cls'], 'present60': g['truth'] is not None,
                  'gap_exception_used': g['gap'] <= .1}
        for name, order in arms.items():
            assert sorted(order) == base
            record[name + '_rank'] = rank(g, order)
        records.append(record)

out = {'scope': 'reused non-MSG exact-key DEV; class1 unavailable; not V39s; no confirmation',
       'inputs': EXPECTED, 'identities': len(keys), 'groups': len(records), 'folds': coefficients,
       'negative_control_limit': 'feature shuffle/zero; no wrong-spectrum or empty-spectrum inference',
       'candidate_expansion': False, 'class1': None, 'metrics': {}, 'contrasts': {}}
lookup = {(r['key'], r['class']): r for r in records}
draws = np.random.default_rng(20261206).integers(0, len(keys), (10000, len(keys)))
for cls in ('class2', 'class3'):
    rs = [lookup[(k, cls)] for k in keys]
    out['metrics'][cls] = {}
    for arm in ('baseline', 'learned', 'protect_top1', 'gap_exception', 'score_shuffle', 'zero_forward'):
        ranks = np.array([r[arm + '_rank'] for r in rs]); rr = np.where((ranks > 0) & (ranks <= 25), 1 / np.maximum(ranks, 1), 0.)
        present = ranks > 0
        out['metrics'][cls][arm] = {'n': len(rs), 'missing_top60': int((~present).sum()),
            'recall60': float(present.mean()), 'recall25': float(((ranks > 0) & (ranks <= 25)).mean()),
            'top1': int((ranks == 1).sum()), 'mrr25_all': float(rr.mean()),
            'mrr25_conditional': float(rr[present].mean()) if present.any() else None}
    out['contrasts'][cls] = {}
    base_ranks = np.array([r['baseline_rank'] for r in rs]); base_rr = np.where((base_ranks > 0) & (base_ranks <= 25), 1 / np.maximum(base_ranks, 1), 0.)
    for arm in ('learned', 'protect_top1', 'gap_exception', 'score_shuffle', 'zero_forward'):
        ranks = np.array([r[arm + '_rank'] for r in rs]); rr = np.where((ranks > 0) & (ranks <= 25), 1 / np.maximum(ranks, 1), 0.)
        delta = rr - base_rr; boot = delta[draws].mean(axis=1)
        out['contrasts'][cls][arm] = {'delta_mrr25': float(delta.mean()), 'ci90': np.quantile(boot, [.05, .95]).tolist(),
            'wins': int((delta > 0).sum()), 'losses': int((delta < 0).sum()),
            'lost_top1': int(((base_ranks == 1) & (ranks != 1)).sum()),
            'gained_top1': int(((base_ranks != 1) & (ranks == 1)).sum())}
    out['metrics'][cls]['gap_exception_queries'] = sum(r['gap_exception_used'] for r in rs)
Path('/kaggle/working/selective_oof_report.json').write_text(json.dumps(out, indent=2, allow_nan=False) + '\n')
pl.DataFrame(records).write_parquet('/kaggle/working/selective_oof_rows.parquet')
print(json.dumps(out, indent=2, allow_nan=False))
