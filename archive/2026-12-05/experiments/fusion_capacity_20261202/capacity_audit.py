"""Issue36: preregistered fixed-top60 DEV oracle diagnostic, not a predictor."""
import hashlib
import json
from collections import defaultdict
from pathlib import Path
import polars as pl

root = next(Path('/kaggle/input').rglob('v35_base.parquet')).parent
manifest = json.loads((root / 'replay_inputs_manifest.json').read_text())
for name, entry in manifest['files'].items():
    assert hashlib.file_digest((root / name).open('rb'), 'sha256').hexdigest() == entry['sha256']
assert manifest['files']['v35_base.parquet']['sha256'] == 'fee11bf77d0d49057bf9df1f252faae8687884220c179061f052d131361e9fba'
base = pl.read_parquet(root / 'v35_base.parquet').sort('gid', 'rank')
groups = defaultdict(list)
for row in base.iter_rows(named=True):
    groups[row['gid']].append(row)
assert len(groups) == 600
assert base['key'].n_unique() == 300
records = []
for gid, candidates in groups.items():
    head = candidates[0]
    truths = [r for r in candidates if r['label'] == 1]
    assert len(truths) <= 1, 'Truth alias ambiguity requires review'
    truth = truths[0] if truths else None
    rank = int(truth['rank']) if truth else 0
    slot = min(int(r['rank']) for r in candidates if r['formula'] == truth['formula']) if truth else 0
    records.append({'cls': head['cls'], 'key': head['key'], 'msg': bool(head['truth_in_msg']),
                    'present': int(truth is not None), 'recall25': int(0 < rank <= 25),
                    'rr': 1.0 / rank if 0 < rank <= 25 else 0.0,
                    'slot_oracle_rr': 1.0 / slot if 0 < slot <= 25 else 0.0})
result = {'issue': 36, 'scope': 'Reused DEV fixed V26e top60; no class1, no new model inference; oracle is NOT deployable',
          'input_manifest': manifest, 'groups': len(groups), 'identities': base['key'].n_unique(),
          'rdkit_status': 'No chemistry recomputed; labels and identity keys inherited from frozen input',
          'black_status': 'Exact-key non-MSG is NOT catalogue-black or scaffold-disjoint proof',
          'denominator': 'All 600 expected cached groups retained; no assertion about queries omitted upstream',
          'results': {}}
for cls in ('class2', 'class3'):
    assert sum(r['cls'] == cls for r in records) == 300
    for exposure in ('all', 'msg', 'non_msg'):
        selected = [r for r in records if r['cls'] == cls and (exposure == 'all' or r['msg'] == (exposure == 'msg'))]
        n = len(selected)
        result['results'][cls + '/' + exposure] = {
            'groups': n, 'identities': len({r['key'] for r in selected}),
            'truths_in_pool': sum(r['present'] for r in selected),
            'truths_absent_from_pool': sum(1-r['present'] for r in selected),
            'pool_recall_and_free_ranking_oracle_mrr': sum(r['present'] for r in selected)/n,
            'baseline_recall25': sum(r['recall25'] for r in selected)/n,
            'baseline_mrr25': sum(r['rr'] for r in selected)/n,
            'formula_slot_oracle_mrr25': sum(r['slot_oracle_rr'] for r in selected)/n}
Path('/kaggle/working/capacity_audit.json').write_text(json.dumps(result, indent=2, allow_nan=False))
print(json.dumps(result, indent=2, allow_nan=False))
