"""Remote CPU schema contracts; no molecular accuracy claim."""
import copy
import hashlib
import json
import tempfile
from datetime import datetime,timezone
from pathlib import Path
import polars as pl
from validate import schema_write_table,schema_validate_bundle,HERE

spec=json.loads((HERE/'schema.json').read_text());schema_hash=hashlib.sha256((HERE/'schema.json').read_bytes()).hexdigest()
checks={};stamp=datetime(2026,12,7,tzinfo=timezone.utc)
with tempfile.TemporaryDirectory() as td:
    root=Path(td)
    data={name:[] for name in spec['tables']}
    data['source_registry']=[dict(source_id='s',uri='fixture://source',revision='1',licence='fixture',policy_status='excluded_by_documented_lineage',policy_evidence_uri=None,declared_training_exposure=None)]
    data['lineage_runs']=[dict(lineage_id='l',code_commit='fixture',code_sha256='1'*64,config_sha256='2'*64,environment_sha256='3'*64,machine_id='fixture-cpu',started_utc=stamp,completed_utc=stamp,status='complete')]
    data['artifacts']=[dict(artifact_id='a',release_id=None,uri='fixture://raw',sha256='4'*64,bytes=1,format='parquet',row_count=1,producing_run_id='l')]
    data['source_records']=[dict(source_record_id='r',source_id='s',source_artifact_id='a',source_row_ordinal=0,upstream_record_id=None,record_sha256='5'*64,record_kind='spectrum')]
    data['query_registry']=[dict(query_id='q',source_artifact_id='a',competition_molecule_id='competition-id',partition='train',query_group_policy_id='fixture',lineage_id='l')]
    data['spectra_clean']=[dict(spectrum_id='sp',preprocess_id='prep',query_id='q',source_record_id='r',precursor_mz=100.,ion_charge=1,
        polarity='positive',adduct_raw='[M+H]+',collision_energy_raw='20 eV',collision_energy_values=[20.],collision_energy_unit='eV',
        instrument_raw=None,instrument_family=None,mzs=[25.,50.],intensities=[0.5,1.],retention_time_seconds=None,peak_count=2,quality_status='ok',lineage_id='l')]
    data['fingerprints_sparse']=[dict(structure_id='st',feature_definition_id='fd',packed_bits=b'\x05',bit_count=8,on_bit_count=2,feature_status='ok',lineage_id='l')]
    data['feature_definitions']=[dict(feature_definition_id='fd',name='fixture',version='1',input_scope='structure',config_json='{}',dimension=8,code_sha256='6'*64,fit_split_id=None)]
    data['chemical_structure']=[dict(structure_id='st',molecule_id=None,source_smiles='CCO',isomeric_smiles='CCO',cxsmiles=None,enhanced_stereo_json='[]',
        full_inchikey=None,inchi=None,formula='C2H6O',exact_mass_da=46.0418648,formal_charge=0,component_count=1,atom_count=3,atom_order_sha256='7'*64,
        isotope_atom_count=0,stereo_status='not_applicable',structure_policy_id='fixture',metric_key=None,metric_policy_id=None,lineage_id='l')]

    def emit(rows, omit=()):
        manifest={'schema_version':spec['schema_version'],'schema_sha256':schema_hash,'tables':{}}
        for table,records in rows.items():
            if table in omit:continue
            path=root/f'data/{table}/part-00000.parquet';schema_write_table(spec,table,records,path)
            manifest['tables'][table]=[{'path':str(path.relative_to(root)),'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}]
        (root/'manifest.json').write_text(json.dumps(manifest));return manifest

    emit(data);positive=schema_validate_bundle(root)
    checks['all_physical_table_schemas_roundtrip']=len(positive['tables'])==len(spec['tables'])
    checks['all_dependencies_resolved']=positive['release_ready'] and not positive['unresolved_dependencies']
    for tag,table,change in [
        ('duplicate_pk','source_registry',lambda d:d['source_registry'].append(copy.deepcopy(d['source_registry'][0]))),
        ('bad_fk','spectra_clean',lambda d:d['spectra_clean'][0].update(query_id='missing')),
        ('bad_enum','spectra_clean',lambda d:d['spectra_clean'][0].update(polarity='magic')),
        ('peak_count','spectra_clean',lambda d:d['spectra_clean'][0].update(peak_count=99)),
        ('negative_peak','spectra_clean',lambda d:d['spectra_clean'][0].update(intensities=[-1.,1.])),
        ('fingerprint_popcount','fingerprints_sparse',lambda d:d['fingerprints_sparse'][0].update(on_bit_count=7)),
        ('nonfinite','chemical_structure',lambda d:d['chemical_structure'][0].update(exact_mass_da=float('nan'))),
    ]:
        modified=copy.deepcopy(data);change(modified);emit(modified)
        try:schema_validate_bundle(root);checks['reject_'+tag]=False
        except ValueError:checks['reject_'+tag]=True
    emit(data)
    manifest=json.loads((root/'manifest.json').read_text());manifest['tables'].pop('query_registry');(root/'manifest.json').write_text(json.dumps(manifest))
    partial=schema_validate_bundle(root,partial=True)
    checks['partial_explicitly_unresolved']=not partial['release_ready'] and bool(partial['unresolved_dependencies'])
    try:schema_validate_bundle(root);checks['full_rejects_missing_dependency']=False
    except ValueError:checks['full_rejects_missing_dependency']=True
    emit(data)
    try:schema_validate_bundle(root,mode='inference');checks['inference_rejects_label_tables']=False
    except ValueError:checks['inference_rejects_label_tables']=True
    manifest=json.loads((root/'manifest.json').read_text());manifest['schema_sha256']='bad';(root/'manifest.json').write_text(json.dumps(manifest))
    try:schema_validate_bundle(root);checks['schema_hash_binding']=False
    except ValueError:checks['schema_hash_binding']=True
    emit(data)
    with (root/'data/spectra_clean/part-00000.parquet').open('ab') as handle:handle.write(b'corrupt')
    try:schema_validate_bundle(root);checks['file_hash_binding']=False
    except ValueError:checks['file_hash_binding']=True
    import sys
    checks['no_pandas']='pandas' not in sys.modules

report={'passed':all(checks.values()),'checks':checks,'table_count':len(spec['tables']),
        'column_count':sum(len(t['columns']) for t in spec['tables'].values()),'schema_sha256':schema_hash,
        'scope':'CPU physical schema/lineage/PK/FK contracts; not chemical or ranking performance'}
Path('schema_contract_report.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2));assert report['passed']
