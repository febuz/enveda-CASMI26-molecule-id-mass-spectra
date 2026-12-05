"""Remote research-only alias/split diagnostic; never imports authors' code."""
import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
from pathlib import Path
import random
import sys
import time
import zipfile

import polars as pl
from rdkit import rdBase

# Standalone new diagnostic: no production function/class/method is changed.
parser = argparse.ArgumentParser()
parser.add_argument('--data', type=Path, required=True)
parser.add_argument('--out', type=Path, required=True)
args = parser.parse_args()
assert str(args.data).startswith('/mnt/') and str(args.out).startswith('/mnt/'), 'Remote only'
assert rdBase.rdkitVersion == '2026.03.3'
assert importlib.util.find_spec('pandas') is None, 'Use isolated environment without pandas'
started = time.monotonic()
args.out.mkdir(parents=True, exist_ok=True)
source_path = args.data / 'normalized_metacyc_research_only.parquet'
source_raw = source_path.read_bytes()
frame = pl.read_parquet(source_path).filter(pl.col('status') == 'valid')
assert frame.height == 9839 and frame['metric_key'].n_unique() == 9005
assert frame['full_inchikey'].null_count() == 0
archive = args.data / 'MetaCyc.zip'
with archive.open('rb') as stream:
    archive_hash = hashlib.file_digest(stream, 'sha256').hexdigest()
assert archive_hash == '3ebdb2cb018f5eac53b03a741cd3f75cb0f91b01233538abbb5574b26b0e1de8'
with zipfile.ZipFile(archive) as z:
    links_raw = z.read('MetaCyc/data/datasets/compound-to-pathway/metacyc.json')
    links = json.loads(links_raw)
    code_sources = {}
    for member in ['dataset.py', 'base_model.py', 'mlp_predictor.py']:
        raw = z.read('MetaCyc/pathway_predictor/' + member)
        code_sources[member] = {'sha256': hashlib.sha256(raw).hexdigest()}
        lines = raw.decode().splitlines()
        tokens = ['compounds_in_pathway =', 'compound_features.loc[compounds_in_pathway].sum()',
                  'unique_atom_colors = sorted(set(', 'max_compound_feature_values = compound_features.max()',
                  'ms.StratifiedShuffleSplit(', 'random_state=np.random.RandomState()).split(self.labels, self.labels)',
                  'left_features[left_indexes]', 'bond_stereo=True, atom_stereo=True',
                  "feature_type='compound'", "feature_type='pathway'"]
        code_sources[member]['evidence_lines'] = {token: [i + 1 for i, line in enumerate(lines) if token in line]
                                                        for token in tokens if any(token in line for line in lines)}
assert hashlib.sha256(links_raw).hexdigest() == 'b9cf6fd3d879f2152d23ce14e92274a045e56eda1cb27fa52789387af86b4d1f'
by_key = defaultdict(list)
source_fold_sets = defaultdict(set)
rows = []
for row in frame.iter_rows(named=True):
    key, sid = row['metric_key'], row['source_id']
    fold = int(hashlib.sha256(('M4-20261201:' + key).encode()).hexdigest(), 16) % 5
    source_fold = int(hashlib.sha256(('M4-20261201:' + sid).encode()).hexdigest(), 16) % 5
    annotation = tuple(sorted(set(links[sid])))
    by_key[key].append((sid, row['full_inchikey'], annotation, fold))
    source_fold_sets[key].add(source_fold)
    rows.append({'source_id': sid, 'full_inchikey': row['full_inchikey'], 'metric_key': key,
                 'fold': fold, 'pathways': list(annotation), 'evidence_type': 'curated_compound_pathway_annotation'})
