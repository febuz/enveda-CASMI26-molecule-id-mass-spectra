"""Lists of the exact V39cv notebook on U-vast (shards 35-44), without labels: one parquet for `confirm --extra`, the sha256 values, and the runtime.
Compares them with the lists that z4_train.py makes from the saved tables of run V39cp_v2_U (same models, label free)."""
import hashlib, json, sys
from pathlib import Path
import polars as pl
sys.path.insert(0, '/media/knight2/claude-data/knight1/testcases15k_20261212')
import z4_train as Z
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
# the same lists through z4_train.py: frozen final models, mode mix50, no label is read
a = Z.argparse.Namespace(z4='/dev/shm/testcases15k/z4', runs='/dev/shm/testcases15k/runs/V39cp_v2_U', shards=list(range(35, 45)), nthread=6, out=str(O))
u, _ = Z.open_blocks(a, a.shards, r3dev=False)
bst, (blank, jev) = Z.load_final(O, 'Z4be', 6), Z.columns('Z4be')
nb, eq, bad = dict(zip(T['molecule_id'], T['keys'].to_list())), 0, []
for b in u:
    for i, s in Z.predict(bst, b, blank, jev, list(range(len(b.mids)))).items():
        L = [str(q) for q in Z.lists_u(b, i, s, 'mix50')]
        if L == list(nb[b.mids[i]]):
            eq += 1
        else:
            bad.append((b.mids[i], next((p + 1 for p, (x, y) in enumerate(zip(L, nb[b.mids[i]])) if x != y), min(len(L), len(nb[b.mids[i]])) + 1)))
out = {'molecules': T.height, 'lists_sha256': hashlib.sha256(f.read_bytes()).hexdigest(), 'equal_to_z4_train': eq, 'different_first_at_place': bad[:40], 'shards': rec,
       'seconds_stage6_11_total': round(sum(x['seconds_stage6_11'] for x in rec), 1)}
(O / 'U_vast_V39cv_notebook.json').write_text(json.dumps(out, indent=1))
print(json.dumps({k: v for k, v in out.items() if k != 'shards'}))
