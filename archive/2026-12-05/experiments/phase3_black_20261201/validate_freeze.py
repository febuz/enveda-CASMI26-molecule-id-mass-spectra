"""Remote CPU assertions for canonicalization and a completed metadata freeze."""
import argparse
import json
from pathlib import Path

import polars as pl
from freeze_cohort import phase3_metric_record


def phase3_validate_freeze():
    parser = argparse.ArgumentParser()
    parser.add_argument('--freeze-dir', type=Path)
    args = parser.parse_args()
    checks = {}
    a = phase3_metric_record('C[C@H](O)C(=O)O')
    b = phase3_metric_record('C[C@@H](O)C(=O)O')
    checks['stereo_alias_same_metric_identity'] = a['metric_key'] == b['metric_key']
    checks['tautomer_alias_same_metric_identity'] = (phase3_metric_record('CC(=O)C')['metric_key']
                                                   == phase3_metric_record('C=C(O)C')['metric_key'])
    checks['acyclic_topologies_not_all_one_family'] = (phase3_metric_record('CCC')['family_key']
                                                     != phase3_metric_record('CCCC')['family_key'])
    checks['ring_scaffold_shared_across_substituents'] = (phase3_metric_record('Oc1ccccc1')['family_key']
                                                        == phase3_metric_record('Nc1ccccc1')['family_key'])
    checks['invalid_smiles_rejected'] = phase3_metric_record('not a molecule') is None
    checks['metal_not_in_supported_generator_chemistry'] = not phase3_metric_record('[Na+]')['supported']
    if args.freeze_dir:
        root = args.freeze_dir
        train = pl.read_parquet(root / 'allowed_training_rows.parquet')
        excluded = pl.read_parquet(root / 'training_exclusions.parquet')
        dev = pl.read_parquet(root / 'dev_labels.parquet')
        confirm = pl.read_parquet(root / 'confirm_labels.parquet')
        held = pl.concat([dev, confirm])
        held_families = set(held.filter(pl.col('stratum') == 'scaffold_disjoint')['family_key'])
        checks['exact_cohort_sizes'] = dev.height == 500 and confirm.height == 300
        checks['dev_confirm_identity_disjoint'] = not set(dev['metric_key']) & set(confirm['metric_key'])
        checks['train_test_identity_disjoint'] = not set(train['metric_key']) & set(held['metric_key'])
        checks['all_aliases_removed_from_training'] = not set(train['metric_key']) & set(excluded['metric_key'])
        checks['whole_held_families_removed_from_training'] = not set(train['family_key']) & held_families
        checks['catalogue_masked_families_still_in_training'] = set(
            held.filter(pl.col('stratum') == 'catalogue_masked')['family_key']).issubset(set(train['family_key']))
        structures = pl.read_parquet(root / 'allowed_structure_pretraining.parquet')
        checks['structure_pretraining_excludes_held_identities'] = not set(structures['metric_key']) & set(held['metric_key'])
        checks['structure_pretraining_excludes_held_families'] = not set(structures['family_key']) & held_families
        queries = pl.read_parquet(root / 'confirm_queries.parquet')
        checks['query_manifest_has_no_structure_answers'] = not {'metric_key', 'family_key', 'formula', 'smiles', 'normalized_smiles'}.intersection(queries.columns)
    assert all(checks.values()), checks
    report = {'status': 'passed', 'checks': checks, 'model_test': False, 'quality_scores': False}
    if args.freeze_dir:
        (args.freeze_dir / 'validation_report.json').write_text(json.dumps(report, indent=2))
    print(json.dumps(report), flush=True)


if __name__ == '__main__':
    phase3_validate_freeze()
