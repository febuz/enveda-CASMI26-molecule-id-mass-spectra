"""Index remote reports and prepare experiment records; no model execution."""
from pathlib import Path
import json,hashlib,datetime
ROOT=Path(__file__).parent;OUT=ROOT/'reports';STAMP=datetime.datetime.now(datetime.timezone.utc).isoformat()
jobs=[('casmi26-approved-model-preparation','kaggle_model_preparation/model_manifest.json'),
 ('casmi26-approved-model-offline-functional-test','kaggle_integration/integration_report.json'),
 ('casmi26-fragment-ablation-and-audit','kaggle_ablation_v1/fragment_ablation/metrics.json'),
 ('casmi26-msg-model-artifact-preparation','kaggle_mist_preparation/mist_artifact_manifest.json'),
 ('casmi26-mist-msg-offline-functional-test','kaggle_mist_functional/mist_functional_report.json')]
index={'updated_utc':STAMP,'repository':'https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra',
 'account':'develuse','policy':'All current model/data tests remote. GPU training in Colab; Kaggle CPU for these jobs.',
 'official_public_score':None,'gold_probability':None,'target_gold_probability':.80,'runs':[]}
records=[]
for slug,file in jobs:
 path=OUT/file;nb=ROOT/'kaggle'/slug/'notebook.ipynb'
 entry={'kernel':'develuse/'+slug,'version':1,'url':'https://www.kaggle.com/code/develuse/'+slug,
  'report':str(path.relative_to(ROOT)),'report_available':path.exists(),
  'local_generated_notebook_sha256':hashlib.sha256(nb.read_bytes()).hexdigest() if nb.exists() else None}
 source_folder={'casmi26-fragment-ablation-and-audit':'audit','casmi26-mist-msg-offline-functional-test':'mist',
                'casmi26-approved-model-offline-functional-test':'integration'}.get(slug)
 if source_folder:
  sources=list((OUT/'executed_source'/source_folder).glob('*.ipynb'))
  if sources:
   entry['executed_notebook_source']=str(sources[0].relative_to(ROOT))
   entry['executed_notebook_sha256']=hashlib.sha256(sources[0].read_bytes()).hexdigest()
   # CLI pull may normalize JSON formatting; cell text hashes are independent
   # of object indentation and key ordering.
   cell_text='\n'.join(''.join(c['source']) for c in json.loads(sources[0].read_text())['cells'])
   entry['executed_cell_text_sha256']=hashlib.sha256(cell_text.encode()).hexdigest()
 if path.exists():
  data=json.loads(path.read_text());entry.update(status=data.get('status','complete'),
    report_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),seconds=data.get('seconds'))
 else:entry['status']='pending_report'
 index['runs'].append(entry)
base={'local_tested':False,'kaggle_tested':True,'colab_tested':False,'dataset_version':4,'kernel_version':1,
 'public_lb_score':None,'public_lb_rank':None,'private_lb_score':None,'gold_probability':None,'target_gold_probability':.8}
f=OUT/'kaggle_integration/integration_report.json'
if f.exists():
 d=json.loads(f.read_text());records.append({**base,'version':'2026-11-15.dreams.offline.functional',
  'model':'Pinned DreaMS TorchScript + retrieval fixture + streaming PubChem','kaggle_runtime_seconds':d['seconds'],
  'validation_protocol':'Functional only: 8 baseline fixture molecules, 3 positive DreaMS spectra; illustrative fusion, no quality evaluation',
  'notes':'Offline CPU passed. 17,595,828 external PubChem raw rows scanned. No model promotion or MRR gain claimed.'})
f=OUT/'kaggle_mist_functional/mist_functional_report.json'
if f.exists():
 d=json.loads(f.read_text());records.append({**base,'version':'2026-11-15.mist.msg.functional',
  'model':'Official MIST MSG noaug, one spectrum-only cached batch','kaggle_runtime_seconds':d['seconds'],
  'validation_protocol':'Functional only on public MSG spectrum features; raw CASMI featurization not tested',
  'notes':'4096-bit fingerprint forward pass. No target fingerprint inputs. GLACIER format check is separate from forward testing. No MRR claim.'})
f=OUT/'kaggle_ablation_v1/fragment_ablation/metrics.json'
if f.exists():
 d=json.loads(f.read_text());metrics=d['metrics']['selected'];sel=json.loads((f.parent/'frozen_selection.json').read_text())
 preparation=json.loads((f.parent/'preparation.json').read_text())
 records.append({**base,'version':d['version'],'model':sel['chosen']['family']+' + development-selected RRF',
  'cv_dev_mrr25':sel['chosen']['mrr25'],'cv_holdout_mrr25':metrics['mrr25'],'holdout_molecules':d['audit_identities'],
  **{k:metrics[k] for k in ['top1','top5','top10','top25']},'candidate_recall':d['candidate_recall'],
  'mrr_absolute_delta':d['absolute_mrr_delta'],'mrr_relative_change':d['relative_mrr_change'],
  'mrr_delta_ci95':d['paired_stratified_bootstrap_delta95'],'rmse':None,'log_loss':None,'brier':None,
  'kaggle_runtime_seconds':preparation['seconds']+d['seconds'],
  'kaggle_feature_preparation_seconds':preparation['seconds'],'kaggle_selection_seconds':d['seconds'],
  'validation_protocol':'156 development + 120 NEW audit identities; all 276 excluded from reference; target stays in candidate catalog',
  'notes':'Quality metric from remote notebook v1, not comparable directly to old 71-identity holdout. Standalone preparation script removes an unused development-host fallback path; executed source is embedded in notebook v1. No production promotion.'})
(OUT/'run_index.json').write_text(json.dumps(index,indent=2))
(ROOT/'experiment_records.json').write_text(json.dumps(records,indent=2))
print(json.dumps({'indexed_jobs':len(jobs),'available_reports':sum(x['report_available'] for x in index['runs']),
 'version_records':len(records)}))
