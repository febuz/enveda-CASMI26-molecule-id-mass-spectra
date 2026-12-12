#!/usr/bin/env python3
"""Assemble the private Kaggle dataset develuse/casmi26-zoo-z3a2-20261211 for V39cp Stage 10c (node2). No pandas.

Contents: zoo_stage10c.py, feature_factory_500.py, e5_contract.py (code, sha256-pinned), features_a2.json (524 names in the
training order), the boosters of arm A2 (final refit, 3 seeds, xgboost 3.0.0 JSON), the xgboost 3.0.0 CUDA wheel (PyPI),
zoo_spec.json (file hashes, training provenance, gate numbers), SHA256SUMS, REPRODUCE.md, dataset-metadata.json (private).
"""
import argparse, hashlib, json, shutil
from pathlib import Path

Z = Path('/media/knight2/claude-data/knight1/zoo_20261211')
CODE = Path('/media/knight2/claude-data/knight1/cat27_v2_20261210/code/feature_factory_500.py')
WHEEL = Z / 'v39cp/wheel/xgboost-3.0.0-py3-none-manylinux_2_28_x86_64.whl'
SEEDS = (20261210, 20261211, 20261212)


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--run', type=Path, default=Z / 'z3_prodpool'); ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--stage-code', type=Path, required=True); ap.add_argument('--arm', default='A2')
    a = ap.parse_args()
    if a.out.exists():
        shutil.rmtree(a.out)
    a.out.mkdir(parents=True)
    feats = json.loads((a.run / 'features.json').read_text())
    (a.out / 'features_a2.json').write_text(json.dumps({'A2': feats['arms'][a.arm], 'b0': feats['b0'], 'b1': feats['b1']}, indent=0) + '\n')
    assert feats['arms'][a.arm] == feats['b0'] + feats['b1'], 'A2 must be b0 + b1 in this order'
    models = []
    for s in SEEDS:
        src = a.run / 'models' / a.arm / f'final_seed{s}.json'
        dst = a.out / f'{a.arm}_final_seed{s}.json'; shutil.copyfile(src, dst); models.append(dst.name)
    shutil.copyfile(a.stage_code, a.out / 'zoo_stage10c.py')
    shutil.copyfile(CODE, a.out / 'feature_factory_500.py')
    shutil.copyfile(Z / 'lineage/e5_contract.py', a.out / 'e5_contract.py')
    shutil.copyfile(WHEEL, a.out / WHEEL.name)
    rp = a.run / 'zoo_results.json'
    res = json.loads(rp.read_text()) if rp.exists() else {}   # the gate is read once, after the run; packaging may precede it
    prep = json.loads((Z / 'inputs_prodpool/preparation.json').read_text()) if (Z / 'inputs_prodpool/preparation.json').exists() else {}
    files = sorted(p.name for p in a.out.iterdir() if p.is_file())
    spec = {'name': 'casmi26 zoo reranker Z3 arm A2 (Stage 10c of V39cp)', 'arm': a.arm, 'models': models, 'features': 'features_a2.json',
            'wheel': WHEEL.name, 'n_features': len(feats['arms'][a.arm]),
            'training': {'run': str(a.run), 'tag': res.get('tag', 'Z3'), 'code_sha256': res.get('code_sha256') or sha(Z / 'zoo_ranker_h2.py'), 'prereg': res.get('prereg', 'PREREG_ZOO_20261211.md'),
                         'addendum': 'PREREG_ZOO_Z3_ADDENDUM.md sha16 cf6117e4', 'params': res.get('params'), 'rounds': res.get('rounds'),
                         'seeds': res.get('seeds'), 'window': res.get('window'), 'device': res.get('device'), 'inputs_r3dev': res.get('inputs_r3dev'),
                         'cats_r3dev': res.get('cats_r3dev'), 'n_b0': res.get('n_b0'), 'n_b1': res.get('n_b1'),
                         'leak_screen_dropped': res.get('leak_screen_dropped'), 'name_drop_regex': res.get('name_drop_regex'),
                         'frame_preparation_outputs_sha256': prep.get('outputs_sha256')},
            'gate': ({k: res.get(k) for k in ('decision', 'train_val_gap', 'table', 'inputs_sha256', 'seconds') if k in res} if res else 'pending: zoo_results.json not yet written at packaging time; the submission decision waits for it'),
            'files_sha256': {n: sha(a.out / n) for n in files}}
    (a.out / 'zoo_spec.json').write_text(json.dumps(spec, indent=1, default=str) + '\n')
    (a.out / 'REPRODUCE.md').write_text(
        '# Reproduce casmi26-zoo-z3a2-20261211\n\n'
        'Boosters: `zoo_ranker_h2.py --code <cat27_v2 code> --out z3_prodpool --window 0 --arms A2,A4 --device cpu --nthread 32 --workers 32 '
        '--tag Z3 --inputs inputs_prodpool --cats cats_prodpool/cand_categories_r3dev_prodpool.parquet` (node2, 11-12-2026), final refit on all 750 '
        'R3DEV views, seeds 20261210-20261212, xgboost 3.0.0 `rank:ndcg`, 500 rounds; parameters and hashes in zoo_spec.json.\n'
        'Frame: `prepare_e5_prodpool.py` (R3 harness panels of the official CASMI26 train parquet, PubChem stage-2 cap 1500, CSI prior over every '
        'eligible SMILES) then `prepare_inputs_prodpool.py` (fold-safe identity folds cv5, labels kept apart).\n'
        'Inference: `zoo_stage10c.py` (this dataset) = the training feature path; offline parity on node2: 20 R3DEV views, identical matrices and '
        'predictions (max abs 0); chunk invariance exact; CUDA vs CPU max abs 1.4e-6.\n'
        'Code lives in the private repository (experiments/zoo_20261211); preregistration PREREG_ZOO_20261211.md + PREREG_ZOO_Z3_ADDENDUM.md.\n')
    sums = {n: sha(a.out / n) for n in sorted(p.name for p in a.out.iterdir() if p.is_file())}
    (a.out / 'SHA256SUMS').write_text(''.join(f'{h}  {n}\n' for n, h in sums.items()))
    (a.out / 'dataset-metadata.json').write_text(json.dumps({'title': 'casmi26-zoo-z3a2-20261211', 'id': 'develuse/casmi26-zoo-z3a2-20261211',
                                                            'isPrivate': True, 'licenses': [{'name': 'CC0-1.0'}]}, indent=1) + '\n')
    print(json.dumps({'out': str(a.out), 'files': len(sums) + 1, 'models': models, 'spec_sha256': sums['zoo_spec.json'],
                      'size_mb': round(sum((a.out / n).stat().st_size for n in sums) / 1e6, 1)}))


if __name__ == '__main__':
    main()
