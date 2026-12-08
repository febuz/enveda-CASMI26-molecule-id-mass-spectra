"""Research-only held-out pathway-support exposure audit; run on node2."""
import hashlib
import importlib.util
import json
import statistics
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

import polars as pl
from rdkit import rdBase

ROOT = Path('/mnt/pmem1/casmi26/research_ext/metacyc_20261201/m4_split_diagnostic_20261201')
FILES = {
    'annotations': ('typed_identity_pathway_annotations_research_only.parquet', '7a4e751331531ce45d9b821471cd060af1176ffd2c438e1ef522292650600077'),
    'support': ('fold_training_pathway_support_research_only.parquet', '47e20900c28b0e00fb30870d9b94cf8a7d62a612fc602ad0f529af47cdfe2285'),
}

def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()

def main():
    start = time.monotonic()
    assert rdBase.rdkitVersion == '2026.03.3'
    assert importlib.util.find_spec('pandas') is None and 'pandas' not in sys.modules
    for path, digest in FILES.values():
        assert sha(ROOT / path) == digest, path
    a = pl.read_parquet(ROOT / FILES['annotations'][0])
    supports = pl.read_parquet(ROOT / FILES['support'][0])
    assert a.height == 9839 and a['metric_key'].n_unique() == 9005
    assert a['full_inchikey'].null_count() == 0
    assert set(a['evidence_type'].unique().to_list()) == {'curated_compound_pathway_annotation'}
    annotations = defaultdict(set)
    folds = {}
    for row in a.iter_rows(named=True):
        key, fold = row['metric_key'], row['fold']
        assert key and fold in range(5) and folds.setdefault(key, fold) == fold
        annotations[key].update(row['pathways'])
    full = Counter(p for paths in annotations.values() for p in paths)
    edge_total = sum(map(len, annotations.values()))
    assert edge_total == 126256
    assert supports.height == len(full) * 5
    pinned = {(r['fold'], r['pathway_id']): (r['all_identity_support'], r['train_identity_support'], r['heldout_contribution_removed']) for r in supports.iter_rows(named=True)}
    assert len(pinned) == supports.height
    report = []
    for fold in range(5):
        heldout = {k for k, f in folds.items() if f == fold}
        train = set(folds) - heldout
        assert not train.intersection(heldout)
        held = Counter(p for k in heldout for p in annotations[k])
        training = Counter(p for k in train for p in annotations[k])
        assert all(pinned[(fold, p)] == (total, training[p], held[p]) and total == training[p] + held[p] for p, total in full.items())
        fractions = [held[p] / full[p] for k in heldout for p in annotations[k]]
        own = sum(full[p] >= 1 and held[p] >= 1 for k in heldout for p in annotations[k])
        singleton = sum(full[p] == 1 for k in heldout for p in annotations[k])
        unsupported = sum(training[p] == 0 for k in heldout for p in annotations[k])
        assert own == len(fractions) and len(fractions) == sum(held.values())
        report.append({'fold': fold, 'train_identities': len(train), 'heldout_identities': len(heldout),
            'heldout_identities_without_pathways': sum(not annotations[k] for k in heldout),
            'heldout_edges': len(fractions), 'edges_with_own_global_contribution': own,
            'edges_global_support_one': singleton, 'edges_without_train_support': unsupported,
            'pathways_with_heldout_contribution': len(held),
            'heldout_share_of_global_support_edge_weighted_mean': statistics.fmean(fractions) if fractions else None,
            'heldout_share_of_global_support_edge_weighted_median': statistics.median(fractions) if fractions else None})
    assert sum(r['heldout_edges'] for r in report) == edge_total
    assert 'pandas' not in sys.modules
    print(json.dumps({'status': 'PASS_DIAGNOSTIC_ONLY', 'scope': 'previously frozen grouped identity split; membership support proxy, not author CV or CASMI MRR',
        'input_sha256': {k: v[1] for k, v in FILES.items()}, 'script_sha256': sha(Path(__file__)),
        'rdkit': rdBase.rdkitVersion, 'polars': pl.__version__, 'pandas_available': False,
        'identity_count': len(folds), 'unique_identity_pathway_edges': edge_total, 'pathways': len(full),
        'folds': report, 'author_code_executed': False, 'casmi_labels_read': False, 'model_fit': False,
        'redistribution_cleared': False, 'runtime_seconds': time.monotonic()-start}, indent=2, sort_keys=True))

if __name__ == '__main__':
    main()
