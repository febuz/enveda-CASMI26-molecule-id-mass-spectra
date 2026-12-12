"""Independent bounded-memory output validation; may also run on Kaggle CPU."""
import argparse
import json
from pathlib import Path
import numpy as np

from production import *


def validate_production_release(args):
    root = Path(args.root)
    manifest = json.loads((root / 'manifest.json').read_text())
    if manifest['schema_sha256'] != production_digest(HERE.parent / 'data_model_v1_20261207/schema.json'):
        raise ValueError('Schema file hash mismatch')
    scans, counts = {}, {}
    chemical_checked = 0
    popcounts = np.array([i.bit_count() for i in range(256)], dtype=np.uint8)
    for table, descriptors in manifest['tables'].items():
        expected = schema_arrow(SPEC, table)
        definition = SPEC['tables'][table]
        paths = []
        for descriptor in descriptors:
            path = (root / descriptor['path']).resolve()
            if not path.is_relative_to(root.resolve()) or production_digest(path) != descriptor['sha256']:
                raise ValueError('Bad path or file hash: ' + table)
            if not pq.read_schema(path).equals(expected, check_metadata=True):
                raise ValueError('Arrow schema mismatch: ' + table)
            frame = pl.read_parquet(path)
            if frame.height != descriptor['rows']:
                raise ValueError('Shard row count mismatch')
            for col in definition['columns']:
                values = frame[col['name']]
                if not col['nullable'] and values.null_count():
                    raise ValueError('Null required field: ' + table + '.' + col['name'])
                if 'enum' in col and values.drop_nulls().filter(~values.drop_nulls().is_in(col['enum'])).len():
                    raise ValueError('Invalid enum: ' + table + '.' + col['name'])
                if col['type'] in ('float32', 'float64') and values.drop_nulls().is_finite().not_().any():
                    raise ValueError('Nonfinite numeric field')
            if table == 'chemical_structure':
                for index, row in enumerate(frame.to_dicts()):
                    if row['structure_id'] != production_hash(['structure/v1', POLICY, row['cxsmiles'], row['enhanced_stereo_json']]):
                        raise ValueError('Exact structure ID/content mismatch')
                    if not index % args.chemical_every:
                        mol = Chem.MolFromSmiles(row['cxsmiles'])
                        if mol is None or rdMolDescriptors.CalcMolFormula(mol) != row['formula']:
                            raise ValueError('Chemical roundtrip/formula failure')
                        if abs(rdMolDescriptors.CalcExactMolWt(mol)-row['exact_mass_da']) > 1e-8:
                            raise ValueError('Exact mass mismatch')
                        if Chem.MolToSmiles(mol, canonical=True, isomericSmiles=True) != row['isomeric_smiles']:
                            raise ValueError('Stereo lost in SMILES')
                        if production_stereo(mol)[2] != row['stereo_status']:
                            raise ValueError('Incorrect stereo completion label')
                        chemical_checked += 1
            if table == 'fingerprints_sparse' and frame.height:
                packed = frame['packed_bits'].to_list()
                if any(len(x) != 512 for x in packed):
                    raise ValueError('Fingerprint byte size')
                actual = popcounts[np.frombuffer(b''.join(packed), dtype=np.uint8)].reshape(-1, 512).sum(axis=1)
                if not np.array_equal(actual, frame['on_bit_count'].to_numpy()):
                    raise ValueError('Fingerprint popcount mismatch')
            paths.append(path)
        scan = pl.scan_parquet(paths)
        count = scan.select(pl.len()).collect(engine='streaming').item()
        unique = scan.select(definition['primary_key']).unique().select(pl.len()).collect(engine='streaming').item()
        if count != unique:
            raise ValueError('Duplicate primary key: ' + table)
        scans[table], counts[table] = scan, count
        print(json.dumps(dict(table=table, rows=count, unique_primary_keys=unique)), flush=True)
    fk_checks = 0
    for table, scan in scans.items():
        for fk in SPEC['tables'][table]['foreign_keys']:
            target = scans[fk['table']].select(fk['target_columns']).rename(dict(zip(fk['target_columns'], fk['columns'])))
            child = scan.select(fk['columns'])
            any_null = pl.any_horizontal(pl.all().is_null())
            all_null = pl.all_horizontal(pl.all().is_null())
            if child.filter(any_null & ~all_null).select(pl.len()).collect(engine='streaming').item():
                raise ValueError('Partly null foreign key')
            bad = child.filter(~all_null).join(target, on=fk['columns'], how='anti').select(pl.len()).collect(engine='streaming').item()
            if bad:
                raise ValueError('Missing foreign key: ' + table + ' -> ' + fk['table'])
            fk_checks += 1
    if counts['chemical_structure'] < 1100000 or counts['fingerprints_sparse'] != 2 * counts['chemical_structure']:
        raise ValueError('Production size/paired-feature gate')
    audit_paths = []
    link_paths = []
    for f in manifest['files']:
        path = (root / f['path']).resolve()
        if not path.is_relative_to(root.resolve()) or production_digest(path) != f['sha256']:
            raise ValueError('Recovery audit file integrity')
        if f['role'] == 'legacy_comparison_input_v1':
            continue
        if f['role'] == 'production_source_links_extension_v1':
            if not pq.read_schema(path).equals(LINK_SCHEMA, check_metadata=True):
                raise ValueError('Source-link audit schema mismatch')
            link_paths.append(path)
            continue
        if f['role'] != 'stereo_recovery_audit_extension_v1':
            raise ValueError('Unknown audit extension')
        if not pq.read_schema(path).equals(AUDIT_SCHEMA, check_metadata=True):
            raise ValueError('Recovery audit schema mismatch')
        frame = pl.read_parquet(path)
        restored = frame.filter(pl.col('recovery_status').str.starts_with('restored') | (pl.col('recovery_status') == 'partially_restored'))
        if restored.filter(~pl.all_horizontal('connectivity_equal', 'formula_equal', 'mass_equal') |
                           (pl.col('assigned_after') <= pl.col('assigned_before'))).height:
            raise ValueError('False restoration claim')
        audit_paths.append(path)
    audit = pl.scan_parquet(audit_paths)
    selection = json.loads((root / 'sources/pubchem_restore_targets.json').read_text())
    target_path = root / 'sources/pubchem_restore_targets.parquet'
    if production_digest(target_path) != selection['sha256']:
        raise ValueError('Legacy comparison input hash')
    legacy = pl.scan_parquet(target_path).select(pl.col('cid').alias('pubchem_cid'),
        pl.col('smiles').alias('frozen_legacy_smiles'), pl.col('ik14').alias('frozen_legacy_ik14'))
    if legacy.select(pl.len()).collect(engine='streaming').item() != selection['rows']:
        raise ValueError('Frozen legacy selection count')
    if legacy.select('pubchem_cid').unique().select(pl.len()).collect(engine='streaming').item() != selection['rows']:
        raise ValueError('Duplicate legacy CID')
    if audit.select('pubchem_cid').join(legacy.select('pubchem_cid'), on='pubchem_cid', how='anti').select(pl.len()).collect(engine='streaming').item():
        raise ValueError('Recovery CID outside frozen legacy selection')
    joined = audit.select('pubchem_cid', 'legacy_smiles', 'legacy_ik14').join(legacy, on='pubchem_cid')
    if joined.filter(~pl.col('legacy_smiles').eq_missing(pl.col('frozen_legacy_smiles')) |
                     ~pl.col('legacy_ik14').eq_missing(pl.col('frozen_legacy_ik14'))).select(pl.len()).collect(engine='streaming').item():
        raise ValueError('Recovery changed the frozen legacy comparison structure')
    links = pl.scan_parquet(link_paths)
    if links.select(pl.len()).collect(engine='streaming').item() != counts['source_records']:
        raise ValueError('Source disposition audit coverage mismatch')
    if links.select('source_record_id').unique().select(pl.len()).collect(engine='streaming').item() != counts['source_records']:
        raise ValueError('Duplicate source disposition record')
    if links.select('source_record_id').join(scans['source_records'].select('source_record_id'),
        on='source_record_id', how='anti').select(pl.len()).collect(engine='streaming').item():
        raise ValueError('Disposition audit missing source record')
    if links.filter((pl.col('status') == 'accepted') != pl.col('structure_id').is_not_null()).select(pl.len()).collect(engine='streaming').item():
        raise ValueError('Invalid source disposition/structure relationship')
    if audit.filter(pl.col('structure_id').is_not_null()).select('source_record_id', 'structure_id').join(
        scans['source_structure_map'].select('source_record_id', 'structure_id'),
        on=['source_record_id', 'structure_id'], how='anti').select(pl.len()).collect(engine='streaming').item():
        raise ValueError('Recovered structure missing its original source mapping')
    if audit.select('source_record_id').join(scans['source_records'].select('source_record_id'),
        on='source_record_id', how='anti').select(pl.len()).collect(engine='streaming').item():
        raise ValueError('Recovery record missing source lineage')
    same_cids = audit.select('source_record_id', 'pubchem_cid').join(
        scans['source_records'].select('source_record_id', 'upstream_record_id'), on='source_record_id')
    if same_cids.filter(pl.col('upstream_record_id') != pl.col('pubchem_cid').cast(pl.String)).select(pl.len()).collect(engine='streaming').item():
        raise ValueError('Recovery does not refer to the same original CID')
    if audit.select('source_record_id').unique().select(pl.len()).collect(engine='streaming').item() != audit.select(pl.len()).collect(engine='streaming').item():
        raise ValueError('Duplicate recovered source record')
    bad = audit.filter(pl.col('structure_id').is_not_null()).select('structure_id').join(
        scans['chemical_structure'].select('structure_id'), on='structure_id', how='anti').select(pl.len()).collect(engine='streaming').item()
    if bad:
        raise ValueError('Recovered structure missing from output')
    counts_recovery = audit.group_by('recovery_status').len().collect(engine='streaming').to_dicts()
    report = dict(passed=True, table_counts=counts, foreign_key_checks=fk_checks,
        exact_structure_ids_checked=counts['chemical_structure'], chemical_roundtrips_checked=chemical_checked,
        chemical_sampling_every=args.chemical_every, recovery_counts=counts_recovery,
        manifest_sha256=production_digest(root / 'manifest.json'), validator_sha256=production_digest(__file__),
        rdkit=rdBase.rdkitVersion, no_pandas='pandas' not in sys.modules)
    if not report['no_pandas']:
        raise ValueError('Unexpected pandas dependency')
    production_json(root / 'validation_report.json', report)
    production_json(root / 'READY.json', dict(status='validated_M2_M3_M4_production', **report))
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--root', required=True)
    p.add_argument('--chemical-every', type=int, default=100)
    args = p.parse_args()
    if args.chemical_every < 1:
        raise ValueError('chemical-every must be positive')
    validate_production_release(args)