identities = sorted(by_key)
identity_annotations = {key: tuple(sorted({p for _, _, ann, _ in by_key[key] for p in ann})) for key in identities}
identity_folds = {key: by_key[key][0][3] for key in identities}
ambiguous = sum(len({ann for _, _, ann, _ in records}) > 1 for records in by_key.values())
full_support = Counter(p for key in identities for p in identity_annotations[key])
fold_results, supports = [], []
for fold in range(5):
    excluded = {key for key in identities if identity_folds[key] == fold}
    training = set(identities) - excluded
    support = Counter(p for key in training for p in identity_annotations[key])
    contaminated = len(training & excluded)
    assert contaminated == 0
    test_edges = sum(len(identity_annotations[key]) for key in excluded)
    unsupported = sum(support[p] == 0 for key in excluded for p in identity_annotations[key])
    for pathway, count in sorted(full_support.items()):
        supports.append({'fold': fold, 'pathway_id': pathway, 'train_identity_support': support[pathway],
                         'all_identity_support': count, 'heldout_contribution_removed': count - support[pathway]})
    fold_results.append({'fold': fold, 'train_identities': len(training), 'excluded_identities': len(excluded),
                         'excluded_identities_in_training': contaminated, 'heldout_identity_pathway_edges': test_edges,
                         'heldout_edges_without_training_support': unsupported,
                         'pathways_losing_all_support': sum(support[p] == 0 for p in full_support)})
permuted = list(identities)
random.Random(20261201).shuffle(permuted)
shuffled_annotations = {key: identity_annotations[donor] for key, donor in zip(identities, permuted)}
shuffled_support = Counter(p for key in identities for p in shuffled_annotations[key])
changed = sum(shuffled_annotations[key] != identity_annotations[key] for key in identities)
assert shuffled_support == full_support and changed > 0
assert sorted(map(len, shuffled_annotations.values())) == sorted(map(len, identity_annotations.values()))
pl.DataFrame(rows).write_parquet(args.out / 'typed_identity_pathway_annotations_research_only.parquet')
pl.DataFrame(supports).write_parquet(args.out / 'fold_training_pathway_support_research_only.parquet')
outputs = {p.name: {'sha256': hashlib.sha256(p.read_bytes()).hexdigest(), 'bytes': p.stat().st_size}
           for p in sorted(args.out.glob('*.parquet'))}
report = {'utc': datetime.now(timezone.utc).isoformat(), 'status': 'PASS_DIAGNOSTIC_ONLY',
          'rdkit': rdBase.rdkitVersion, 'polars': pl.__version__, 'pandas_available': False,
          'pandas_imported': 'pandas' in sys.modules,
          'script_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
          'archive_sha256': archive_hash, 'normalized_input_sha256': hashlib.sha256(source_raw).hexdigest(),
          'compound_pathway_sha256': hashlib.sha256(links_raw).hexdigest(),
          'source_rows': frame.height, 'metric_identities': len(identities),
          'multi_source_metric_groups': sum(len(v) > 1 for v in by_key.values()),
          'source_id_fold_control': {'metric_identities_crossing_folds': sum(len(v) > 1 for v in source_fold_sets.values()),
                                     'definition': 'SHA256 source ID folds; not a reproduction of author pair CV'},
          'metric_groups_with_different_source_annotation_sets': ambiguous,
          'metric_groups_with_multiple_full_keys': sum(len({v[1] for v in values}) > 1 for values in by_key.values()),
          'identity_pathway_edges': sum(map(len, identity_annotations.values())), 'pathways': len(full_support),
          'grouped_folds': fold_results,
          'permutation_control': {'seed': 20261201, 'changed_annotation_sets': changed,
                                  'pathway_global_support_preserved': shuffled_support == full_support,
                                  'identity_degree_distribution_preserved': True},
          'authors_source': code_sources, 'outputs_remote_only': outputs,
          'authors_code_executed': False, 'model_fit': False, 'casmi_labels_read': False,
          'competition_redistribution_allowed': False, 'kaggle_tested': False, 'colab_tested': False,
          'runtime_seconds': time.monotonic() - started,
          'limitations': ['No MRR or candidate coverage measured', 'Alias annotation disagreements may reflect stereo-specific biology or annotation incompleteness',
                         'Union annotations are audit-only and not asserted biological equivalence',
                         'Train-only pathway support is not a discriminative query-candidate feature by itself',
                         'Author compound-pathway pair CV estimates a different task; no numerical reproduction',
                         'CASMI spectrum/library exclusions still require an explicit grouped OOF cohort manifest',
                         'Underlying rights remain unresolved; all derived annotations remain research-only']}
(args.out / 'report.json').write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps(report, indent=2))
