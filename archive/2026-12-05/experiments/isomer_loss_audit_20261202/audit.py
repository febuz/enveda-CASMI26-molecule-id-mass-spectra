"""Fixed-cache diagnostic: sequential oracle MRR loss attribution, not model gain."""
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np
import polars as pl

root = next(Path('/kaggle/input').rglob('v35_base.parquet')).parent
manifest = json.loads((root / 'replay_inputs_manifest.json').read_text())
expected = 'fee11bf77d0d49057bf9df1f252faae8687884220c179061f052d131361e9fba'
assert manifest['files']['v35_base.parquet']['sha256'] == expected
assert hashlib.sha256((root / 'v35_base.parquet').read_bytes()).hexdigest() == expected
base = pl.read_parquet(root / 'v35_base.parquet').sort('gid', 'rank')
groups = defaultdict(list)
for row in base.iter_rows(named=True):
    groups[row['gid']].append(row)
assert len(groups) == 600 and base['key'].n_unique() == 300
records = []
for gid, rows in groups.items():
    assert [int(r['rank']) for r in rows] == list(range(1, len(rows)+1))
    assert len({(r['key'], r['cls'], r['truth_in_msg']) for r in rows}) == 1
    truth = [r for r in rows if r['label'] == 1]
    assert len(truth) <= 1
    rank = int(truth[0]['rank']) if truth else 0
    rr = 1/rank if 0 < rank <= 25 else 0.0
    present = float(bool(truth))
    slot = min(int(r['rank']) for r in rows if r['formula'] == truth[0]['formula']) if truth else 0
    slot_rr = 1/slot if 0 < slot <= 25 else 0.0
    same_before = sum(r['rank'] < rank and r['formula'] == truth[0]['formula'] for r in rows) if truth else 0
    other_before = rank-1-same_before if truth else 0
    category = ('absent' if not truth else 'correct_top1' if rank == 1 else
                'wrong_top1_same_formula' if rows[0]['formula'] == truth[0]['formula'] else 'wrong_top1_other_formula')
    rec = dict(gid=gid, key=rows[0]['key'], cls=rows[0]['cls'], msg=bool(rows[0]['truth_in_msg']),
               rank=rank, first_truth_formula_slot=slot, same_formula_distractors_before=same_before,
               other_formula_distractors_before=other_before, category=category, baseline=rr,
               absent_loss=1-present, cross_formula_residual=present-slot_rr,
               within_formula_reorder_gain=slot_rr-rr)
    assert min(rec['absent_loss'], rec['cross_formula_residual'], rec['within_formula_reorder_gain']) >= -1e-12
    assert abs(rr+rec['absent_loss']+rec['cross_formula_residual']+rec['within_formula_reorder_gain']-1) < 1e-12
    records.append(rec)
fields = ['baseline', 'absent_loss', 'cross_formula_residual', 'within_formula_reorder_gain']
result = dict(scope='Reused V26e top60 DEV; oracle diagnostic only, no class1, no new model, no official score attribution',
              attribution='Ordered counterfactual: current -> perfect within-formula permutation preserving formula slots -> free ranking -> all truths available. Not causal or order-independent; within-formula movement can pass intervening other-formula candidates.',
              input_sha256=expected, groups=len(records), identities=300,
              bootstrap='10000 paired identity draws; same identities/classes kept together; seed 20261202; descriptive CI90, no selection gate',
              results={})
rng = np.random.default_rng(20261202)
for exposure in ('all', 'non_msg', 'msg'):
    selected = [r for r in records if exposure == 'all' or r['msg'] == (exposure == 'msg')]
    keys = sorted({r['key'] for r in selected})
    lookup = {(r['key'], r['cls']): r for r in selected}
    assert len(lookup) == 2*len(keys)
    values = np.array([[[lookup[(key, cls)][field] for field in fields] for cls in ('class2','class3')] for key in keys])
    draws = rng.integers(0, len(keys), size=(10000,len(keys)))
    boots = values[draws].mean(axis=1)
    strata = {}
    for i, cls in enumerate(('class2','class3')):
        part = [r for r in selected if r['cls'] == cls]
        metrics = {}
        for j, field in enumerate(fields):
            metrics[field] = dict(mean=float(values[:,i,j].mean()), ci90=np.quantile(boots[:,i,j],[.05,.95]).tolist())
        strata[cls] = dict(n=len(part), categories=dict(Counter(r['category'] for r in part)), metrics=metrics,
                           truths_below25=sum(r['rank']>25 for r in part),
                           same_formula_distractors_before_total=sum(r['same_formula_distractors_before'] for r in part),
                           other_formula_distractors_before_total=sum(r['other_formula_distractors_before'] for r in part))
    delta = values[:,1,0]-values[:,0,0]
    strata['class3_minus_class2_baseline'] = dict(mean=float(delta.mean()),ci90=np.quantile(boots[:,1,0]-boots[:,0,0],[.05,.95]).tolist())
    result['results'][exposure] = strata
out = Path('/kaggle/working')
(out/'isomer_loss_audit.json').write_text(json.dumps(result, indent=2, allow_nan=False))
pl.DataFrame(records).write_parquet(out/'query_diagnostics.parquet')
print(json.dumps(result, indent=2, allow_nan=False))
