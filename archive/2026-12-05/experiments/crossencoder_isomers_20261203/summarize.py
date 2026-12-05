"""Validate and summarize small receipts; never loads models or spectrum data."""
import hashlib
import json
from pathlib import Path
import subprocess

base=Path(__file__).resolve().parent; root=base.parents[1]
out=root/'reports/crossencoder_isomers_20261203'
audit=json.loads((out/'preparation_audit.json').read_text())
assert audit['training_identities']==4096 and audit['evaluation_identities']==300
assert audit['train_evaluation_identity_overlap']==audit['train_evaluation_row_overlap']==0
assert audit['all_positive_negative_roles_in_frozen_allowed_corpus']
assert audit['fresh_phase3_labels_loaded'] is False
result_path=out/'colab_result.json'
if not result_path.exists():
    state=json.loads((out/'campaign_state.json').read_text())
    print(json.dumps({'status':'QUALITY_RESULT_PENDING','campaign':state,'preparation_verified':True},indent=2))
    raise SystemExit(0)
result=json.loads(result_path.read_text())
for name,sha in result['source_sha256'].items():
    assert hashlib.sha256((base/name).read_bytes()).hexdigest()==sha,name
assert len(result['training'])==3
assert len({r['initial_shared_sha256'] for r in result['training']})==1
assert all(r['snapshots']['fixed_updates']['step']==128 for r in result['training'])
assert result['official_submission'] is False and result['fresh_confirmation_opened'] is False
assert not result['pandas_imported']
assert result['results']['cross_budget']['class3']['base']['canonical_identities']==108
prepared=json.loads((out/'prepared_archive_receipt.json').read_text())
models=json.loads((out/'models_archive_receipt.json').read_text())
assert prepared['is_private'] and models['is_private']
parity_path=out/'gpu_parity_validation.json'
parity=json.loads(parity_path.read_text()) if parity_path.exists() else {}
kaggle_verified=False
if parity.get('status')=='PASS':
    replay_path=out/'kaggle_gpu/xce_parity/gpu_parity.json'
    replay=json.loads(replay_path.read_text())
    assert hashlib.sha256(replay_path.read_bytes()).hexdigest()==parity['report_sha256']
    assert parity['source_exactly_verified'] and replay['exact_checkpoint_and_input_hashes']
    assert replay['all_ranked_lists_equal'] and replay['max_metric_difference']==0
    assert set(replay['models'])==set(result['evaluation'])
    assert all(r['exact_all_candidate_order'] for r in replay['models'].values())
    assert replay['colab_quality_decision']==result['status']
    assert replay['independent_quality_confirmation'] is False and replay['official_submission'] is False
    kaggle_verified=True
validation={'status':'COLAB_RESULT_AND_ARCHIVES_VERIFIED','quality_decision':result['status'],
            'training_exclusions_verified':True,'shared_initialization_equal':True,
            'fixed_update_checkpoint':128,'matched_training_time':result['matched_training_time'],
            'prepared_archive_files':len(prepared['files_sha256_verified']),
            'model_archive_files':len(models['files_sha256_verified']),
            'kaggle_gpu_validated':kaggle_verified,'independent_quality_confirmation':False,'official_submission':False}
(out/'validation.json').write_text(json.dumps(validation,indent=2)+'\n')
row=json.loads((out/'version_record.json').read_text())
primary=result['results']['cross_budget']['class3']['base']
row.update(status=('dual_platform_' if kaggle_verified else 'colab_')+result['status'].lower(),colab_tested=True,kaggle_tested=kaggle_verified,
           cv_dev_mrr25=primary['mrr25'],mrr_absolute_delta=primary['delta'],mrr_delta_ci95=primary['ci95'],
           code_sha256=result['source_sha256']['train.py'],git_commit='59844a2',
           dataset_version=models['dataset']+'/1; '+prepared['dataset']+'/1',
           kaggle_notebook_version=parity.get('kernel') if kaggle_verified else None,
           kaggle_gpu_parity=kaggle_verified,independent_quality_confirmation=False,
           notes='Three from-scratch models completed. Preregistered cross_budget loses on reused DEV; no release or independent confirmation. '+('Kaggle GPU replay: exact inputs/checkpoints and all six full ranked lists equal, metric difference zero.' if kaggle_verified else 'Kaggle GPU checkpoint replay unverified.'))
(out/'version_record.json').write_text(json.dumps(row,indent=2)+'\n')
subprocess.run(['python3',str(root/'tracking.py'),'record',str(out/'version_record.json')],check=True,cwd=root)
print(json.dumps({'validation':validation,'primary':result['results']['cross_budget'],
                  'training':[{k:r[k] for k in ('arm','parameters','steps','training_seconds','first20_loss','last20_loss')}
                              for r in result['training']]},indent=2))
