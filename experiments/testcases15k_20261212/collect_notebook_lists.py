"""Lists of the exact V39cv notebook on U-vast (shards 35-44), without labels: one parquet for `confirm --extra`, the sha256 values, and the runtime.
The comparison with the lists of z4_train.py happens inside `confirm`: shards 35-44 stay locked for every other command."""
import hashlib, json
from pathlib import Path
import polars as pl
R, O = Path('/dev/shm/testcases15k/runs/V39cv_U'), Path('/dev/shm/testcases15k/z4out')
rows, rec = [], []
for i in range(35, 45):
    w = R / f'shard_{i}/work'
    r = json.loads((w / 'runner_receipt.json').read_text())
    assert r['status'] == 'ok' and r['nb_sha256'].startswith('55c15a972843bde8'), (i, r['status'], r['nb_sha256'][:16])
    L = [json.loads(x) for x in open(w / 'molecule_detail.jsonl', encoding='utf-8') if x.strip()]
    k = 'keys' if 'keys' in L[0] else next(q for q in L[0] if 'key' in q)
    rows += [{'molecule_id': x['molecule_id'], 'keys': [str(q) for q in x[k]]} for x in L]
    dump = hashlib.sha256((w / 'e5_dump.parquet').read_bytes()).hexdigest()
    assert dump == r['resumed_stage5_from']
    rec.append({'shard': i, 'molecules': len(L), 'seconds_stage6_11': r['seconds'], 'stage5_dump_sha256': dump, 'submission_sha256': hashlib.sha256((w / 'submission.csv').read_bytes()).hexdigest()})
T = pl.DataFrame(rows).sort('molecule_id')
assert T.height == T['molecule_id'].n_unique() == 1040 and T['keys'].list.len().max() <= 25
f = O / 'U_vast_V39cv_notebook.parquet'
T.write_parquet(f)
out = {'molecules': T.height, 'lists_sha256': hashlib.sha256(f.read_bytes()).hexdigest(), 'shards': rec,
       'seconds_stage6_11_total': round(sum(x['seconds_stage6_11'] for x in rec), 1)}
(O / 'U_vast_V39cv_notebook.json').write_text(json.dumps(out, indent=1))
print(json.dumps({k: v for k, v in out.items() if k != 'shards'}))
