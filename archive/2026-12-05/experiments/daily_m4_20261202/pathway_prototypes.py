"""Remote-only preregistered M4-P1 feasibility diagnostic; not CASMI inference."""
import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
from pathlib import Path
import time
import zipfile

import numpy as np
import polars as pl
from rdkit import Chem, rdBase, DataStructs
from rdkit.Chem import rdFingerprintGenerator


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def endpoint(scores, truth):
    # Stable descending sort: column order is lexical pathway ID.
    order = np.argsort(-scores, axis=1, kind='stable')
    hits = np.take_along_axis(truth, order, axis=1)
    recall = hits[:, :10].sum(axis=1) / truth.sum(axis=1)
    rr = 1.0 / (np.argmax(hits, axis=1) + 1)
    return recall, rr, hits[:, 0].astype(float), order[:, :10]


def summary(values):
    return {name: float(np.mean(value)) for name, value in
            zip(['pathway_recall_at_10', 'pathway_first_relevant_rr', 'pathway_top1'], values[:3])}


def run():
    parser = argparse.ArgumentParser()
    parser.add_argument('--data', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    assert str(args.data).startswith('/mnt/') and str(args.out).startswith('/mnt/'), 'Remote only'
    assert rdBase.rdkitVersion == '2026.03.3'
    assert importlib.util.find_spec('pandas') is None
    t0 = time.monotonic()
    args.out.mkdir(parents=True, exist_ok=True)
    source = args.data / 'normalized_metacyc_research_only.parquet'
    assert sha(source) == 'b5f54a3b4bde304fa86305a037683b48076170200c8e6be6cfe2e2bc8ef2d8f2'
    archive = args.data / 'MetaCyc.zip'
    assert sha(archive) == '3ebdb2cb018f5eac53b03a741cd3f75cb0f91b01233538abbb5574b26b0e1de8'
    with zipfile.ZipFile(archive) as z:
        raw = z.read('MetaCyc/data/datasets/compound-to-pathway/metacyc.json')
    assert hashlib.sha256(raw).hexdigest() == 'b9cf6fd3d879f2152d23ce14e92274a045e56eda1cb27fa52789387af86b4d1f'
    links = json.loads(raw)
    valid = pl.read_parquet(source).filter(pl.col('status') == 'valid')
    frame = valid.filter(pl.len().over('metric_key') == 1).sort('metric_key')
    assert valid.height == 9839 and frame.height == 8402
    rows = frame.to_dicts()
    keys = [r['metric_key'] for r in rows]
    annotations = [sorted(set(links[r['source_id']])) for r in rows]
    assert all(annotations)
    pathways = sorted({p for ann in annotations for p in ann})
    lookup = {p: i for i, p in enumerate(pathways)}
    n, m = len(rows), len(pathways)
    y = np.zeros((n, m), dtype=np.float32)
    x = np.zeros((n, 1024), dtype=np.float32)
    generator = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=1024, includeChirality=False)
    for i, (row, ann) in enumerate(zip(rows, annotations)):
        mol = Chem.MolFromSmiles(row['smiles'])
        assert mol is not None
        fp = generator.GetFingerprint(mol)
        DataStructs.ConvertToNumpyArray(fp, x[i])
        y[i, [lookup[p] for p in ann]] = 1
    folds = np.array([int(hashlib.sha256(('M4-20261202:' + k).encode()).hexdigest(), 16) % 5 for k in keys])
    arms = ['centroid', 'permuted_centroid', 'nearest_neighbour', 'frequency']
    all_values = {arm: np.zeros((n, 3)) for arm in arms}
    per_identity = []
    fold_reports = []
    overlap_counts = []
    for fold in range(5):
        train = np.flatnonzero(folds != fold)
        test = np.flatnonzero(folds == fold)
        assert not set(keys[i] for i in train) & set(keys[i] for i in test)
        xt, yt, truth = x[train], y[train], y[test].astype(bool)
        mask = xt.sum(axis=0) > 0
        xt = xt * mask
        query = x[test] * mask
        rng = np.random.default_rng(20261202 + fold)
        permutation = np.arange(len(train))
        degree = yt.sum(axis=1).astype(int)
        for d in np.unique(degree):
            idx = np.flatnonzero(degree == d)
            permutation[idx] = rng.permutation(idx)
        yp = yt[permutation]
        assert np.array_equal(yp.sum(axis=0), yt.sum(axis=0))
        assert np.array_equal(yp.sum(axis=1), yt.sum(axis=1))
        report = {'fold': fold, 'train': len(train), 'test': len(test), 'excluded_overlap': 0,
                  'observed_training_bits': int(mask.sum()), 'unsupported_truth_edges': int(truth[:, yt.sum(axis=0) == 0].sum()),
                  'permuted_rows_changed': int(np.any(yp != yt, axis=1).sum()), 'degree_and_support_preserved': True}
        tops = {}
        for arm, labels in [('centroid', yt), ('permuted_centroid', yp)]:
            prototype = labels.T @ xt
            norm = np.linalg.norm(prototype, axis=1)
            prototype /= np.where(norm > 0, norm, 1)[:, None]
            # Query norm is constant across pathways and does not change order.
            score = query @ prototype.T
            values = endpoint(score, truth)
            all_values[arm][test] = np.stack(values[:3], axis=1)
            report[arm] = summary(values)
            tops[arm] = values[3]
        common = query @ xt.T
        union = query.sum(axis=1)[:, None] + xt.sum(axis=1)[None, :] - common
        similarity = common / np.maximum(union, 1)
        neighbours = np.argmax(similarity, axis=1)  # Training identities sorted by metric key.
        freq = yt.sum(axis=0)
        frequency_scores = np.broadcast_to(freq, (len(test), m))
        nn_scores = yt[neighbours] * (len(train) + 1) + freq[None, :]
        for arm, score in [('nearest_neighbour', nn_scores), ('frequency', frequency_scores)]:
            values = endpoint(score, truth)
            all_values[arm][test] = np.stack(values[:3], axis=1)
            report[arm] = summary(values)
            tops[arm] = values[3]
        overlap_counts.extend(len(set(a) & set(b)) / 10 for a, b in zip(tops['centroid'], tops['nearest_neighbour']))
        fold_reports.append(report)
        for i in test:
            record = {'source_id': rows[i]['source_id'], 'full_inchikey': rows[i]['full_inchikey'],
                      'metric_key': keys[i], 'fold': fold, 'annotation_count': len(annotations[i])}
            for arm in arms:
                for j, name in enumerate(['recall10', 'first_rr', 'top1']):
                    record[arm + '_' + name] = float(all_values[arm][i, j])
            per_identity.append(record)
        print(json.dumps({'fold': fold, 'seconds': time.monotonic() - t0}), flush=True)
    differences = {}
    for arm in ['nearest_neighbour', 'permuted_centroid', 'frequency']:
        diff = all_values['centroid'][:, 0] - all_values[arm][:, 0]
        rng = np.random.default_rng(20261202)
        boot = [float(diff[rng.integers(0, n, size=n)].mean()) for _ in range(1000)]
        differences[arm] = {'mean': float(diff.mean()), 'ci90': np.quantile(boot, [.05, .95]).tolist()}
    gate = (all(differences[a]['mean'] >= .01 for a in ['nearest_neighbour', 'permuted_centroid']) and
            all(f['centroid']['pathway_recall_at_10'] > f['permuted_centroid']['pathway_recall_at_10'] for f in fold_reports))
    remote = args.out / 'per_identity_research_only.parquet'
    pl.DataFrame(per_identity).sort('metric_key').write_parquet(remote)
    result = {'utc': datetime.now(timezone.utc).isoformat(), 'status': 'COMPLETE_DIAGNOSTIC', 'further_study_gate_passed': gate,
              'code_sha256': sha(__file__), 'normalized_sha256': sha(source), 'archive_sha256': sha(archive),
              'rdkit': rdBase.rdkitVersion, 'numpy': np.__version__, 'polars': pl.__version__, 'pandas_available': False,
              'identities': n, 'pathways': m, 'excluded_multisource_metric_groups': 603,
              'folds': fold_reports, 'arms': {a: summary(tuple(all_values[a][:, j] for j in range(3))) for a in arms},
              'paired_centroid_recall10_differences': differences, 'mean_top10_overlap_with_nn': float(np.mean(overlap_counts)),
              'runtime_seconds': time.monotonic() - t0, 'remote_output': {'path': str(remote), 'bytes': remote.stat().st_size, 'sha256': sha(remote)},
              'casmi_labels_read': False, 'authors_code_executed': False, 'kaggle_tested': False, 'colab_tested': False,
              'competition_redistribution_allowed': False, 'production_ready': False,
              'limitations': ['Structure-to-pathway prerequisite only, no MS/MS or molecule ranking measured',
                              'No reproduction of author MLP, atom vocabulary or MCC', 'Singleton-only cohort differs from all MetaCyc and CASMI identities',
                              'Query structure observed; no spectrum-to-pathway bridge learned', 'Fingerprint similarity may explain pathway prediction; no causal interpretation',
                              'Underlying rights/applicability unresolved; research-only is not legal clearance', 'No holdout/promotion or full-stack canonical-alias certification']}
    (args.out / 'report.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    run()
