"""Hash legacy V7 assets and diagnose exclusions; never deserialize weights."""
import argparse
import hashlib
import json
from pathlib import Path

import polars as pl


def phase3_attach_audit():
    parser = argparse.ArgumentParser()
    parser.add_argument('--input-root', type=Path, required=True)
    parser.add_argument('--freeze-dir', type=Path, required=True)
    args = parser.parse_args()
    configs = sorted(args.input_root.rglob('fpnet_config.json'))
    assets = []
    held = pl.concat([pl.read_parquet(args.freeze_dir / f'{c}_labels.parquet') for c in ('dev', 'confirm')])
    aliases = pl.read_parquet(args.freeze_dir / 'training_exclusions.parquet').filter(
        pl.col('metric_key').is_in(held['metric_key']))
    for config in configs:
        files = sorted({config, *config.parent.rglob('*.pt'), *config.parent.rglob('*excluded*.json')})
        hashes = {}
        for path in files:
            with path.open('rb') as stream:
                hashes[str(path.relative_to(config.parent))] = hashlib.file_digest(stream, 'sha256').hexdigest()
        exclusions = sorted(config.parent.rglob('*excluded*.json'))
        excluded = set()
        readable = True
        for path in exclusions:
            value = json.loads(path.read_text())
            if not isinstance(value, list) or not all(isinstance(k, str) for k in value):
                readable = False
                continue
            excluded.update(value)
        not_proven = None
        if exclusions and readable:
            not_proven = sum(not set(group['inchikey14']).issubset(excluded)
                             for _, group in aliases.group_by('metric_key'))
        assets.append({'config_path': str(config), 'files_sha256': hashes,
                       'heldout_identities': held.height,
                       'heldout_identities_not_proven_excluded_by_legacy_raw_lists': not_proven,
                       'exclusion_scope': 'raw aliases in the competition corpus only; all upstream model provenance remains separate',
                       'allowed_for_confirmatory_comparison': False, 'weights_loaded': False})
    report = {'status': 'legacy_hash_and_exclusion_diagnostic_only', 'assets': assets,
              'new_checkpoint_created': False, 'model_loaded': False, 'quality_scores': False,
              'baseline_decision': 'new_fold_retrained_V26e_recipe_control_required; legacy_output_operational_only'}
    (args.freeze_dir / 'legacy_model_audit.json').write_text(json.dumps(report, indent=2))
    print(json.dumps({'legacy_assets_hashed': len(assets), 'legacy_confirmatory_approval': False}), flush=True)


if __name__ == '__main__':
    phase3_attach_audit()
