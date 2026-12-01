"""Kaggle CPU audit of existing V35 predictions; exploratory, not confirmation.

Reproduce the production sample-standard-deviation z transform, count training
membership even when the truth is absent from top60, and bootstrap identities
jointly across classes. Fixed existing arms only; no weight or model fitting.
"""
import hashlib
import json
from collections import defaultdict
from pathlib import Path

import numpy as np
import polars as pl

root = next(Path('/kaggle/input').rglob('v35_base.parquet')).parent
manifest = json.loads((root/'replay_inputs_manifest.json').read_text())
for name, entry in manifest['files'].items():
    assert hashlib.file_digest((root/name).open('rb'), 'sha256').hexdigest() == entry['sha256']
base = pl.read_parquet(root/'v35_base.parquet').sort('gid', 'rank')
scores = {}
for model in ('ice', 'gl'):
    accumulated = defaultdict(list)
    for line in (root/f'scores_{model}.jsonl').open():
        row = json.loads(line)
        if row['cos'] is not None:
            accumulated[(row['gid'], row['smiles'])].append(row['cos'])
    scores[model] = {key: sum(values)/len(values) for key, values in accumulated.items()}
groups = defaultdict(list)
for row in base.iter_rows(named=True):
    groups[row['gid']].append(row)
results = []
for gid, candidates in groups.items():
    header = candidates[0]
    truth = next((row for row in candidates if row['label'] == 1), None)
    baseline_rank = truth['rank'] if truth else None
    baseline_rr = 1/baseline_rank if baseline_rank and baseline_rank <= 25 else 0.
    for arm, models in [('ice', ('ice',)), ('gl', ('gl',)), ('ice_gl', ('ice', 'gl'))]:
        for transform in ('production', 'legacy_dev'):
            new_rank = baseline_rank
            if truth and truth['in_group']:
                members = [row for row in candidates if row['formula'] == truth['formula']]
                slots = sorted(row['rank'] for row in members)
                vectors = [[row['sc'] for row in members]]
                vectors.extend([scores[model].get((gid, row['smiles'])) for row in members] for model in models)
                zs = []
                for values in vectors:
                    finite = [v for v in values if v is not None and np.isfinite(v)]
                    if transform == 'production':
                        if len(finite) < 2:
                            zs.append(np.zeros(len(values)))
                            continue
                        mean = sum(finite)/len(finite)
                        std = np.sqrt(sum((v-mean)**2 for v in finite)/(len(finite)-1))
                        zs.append(np.asarray([(v-mean)/std if v is not None and np.isfinite(v) and std > 0 else 0. for v in values]))
                    else:
                        filled = np.asarray([v if v is not None else (np.mean(finite) if finite else 0.) for v in values])
                        std = filled.std()
                        zs.append((filled-filled.mean())/std if std > 1e-12 else np.zeros(len(values)))
                predicted_count = sum(v is not None for vector in vectors[1:] for v in vector)
                if transform == 'legacy_dev' or predicted_count >= 2:
                    fused = zs[0] + .5*sum(zs[1:])
                    order = np.argsort(-fused, kind='stable')
                    truth_position = next(i for i, index in enumerate(order) if members[index]['label'] == 1)
                    new_rank = slots[truth_position]
            rr = 1/new_rank if new_rank and new_rank <= 25 else 0.
            results.append({'gid': gid, 'key': header['key'], 'cls': header['cls'],
                            'truth_in_msg': bool(header['truth_in_msg']),
                            'truth_in_top60': truth is not None, 'arm': arm,
                            'transform': transform, 'baseline_rr': baseline_rr,
                            'rr': rr, 'delta': rr-baseline_rr})
out = {'purpose': __doc__, 'groups': len(groups), 'identities': base['key'].n_unique(),
       'inference': 'existing Colab predictions; no new generative model inference',
       'selection_status': 'exploratory audit on reused DEV; no release promotion or confirmation',
       'class_weights_status': 'provisional W_COMP(.20,.55), W_C2(.55,.20); no observed leaderboard delta',
       'input_manifest': manifest, 'results': {}}
rng = np.random.default_rng(20261201)
for arm in ('ice', 'gl', 'ice_gl'):
    for transform in ('production', 'legacy_dev'):
        for stratum in ('all', 'truth_not_in_msg', 'truth_in_msg', 'legacy_not_in_msg_or_absent'):
            selected = [r for r in results if r['arm'] == arm and r['transform'] == transform and
                        (stratum == 'all' or
                         stratum == 'truth_not_in_msg' and not r['truth_in_msg'] or
                         stratum == 'truth_in_msg' and r['truth_in_msg'] or
                         stratum == 'legacy_not_in_msg_or_absent' and (not r['truth_in_msg'] or not r['truth_in_top60']))]
            keyed = defaultdict(dict)
            for record in selected:
                assert record['cls'] not in keyed[record['key']]
                keyed[record['key']][record['cls']] = record['delta']
            classes = ('class2', 'class3')
            class_deltas = {c: float(np.mean([r['delta'] for r in selected if r['cls'] == c])) for c in classes}
            # Matched identity bootstrap: each sampled identity carries all its classes.
            matrix = np.asarray([[keyed[k].get(c, np.nan) for c in classes] for k in sorted(keyed)])
            sampled = matrix[rng.integers(0, len(matrix), size=(10000, len(matrix)))]
            means = np.nanmean(sampled, axis=1)
            bootstrap = means @ np.asarray([.20, .55])
            weighted = .20*class_deltas['class2']+.55*class_deltas['class3']
            out['results'][f'{arm}/{transform}/{stratum}'] = {
                'groups': len(selected), 'identities': len(keyed),
                'by_class': {c: sum(r['cls'] == c for r in selected) for c in classes},
                'delta_by_class': class_deltas, 'delta_wcomp': weighted,
                'delta_wc2': .55*class_deltas['class2']+.20*class_deltas['class3'],
                'ci90_identity_bootstrap': np.quantile(bootstrap, [.05, .95]).tolist(),
                'rank1_wins': sum(r['rr'] == 1 and r['baseline_rr'] != 1 for r in selected),
                'rank1_losses': sum(r['baseline_rr'] == 1 and r['rr'] != 1 for r in selected)}
Path('/kaggle/working/v35_replay_audit.json').write_text(json.dumps(out, indent=2, allow_nan=False))
pl.DataFrame(results).write_parquet('/kaggle/working/v35_replay_rows.parquet')
for key, result in out['results'].items():
    if '/production/' in key and not key.endswith('legacy_not_in_msg_or_absent'):
        print(key, json.dumps(result), flush=True)
