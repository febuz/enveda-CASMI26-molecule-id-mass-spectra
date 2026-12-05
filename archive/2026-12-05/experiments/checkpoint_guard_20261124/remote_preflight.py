"""Remote-only metadata/integrity test. No spectra, labels or model inference."""
from pathlib import Path
import json,sys,tempfile
from checkpoint_guard import resolve_bundle,verify_bundle,resolve_fpnet_ensemble,digest,CheckpointSafetyError
INP=Path('/kaggle/input');OUT=Path('/kaggle/working')
assert INP.is_dir()
manifest=json.loads(Path(__file__).with_name('foldsafe_v5_manifest.json').read_text())
required=list(INP.rglob('fresh_np_exclude_keys.json'));assert len(required)==1
bundle,passed=resolve_bundle(INP,required[0],manifest)
production=[p.parent for p in INP.rglob('fpnet_config.json') if 'fpnet-production' in str(p)];assert len(production)==1
checks={'v5_passes':passed['required_missing']==0,'mlp_only':passed['models']==['fpnet_mlp.pt']}
def rejected(folder,man=manifest):
    try:verify_bundle(folder,required[0],man)
    except CheckpointSafetyError as e:return str(e)
    raise AssertionError('Unsafe bundle was accepted')
production_error=rejected(production[0]);checks['production_rejected']=True
prod_ex=json.loads((production[0]/'fpnet_excluded_identities.json').read_text())
with tempfile.TemporaryDirectory(prefix='checkpoint-guard-') as tmp:
    mixed=Path(tmp)/'mixed';mixed.mkdir()
    for name in manifest['files']:(mixed/name).symlink_to(bundle/name)
    old_tf=production[0]/'fpnet_tf.pt';assert old_tf.is_file()
    (mixed/'fpnet_tf.pt').symlink_to(old_tf)
    mixed_error=rejected(mixed);checks['old_transformer_mixture_rejected']=True
    (mixed/'fpnet_tf.pt').unlink()
    changed={**manifest,'files':{**manifest['files'],'fpnet_mlp.pt':'0'*64}}
    hash_error=rejected(mixed,changed);checks['wrong_weight_hash_rejected']=True
    duplicate=Path(tmp)/'duplicate';duplicate.mkdir()
    for name in manifest['files']:(duplicate/name).symlink_to(bundle/name)
    try:resolve_bundle(Path(tmp),required[0],manifest)
    except CheckpointSafetyError as e:duplicate_error=str(e);checks['ambiguous_directories_rejected']=True
    else:raise AssertionError('Ambiguous bundle accepted')
    # A synthetic metadata twin tests the upcoming MLP/TF directory layout.
    # Its tiny placeholder is NOT a trained TF and is never loaded or exported.
    twinroot=Path(tmp)/'two_runs';twinroot.mkdir()
    mlpdir=twinroot/'mlp';tfdir=twinroot/'tf';mlpdir.mkdir();tfdir.mkdir()
    for name in manifest['files']:(mlpdir/name).symlink_to(bundle/name)
    for name in ['fpnet_config.json','fpnet_excluded_identities.json']:(tfdir/name).symlink_to(bundle/name)
    (tfdir/'fpnet_report.json').write_text(json.dumps({'production':False,'results':{'tf':{}},'fixture_only':True}))
    (tfdir/'fpnet_tf.pt').write_bytes(b'synthetic metadata fixture, never model inference')
    tfmanifest={**manifest,'bundle_id':'synthetic-tf-metadata-fixture','models':['fpnet_tf.pt'],
                'files':{name:digest(tfdir/name) for name in ['fpnet_config.json','fpnet_excluded_identities.json','fpnet_report.json','fpnet_tf.pt']}}
    picked,_=resolve_bundle(twinroot,required[0],manifest)
    checks['identical_config_distinct_runs_disambiguated']=picked==mlpdir
    modelpaths,ensemble=resolve_fpnet_ensemble(twinroot,required[0],[manifest,tfmanifest])
    checks['two_bundle_metadata_fixture']=set(modelpaths)=={'fpnet_mlp.pt','fpnet_tf.pt'} and ensemble['weights']=={'mlp':.5,'tf':.5}
    try:resolve_fpnet_ensemble(twinroot,required[0],[manifest,manifest])
    except CheckpointSafetyError:checks['duplicate_ensemble_model_rejected']=True
    else:raise AssertionError('Duplicate ensemble accepted')
checks['no_pandas']='pandas' not in sys.modules
report={'status':'passed_checkpoint_preflight_only' if all(checks.values()) else 'failed','checks':checks,'approved_bundle':passed,'production_excluded_count':len(prod_ex),'production_rejection':production_error,'mixed_bundle_rejection':mixed_error,'wrong_hash_rejection':hash_error,'ambiguity_rejection':duplicate_error,'two_bundle_test_scope':'synthetic TF metadata fixture; real v5 TF weights not validated by this run','whole_pipeline_confirmation_run':False,'official_submission_dispatched':False}
(OUT/'checkpoint_preflight.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report));assert all(checks.values())
