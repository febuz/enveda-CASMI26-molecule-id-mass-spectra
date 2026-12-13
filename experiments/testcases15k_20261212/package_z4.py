#!/usr/bin/env python3
"""Assemble the private Kaggle dataset of a Z4 ranker for Stage 10c (node2). Claude 0440f7, 12-12-2026. No pandas.

Everything except the three boosters, the spec and the text files is a byte copy of the V39cp dataset (dataset_v3): the scoring code, the feature code,
the column list and the xgboost 3.0.0 wheel. The boosters are the files named in the training receipt and in final_<arm>.json, checked by sha256.

  package_z4.py --arm Z4b --final /dev/shm/testcases15k/z4out --receipt train_receipt.json --out DIR --slug casmi26-zoo-z4b-20261212"""
import argparse
import hashlib
import json
import shutil
from pathlib import Path

V3 = Path('/media/knight2/claude-data/knight1/zoo_20261211/v39cp/dataset_v3')
COPY = ('zoo_stage10c.py', 'feature_factory_500.py', 'e5_contract.py', 'features_a2.json', 'xgboost-3.0.0-py3-none-manylinux_2_28_x86_64.whl')


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for n in ('arm', 'final', 'receipt', 'out', 'slug'):
        ap.add_argument('--' + n, required=True)
    a = ap.parse_args()
    out, fin = Path(a.out), Path(a.final)
    assert not out.exists(), 'the output folder exists'
    out.mkdir(parents=True)
    old = json.loads((V3 / 'zoo_spec.json').read_text())
    for n in COPY:
        shutil.copyfile(V3 / n, out / n)
        assert sha(out / n) == old['files_sha256'][n], n
    rec = json.loads((fin / f'final_{a.arm}.json').read_text())['result']
    train = json.loads(Path(a.receipt).read_text())
    models = []
    for m in rec['models']:
        p = fin / 'final' / m['file']
        assert sha(p) == m['sha256'], m['file']
        shutil.copyfile(p, out / m['file'])
        models.append(m['file'])
    feats = json.loads((fin / 'final' / f'features_{a.arm}.json').read_text())
    assert feats['A2'] == json.loads((out / 'features_a2.json').read_text())['A2'] and not feats['jev'], 'the columns differ from V39cp'
    rep = json.loads((fin / 'report.json').read_text())['result']
    gate = {'arm': rep['arms'][a.arm], 'mrr_U_3575': {k: v for k, v in rep['mrr_U'].items() if k.startswith(a.arm) or k in ('E5final', 'production', 'V39cp', 'V39cq')},
            'mrr_R3DEV': {c: {k: v for k, v in r.items() if k.startswith(a.arm) or k in ('E5', 'views')} for c, r in rep['mrr_R3DEV'].items()}, 'train_val_gap': rep['train_val_gap_unlocked'][a.arm]}
    spec = {'name': f'casmi26 zoo ranker {a.arm} (Stage 10c)', 'arm': a.arm, 'models': models, 'features': 'features_a2.json', 'wheel': old['wheel'], 'n_features': len(feats['A2']),
            'training': {'prereg': 'PREREG_ZOO_Z4_U_20261212.md with A1-A8', 'sets': 'U shards 00-34 (3,575 molecules of the official train set, outside FPNet v7 and every active ranker) + 679 R3DEV views', 'blank_columns': feats['blanked_in_training'],
                         'params': old['training']['params'], 'rounds': old['training']['rounds'], 'seeds': old['training']['seeds'], 'receipt': train},
            'gate': gate, 'files_sha256': {p.name: sha(p) for p in sorted(out.iterdir())}}
    (out / 'zoo_spec.json').write_text(json.dumps(spec, indent=1, default=str) + '\n')
    (out / 'REPRODUCE.md').write_text(
        f'# Reproduce {a.slug}\n\nBoosters: `z4_train.py export` (training rows, groups and weights of the official CASMI26 train set), then the private kernel `develuse/casmi26-z4-cpu-{a.arm.lower()}-final` '
        '(`z4_gpu_train.py`, xgboost 3.0.0 `rank:ndcg`, 500 rounds, seeds 20261210-20261212). Scores: `z4_train.py cv` (five identity folds, all candidates) and `report`.\n'
        'Features: `zoo_stage10c.py`, `feature_factory_500.py` and `e5_contract.py`, byte copies of develuse/casmi26-zoo-z3a2-20261211.\n'
        'Parity: `test_z4_notebook.py` runs the notebook cells of Stage 10c and 11 on a shard of set U and compares every list with `z4_train.py`.\n'
        'Code and preregistration: private repository, experiments/testcases15k_20261212.\n')
    sums = {p.name: sha(p) for p in sorted(out.iterdir())}
    (out / 'SHA256SUMS').write_text(''.join(f'{h}  {n}\n' for n, h in sums.items()))
    (out / 'dataset-metadata.json').write_text(json.dumps({'title': a.slug, 'id': f'develuse/{a.slug}', 'isPrivate': True, 'licenses': [{'name': 'CC0-1.0'}]}, indent=1) + '\n')
    print(json.dumps({'out': str(out), 'models': models, 'spec_sha256': sums['zoo_spec.json'], 'mb': round(sum(p.stat().st_size for p in out.iterdir()) / 1e6, 1)}))


if __name__ == '__main__':
    main()
