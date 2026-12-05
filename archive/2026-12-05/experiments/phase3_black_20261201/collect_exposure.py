"""Conservative metadata inventory; never read spectra or prediction scores."""
import argparse
import hashlib
import json
from pathlib import Path
import re

KEY = re.compile(r'(?<![A-Z])([A-Z]{14})(?=-|[^A-Z]|$)')
TOKENS = ('manifest', 'groups', 'holdout', 'heldout', 'exclude', 'identities', 'keys')


def phase3_collect_exposure():
    parser = argparse.ArgumentParser()
    parser.add_argument('--root', action='append', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--parquet', action='store_true')
    args = parser.parse_args()
    keys, legacy_training, legacy_catalogue, sources, errors = set(), set(), set(), [], []
    for root in args.root:
        for path in sorted(root.rglob('*')):
            if not path.is_file() or '.git' in path.parts or path.is_relative_to(args.out):
                continue
            if 'phase3_black_20261201' in path.parts or path.name in ('exposed_keys.json', 'exposure_inventory.json'):
                continue
            suffix = path.suffix.lower()
            if suffix not in ('.json', '.jsonl', '.csv', '.parquet'):
                continue
            if suffix == '.parquet' and (not args.parquet or not any(t in path.name.lower() for t in TOKENS)):
                continue
            if path.stat().st_size > 32 * 1024 * 1024:
                continue
            try:
                if suffix == '.parquet':
                    import polars as pl
                    schema = pl.read_parquet_schema(path)
                    columns = [c for c in ('key', 'metric_key', 'inchikey14', 'source_key') if c in schema]
                    if not columns:
                        continue
                    text = '\n'.join(str(v) for row in pl.read_parquet(path, columns=columns).iter_rows() for v in row)
                else:
                    text = path.read_text()
                found = set(KEY.findall(text))
                if found:
                    role = 'conservative_prior_evaluation_or_unspecified_metadata'
                    if path.name in ('t1v3_train_keys.json', 't1v3_folds.json'):
                        legacy_training.update(found)
                        role = 'legacy_training_corpus_requires_new_model_exclusion_not_query_exposure'
                    elif any(token in path.name.lower() for token in ('popularity', 'catalogue', 'catalog')):
                        legacy_catalogue.update(found)
                        role = 'legacy_catalogue_membership_not_query_exposure'
                    else:
                        keys.update(found)
                    with path.open('rb') as stream:
                        digest = hashlib.file_digest(stream, 'sha256').hexdigest()
                    sources.append({'path': str(path), 'sha256': digest, 'keys': len(found), 'role': role})
            except Exception as exc:
                errors.append({'path': str(path), 'error': type(exc).__name__})
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / 'exposed_keys.json').write_text(json.dumps(sorted(keys)))
    (args.out / 'legacy_training_keys.json').write_text(json.dumps(sorted(legacy_training)))
    (args.out / 'legacy_catalogue_keys.json').write_text(json.dumps(sorted(legacy_catalogue)))
    report = {'scope': 'conservative keys found in declared small metadata files; not universal training-exposure proof',
              'roots': [str(p) for p in args.root], 'keys': len(keys), 'files': sources,
              'legacy_training_keys': len(legacy_training), 'legacy_catalogue_keys': len(legacy_catalogue),
              'errors': errors, 'spectra_read': False, 'model_loaded': False}
    (args.out / 'exposure_inventory.json').write_text(json.dumps(report, indent=2))
    print(json.dumps({'keys': len(keys), 'source_files': len(sources), 'errors': len(errors)}))


if __name__ == '__main__':
    phase3_collect_exposure()
