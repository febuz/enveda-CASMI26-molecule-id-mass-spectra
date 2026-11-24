"""Hash-pinned FPNet bundle preflight; no torch/model loading or label reads.

This verifies checkpoint identity and declared exclusion coverage only. It does
not certify ranker training, external priors, candidate pools or an entire
independent confirmation experiment.
"""
from pathlib import Path
import hashlib,json

class CheckpointSafetyError(RuntimeError):
    pass

def digest(path):
    with Path(path).open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()

def verify_bundle(bundle,required_keys,manifest):
    bundle=Path(bundle);required_keys=Path(required_keys)
    if isinstance(manifest,(str,Path)):manifest=json.loads(Path(manifest).read_text())
    if manifest.get('schema_version')!=1:raise CheckpointSafetyError('Unsupported manifest schema')
    if digest(required_keys)!=manifest['required_keys_sha256']:
        raise CheckpointSafetyError('Required identity list changed')
    actual={p.name for p in bundle.glob('fpnet_*.pt')}
    expected=set(manifest['models'])
    if actual!=expected:
        raise CheckpointSafetyError(f'Unexpected or missing checkpoint names: expected {sorted(expected)}, got {sorted(actual)}')
    hashes={}
    for name,sha in manifest['files'].items():
        # Manifest entries cannot escape the chosen bundle directory.
        if Path(name).name!=name:raise CheckpointSafetyError('Unsafe manifest path')
        path=bundle/name
        if not path.is_file():raise CheckpointSafetyError('Missing pinned artifact: '+name)
        hashes[name]=digest(path)
        if hashes[name]!=sha:raise CheckpointSafetyError('Artifact SHA mismatch: '+name)
    if not expected.issubset(manifest['files']):raise CheckpointSafetyError('Unpinned checkpoint')
    exclusions=json.loads((bundle/'fpnet_excluded_identities.json').read_text())
    required=json.loads(required_keys.read_text())
    if not isinstance(exclusions,list) or not isinstance(required,list):raise CheckpointSafetyError('Identity lists must be arrays')
    if len(set(required))!=manifest['required_identity_count']:raise CheckpointSafetyError('Unexpected required identity count')
    missing=set(required)-set(exclusions)
    if missing:raise CheckpointSafetyError(f'Missing {len(missing)} required exclusions')
    report=json.loads((bundle/'fpnet_report.json').read_text())
    if report.get('production') is not False:raise CheckpointSafetyError('Production training is not fold-safe confirmation training')
    declared={f'fpnet_{name}.pt' for name in report.get('results',{}) if name in ('mlp','tf','cnn')}
    if declared!=expected:raise CheckpointSafetyError('Training report/checkpoint model inventory mismatch')
    return {'status':'passed_checkpoint_identity_and_declared_exclusions','bundle_id':manifest['bundle_id'],
            'source':manifest['source'],'models':sorted(actual),'files_sha256':hashes,
            'required_identities':len(set(required)),'excluded_identities':len(set(exclusions)),
            'required_missing':0,'ensemble_permitted':len(expected)>1,
            'complete_pipeline_independence_certified':False,
            'model_inference_executed':False}

def resolve_bundle(input_root,required_keys,manifest):
    if isinstance(manifest,(str,Path)):manifest=json.loads(Path(manifest).read_text())
    pinned=manifest['files']['fpnet_config.json']
    matches=[p.parent for p in Path(input_root).rglob('fpnet_config.json') if digest(p)==pinned]
    if len(matches)!=1:raise CheckpointSafetyError(f'Expected exactly one pinned bundle; found {len(matches)}')
    report=verify_bundle(matches[0],required_keys,manifest)
    return matches[0],report
