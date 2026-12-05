"""Reconcile retained remote metadata with actual commit logs; no inference."""
from pathlib import Path
import json,hashlib,datetime
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'reports/evening_release_20261123/checkpoint_audit'
required=ROOT/'reports/fresh_np_manifest/fresh_np_exclude_keys.json'
keys=set(json.loads(required.read_text()))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
bundles=[]
for slug in ['casmi26-fpnet-foldsafe-v5','casmi26-fpnet-production']:
 p=OUT/slug/'fpnet';ex=json.loads((p/'fpnet_excluded_identities.json').read_text());r=json.loads((p/'fpnet_report.json').read_text())
 bundles.append({'kernel':'develuse/'+slug,'excluded_count':len(ex),'required_count':len(keys),'required_covered':len(keys&set(ex)),
  'required_missing':len(keys-set(ex)),'production':r['production'],'trained_models':list(r['results']),
  'excluded_sha256':sha(p/'fpnet_excluded_identities.json'),'report_sha256':sha(p/'fpnet_report.json'),
  'pandas_in_training_process':r.get('pandas_in_sys_modules')})
versions=[]
for slug in ['casmi26-v16-h2b-pcp300','casmi26-v17-h2b-h1b-llr-nplike']:
 log=ROOT/'reports/evening_release_20261123'/(slug+'_runtime.log');rows=[]
 for line in log.read_text().splitlines():
  try:rows.append(json.loads(line))
  except ValueError:pass
 load=next(r for r in rows if 'fpnet' in r)
 done=next(r for r in reversed(rows) if r.get('stage')=='done')
 versions.append({'kernel':'develuse/'+slug,'checkpoint_names_from_actual_log':load['fpnet'],
  'runtime_status':done['status'],'molecules':done['molecules'],'full_path':done['molecules']-done['degraded'],
  'fallback':done['degraded'],'seconds':done['seconds'],'submission_sha256':done['submission_sha256'],
  'runtime_log_sha256':sha(log),'fresh_confirmation_checkpoint_gate':'failed_for_unchanged_production_bundle',
  'interpretation':'Runtime pass does not certify independent confirmation; full-path24/fallback376.',
  'transformer_averaged_with_mlp':True})
weight=ROOT/'reports/fpnet_foldsafe_v5_20261123/fpnet/fpnet_mlp.pt'
report={'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'auditor':'Codex takeover after zcode quota exhaustion',
 'required_list_sha256':sha(required),'bundles':bundles,'runtime_versions':versions,'v5_mlp_sha256':sha(weight),
 'fresh_confirmation_labels_or_ranks_opened_by_this_audit':False,'model_inference_executed_locally':False,
 'whole_pipeline_independence_certified':False,'approved_checkpoint_scope':'v5 pinned MLP only',
 'other_pretrained_components_require_separate_audit':True,'official_submission_dispatched':False}
(OUT/'audit.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
