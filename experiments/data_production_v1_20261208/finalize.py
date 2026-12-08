"""Build source/lineage tables and verify production gates before packaging.

This program does not declare M1/M5/M6 migrated, does not submit predictions,
and does not turn a source annotation into experimental structural proof.
"""
import argparse
import collections
import datetime as dt
import json
import os
from pathlib import Path
import shutil
import sqlite3

from production import *
from validate import schema_write_table

SOURCES = {
    'coconut': dict(uri='https://coconut.s3.uni-jena.de/prod/downloads/2026-11/coconut_csv_lite-11-2026.zip',
        revision='2026-11', licence='CC0-1.0', file='coconut_original.zip'),
    'pubchem': dict(uri='https://ftp.ncbi.nlm.nih.gov/pubchem/Compound/Extras/CID-SMILES.gz',
        revision='2026-12-08', licence='PubChem data usage; individual record attribution retained', file='CID-SMILES.gz')}


def finalize_production(args):
    root = Path(args.root)
    if args.minimum_structures < 1100000:
        raise ValueError('Production release gate cannot be reduced below 1,100,000')
    db = sqlite3.connect('file:' + str(root / 'production.sqlite') + '?mode=ro', uri=True)
    bindings = {}
    for source in SOURCES:
        done = json.loads((root / ('DONE_' + source + '.json')).read_text())
        binding = json.loads((root / ('binding_' + source + '.json')).read_text())
        if done['code_sha256'] != binding['code_sha256']:
            raise ValueError('Completion/producer mismatch')
        if production_digest(root / 'sources' / SOURCES[source]['file']) != binding['source_sha256']:
            raise ValueError('Original source bytes changed')
        bindings[source] = binding
    output = root / 'release_v1'
    output.mkdir(exist_ok=True)
    if (output / 'READY.json').exists():
        raise FileExistsError('Immutable release is already finalized')
    stamp = dt.datetime.now(dt.timezone.utc)
    manifest = dict(schema_version=SPEC['schema_version'], schema_sha256=production_digest(
        HERE.parent / 'data_model_v1_20261207/schema.json'), tables={}, files=[], arrays=[], dependencies=[],
        production_scope='M2 chemical structures, M3 paired fingerprints, M4 source chemical taxonomy; not M1/M5/M6',
        code_commit=args.code_commit, producer_bindings=bindings)

    def emit(table, rows, shard):
        path = output / 'data' / table / ('part-' + shard + '.parquet')
        schema_write_table(SPEC, table, rows, path)
        descriptor = dict(path=str(path.relative_to(output)), sha256=production_digest(path), rows=len(rows))
        manifest['tables'].setdefault(table, []).append(descriptor)

    controls = {k: [] for k in ('source_registry', 'artifacts', 'lineage_runs', 'feature_definitions', 'lineage_inputs')}
    for source, binding in bindings.items():
        source_id = production_hash(['source/v1', source, binding['source_sha256']])
        artifact_id = production_hash(['artifact/v1', binding['source_sha256']])
        SOURCES[source].update(source_id=source_id, artifact_id=artifact_id)
        # These are original structural database records, not NIST spectra or
        # predictions from a model of undocumented training exposure.
        controls['source_registry'].append(dict(source_id=source_id, uri=SOURCES[source]['uri'],
            revision=SOURCES[source]['revision'], licence=SOURCES[source]['licence'],
            policy_status='excluded_by_documented_lineage', policy_evidence_uri=SOURCES[source]['uri'],
            declared_training_exposure='Original structural database export; no spectral model used'))
        controls['artifacts'].append(dict(artifact_id=artifact_id, release_id=None, uri=SOURCES[source]['uri'],
            sha256=binding['source_sha256'], bytes=binding['source_bytes'], format='zip' if source == 'coconut' else 'gzip_tsv',
            row_count=None, producing_run_id=None))
        controls['lineage_inputs'].append(dict(lineage_id=binding['lineage_id'], artifact_id=artifact_id, role='original_structure_export'))
        controls['lineage_runs'].append(dict(lineage_id=binding['lineage_id'], code_commit=args.code_commit,
            code_sha256=binding['code_sha256'], config_sha256=production_hash(binding['config']),
            environment_sha256=production_hash({'rdkit': binding['rdkit'], 'python': sys.version,
                'polars': pl.__version__, 'pyarrow': pa.__version__}), machine_id='node2-CPU',
            started_utc=dt.datetime.fromisoformat(binding['started_utc']), completed_utc=stamp, status='complete'))
    selection = json.loads((root / 'sources/pubchem_restore_targets.json').read_text())
    for name in ('pubchem_restore_targets.parquet', 'pubchem_restore_targets.json'):
        original = root / 'sources' / name
        digest = production_digest(original)
        if name.endswith('.parquet') and digest != selection['sha256']:
            raise ValueError('Frozen legacy comparison input changed')
        relative = 'sources/' + name
        target = output / relative
        target.parent.mkdir(exist_ok=True)
        if not target.exists():
            os.link(original, target)
        artifact_id = production_hash(['artifact/v1', digest])
        controls['artifacts'].append(dict(artifact_id=artifact_id, release_id=None,
            uri='package://control/' + relative, sha256=digest, bytes=original.stat().st_size,
            format='parquet' if name.endswith('.parquet') else 'json',
            row_count=selection['rows'] if name.endswith('.parquet') else None, producing_run_id=None))
        controls['lineage_inputs'].append(dict(lineage_id=bindings['pubchem']['lineage_id'],
            artifact_id=artifact_id, role='frozen_legacy_comparison_input'))
        manifest['files'].append(dict(path=relative, sha256=digest, role='legacy_comparison_input_v1'))
    manifest['packaging_code_sha256'] = production_digest(__file__)
    for chiral, profile in FP_CONFIGS:
        controls['feature_definitions'].append(dict(feature_definition_id=production_hash([profile, rdBase.rdkitVersion]),
            name=profile, version='1', input_scope='structure', config_json=json.dumps(dict(radius=2, bits=4096,
                include_chirality=chiral, encoding='RDKit.BitVectToBinaryText', rdkit=rdBase.rdkitVersion), sort_keys=True),
            dimension=4096, code_sha256=next(iter(bindings.values()))['code_sha256'], fit_split_id=None))
    taxonomy_profile = production_hash(['coconut-source-chemical-taxonomy/v1', bindings['coconut']['source_sha256']])
    controls['feature_definitions'].append(dict(feature_definition_id=taxonomy_profile,
        name='COCONUT source chemical taxonomy', version='1', input_scope='structure',
        config_json=json.dumps(dict(annotation='verbatim source chemical/NPClassifier class; not organism taxon',
            source_sha256=bindings['coconut']['source_sha256']), sort_keys=True), dimension=0,
        code_sha256=production_digest(__file__), fit_split_id=None))
    for table, rows in controls.items():
        emit(table, rows, 'control')
    # Nullable foreign-key dependencies still have explicit typed tables.
    for table in ('molecule_registry', 'dataset_releases'):
        emit(table, [], 'empty')
    taxonomy_rows = {}
    recovery_counts = collections.Counter()
    accepted_recovery_counts = collections.Counter()
    source_counts = collections.Counter()
    stereo_counts = collections.Counter()
    structure_count = fingerprint_count = 0
    receipt_rows = db.execute('SELECT id,receipt FROM shards ORDER BY id').fetchall()
    for shard, receipt_json in receipt_rows:
        receipt = json.loads(receipt_json)
        source = shard.split('-')[0]
        binding = bindings[source]
        source_id = SOURCES[source]['source_id']
        artifact_id = SOURCES[source]['artifact_id']
        for descriptor in receipt['files']:
            original = root / descriptor['path']
            if production_digest(original) != descriptor['sha256']:
                raise ValueError('Shard hash changed: ' + descriptor['path'])
            table = descriptor['table']
            frame = pl.read_parquet(original)
            if frame.height != descriptor['rows']:
                raise ValueError('Row count mismatch')
            if table in ('chemical_structure', 'fingerprints_sparse'):
                if not pq.read_schema(original).equals(schema_arrow(SPEC, table), check_metadata=True):
                    raise ValueError('Exact Arrow schema mismatch')
                relative = str(Path('data') / table / ('part-' + original.name))
                target = output / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                if not target.exists():
                    os.link(original, target)
                manifest['tables'].setdefault(table, []).append(dict(path=relative,
                    sha256=descriptor['sha256'], rows=frame.height))
                if table == 'chemical_structure':
                    structure_count += frame.height
                    stereo_counts.update(frame['stereo_status'].to_list())
                else:
                    fingerprint_count += frame.height
                    if frame.filter(pl.col('packed_bits').bin.size() != 512).height:
                        raise ValueError('Invalid packed fingerprint length')
            elif table == 'production_source_links':
                records, maps = [], []
                for row in frame.to_dicts():
                    source_counts[(source, row['status'])] += 1
                    records.append(dict(source_record_id=row['source_record_id'], source_id=source_id,
                        source_artifact_id=artifact_id, source_row_ordinal=row['source_row_ordinal'],
                        upstream_record_id=row['upstream_id'], record_sha256=row['record_sha256'],
                        record_kind='structure_identity_projection:upstream_id,source_smiles,chemical_taxonomy'))
                    if row['structure_id']:
                        maps.append(dict(source_record_id=row['source_record_id'], structure_id=row['structure_id'],
                            source_atom_to_canonical=None, mapping_policy_id='original-source-record-exact-structure/v1;atom-map-not-computed',
                            evidence_level='source_record', lineage_id=binding['lineage_id']))
                emit('source_records', records, shard)
                emit('source_structure_map', maps, shard)
                target = output / descriptor['path']
                target.parent.mkdir(parents=True, exist_ok=True)
                if not target.exists():
                    os.link(original, target)
                manifest['files'].append(dict(path=descriptor['path'], sha256=descriptor['sha256'],
                    role='production_source_links_extension_v1'))
            elif table == 'stereo_recovery_audit':
                for row in frame.to_dicts():
                    recovery_counts[row['recovery_status']] += 1
                    if row['structure_id']:
                        accepted_recovery_counts[row['recovery_status']] += 1
                    if row['recovery_status'].startswith(('restored', 'partially_restored')):
                        if not all(row[k] for k in ('connectivity_equal', 'formula_equal', 'mass_equal')):
                            raise ValueError('Unverified row labelled restored')
                        if row['assigned_after'] <= row['assigned_before']:
                            raise ValueError('Restoration without recovered assignment')
                target = output / descriptor['path']
                target.parent.mkdir(parents=True, exist_ok=True)
                if not target.exists():
                    os.link(original, target)
                manifest['files'].append(dict(path=descriptor['path'], sha256=descriptor['sha256'],
                                              role='stereo_recovery_audit_extension_v1'))
            elif table == 'raw_taxonomy_annotations':
                features, evidence = [], []
                for row in frame.to_dicts():
                    taxid = production_hash(['chemical-taxonomy/v1', source_id, row['annotation_type'], row['source_value']])
                    taxonomy_rows[taxid] = dict(taxonomy_id=taxid, namespace='COCONUT:' + row['annotation_type'],
                        external_id=row['source_value'], name=row['source_value'], rank=row['annotation_type'],
                        parent_taxonomy_id=None, source_id=source_id)
                    annotation = production_hash(['annotation/v1', row, taxonomy_profile])
                    evidence_id = production_hash(['evidence/v1', annotation, binding['source_sha256']])
                    features.append(dict(annotation_id=annotation, structure_id=row['structure_id'], taxonomy_id=taxid,
                        annotation_type=row['annotation_type'], evidence_id=evidence_id, source_record_id=row['source_record_id'],
                        feature_definition_id=taxonomy_profile, annotation_weight=None, lineage_id=binding['lineage_id']))
                    evidence.append(dict(evidence_id=evidence_id, subject_id=row['structure_id'], predicate='source_classification',
                        object_id=taxid, assertion_text=row['source_value'], evidence_level='source_record',
                        source_artifact_id=artifact_id, source_locator=row['source_record_id'] + ':' + row['annotation_type'],
                        reviewer=None, observed_utc=stamp, supersedes_evidence_id=None))
                emit('taxonomy_features', features, shard)
                emit('evidence_assertions', evidence, shard)
    emit('taxonomy_registry', list(taxonomy_rows.values()), 'registry')
    reconciliation = json.loads((root / 'pubchem_reconciliation.json').read_text())
    selection = json.loads((root / 'sources/pubchem_restore_targets.json').read_text())
    if reconciliation['targets'] != selection['rows']:
        raise ValueError('Selected legacy CIDs are not unique')
    if reconciliation['missing']:
        raise ValueError('Original PubChem targets missing; release requires explicit reconciliation')
    report = dict(unique_structures=structure_count, fingerprint_rows=fingerprint_count,
        unique_structure_stereo_status=dict(stereo_counts),
        minimum_structures=args.minimum_structures, all_recovery_records=dict(recovery_counts),
        published_structure_recovery_records=dict(accepted_recovery_counts),
        source_records={source + ':' + status: count for (source, status), count in source_counts.items()},
        pubchem_reconciliation=reconciliation, completed_utc=stamp.isoformat(),
        interpretation='Counts of source-record restorations, not unique resolved test molecules. Unknown source stereo remains unknown.',
        scope=manifest['production_scope'], not_claimed=['thermodynamic stability', 'forward MS/MS production',
            'official score improvement', 'complete stereo of originally unspecified records', 'M1/M5/M6 migration'])
    if structure_count != db.execute('SELECT COUNT(*) FROM structures').fetchone()[0]:
        raise ValueError('Checkpoint/output unique count disagreement')
    if structure_count < args.minimum_structures or fingerprint_count != structure_count * 2:
        raise ValueError('Production size or paired-feature gate failed')
    if not accepted_recovery_counts['restored_from_same_cid']:
        raise ValueError('No verified same-CID full stereo restoration')
    production_json(output / 'manifest.json', manifest)
    production_json(output / 'production_report.json', report)
    # READY is intentionally absent until independent PK/FK/chemical validation.
    production_json(output / 'BUILT.json', dict(status='built_pending_independent_validation',
        manifest_sha256=production_digest(output / 'manifest.json'), **report))
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--root', required=True)
    p.add_argument('--code-commit', required=True)
    p.add_argument('--minimum-structures', type=int, default=1100000)
    finalize_production(p.parse_args())
