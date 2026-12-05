"""Register existing remote execution, official-score and external-data evidence.

This controller performs no model evaluation. Every score comes from a saved
Kaggle report or official API receipt. Missing scores remain null.
"""
from pathlib import Path
import hashlib,json,sys,datetime,re
ROOT=Path(__file__).resolve().parent;sys.path.insert(0,str(ROOT))
from tracking import record as store_record,code_hash

def record(row):
 """A version's original source hash remains fixed when its score is updated."""
 existing=json.loads((ROOT/'VERSIONS.json').read_text()) if (ROOT/'VERSIONS.json').exists() else []
 previous=next((r for r in existing if r['version']==row['version']),None)
 if previous and previous.get('code_sha256'):row['code_sha256']=previous['code_sha256']
 return store_record(row)

def read(name):
 p=ROOT/name;return json.loads(p.read_text()) if p.exists() else None
def main():
 stamp=datetime.datetime.now(datetime.timezone.utc).isoformat();code=code_hash()
 official=read('reports/official_submission/official_result.json')
 execution=read('reports/official_submission/execution/submission_audit.json')
 request=read('reports/official_submission/request_receipt.json')
 audit=read('reports/kaggle_ablation_v1/fragment_ablation/metrics.json')
 snapshot=read('reports/medal_targets.json') or {}
 row={'version':'2026-11-15.fragment.submission.v1','code_sha256':code,'model':'Frozen 25% analogue + 75% fragment LambdaRank',
  'dataset_version':4,'kernel_version':1,'local_tested':False,'kaggle_tested':bool(execution),
  'colab_tested':False,'official_submission_requested':bool(request),'public_lb_score':official['public_score'] if official else None,
  'public_lb_rank':snapshot.get('own_public_rank') if official else None,'private_lb_score':None,
  'gold_probability':None,'target_gold_probability':.8,
  'kaggle_runtime_seconds':execution['seconds'] if execution else None,
  'cv_holdout_mrr25':audit['metrics']['selected']['mrr25'] if audit else None,'holdout_molecules':120,
  'validation_protocol':'Frozen development-selected model. Audit inherited from 120-identity retrieval evaluation; official score is separate.',
  'notes':'Explicitly authorized first official submission. Colab parity pending. No final award claim.'}
 if official:row['official_submission_ref']=official['submission'].get('ref',official['submission'].get('id'))
 elif request:
  found=re.search(r'Submission ref:\s*(\d+)',request.get('stdout',''))
  if found:row['official_submission_ref']=int(found[1])
 record(row)
 runs=[('develuse/casmi26-fragment-ensemble-submission',1,'reports/official_submission/execution/submission_audit.json'),
  ('develuse/casmi26-independent-spectra-source',2,'reports/external_source_v2/massbank_schema.json'),
  ('develuse/casmi26-independent-spectra-benchmark',2,'reports/external_benchmark/independent_benchmark/benchmark_report.json'),
  ('develuse/casmi26-independent-full-spectra-library',1,'reports/external_full_library/independent_full_library/benchmark_report.json'),
  ('develuse/casmi26-external-frozen-evaluation',2,'reports/external_evaluation/v2/external_evaluation/external_evaluation.json'),
  ('develuse/casmi26-fragment-ensemble-submission',2,'reports/official_submission/v2/execution/submission_audit.json')]
 index=read('reports/run_index.json') or {'runs':[]}
 for kernel,version,file in runs:
  report=read(file);entry={'kernel':kernel,'version':version,'url':'https://www.kaggle.com/code/'+kernel,
   'report':file,'report_available':report is not None,'status':report.get('status','complete') if report else 'pending_report'}
  if report:entry.update(report_sha256=hashlib.sha256((ROOT/file).read_bytes()).hexdigest(),seconds=report.get('seconds'))
  previous=next((x for x in index['runs'] if x['kernel']==kernel and x['version']==version),None)
  if previous:index['runs'][index['runs'].index(previous)]=entry
  else:index['runs'].append(entry)
 index.update(updated_utc=stamp,official_public_score=official['public_score'] if official else index.get('official_public_score'),
   participation_confirmed=bool(official),official_submission_registered=bool(request),
   official_submission_ref=row.get('official_submission_ref'),gold_probability=None)
 (ROOT/'reports/run_index.json').write_text(json.dumps(index,indent=2))
 dataset=read('reports/external_benchmark/independent_benchmark/benchmark_report.json')
 if dataset:
  record({'version':'2026-11-15.external.massbank.dataset.v2','code_sha256':code,'model':'Dataset curation and physics MS1 simulation; no model quality score',
   'dataset_version':'MassBank2026.11/benchmark-v2','kernel_version':2,'local_tested':False,'kaggle_tested':True,'colab_tested':False,
   'validation_protocol':'Structure/formula/mass checks; metric-identity disjoint from competition training. Anonymous input IDs, labels stored separately.',
   'external_molecules':dataset['measured_compounds'],'external_spectra':dataset['measured_ms2_spectra'],
   'kaggle_runtime_seconds':dataset['seconds'],'notes':'Published source assignments, no new lab confirmation. Simulated MS1 is separate from measured MS/MS. Pretrained external-library exposure unknown.'})
 external=read('reports/external_evaluation/v2/external_evaluation/external_evaluation.json')
 full=read('reports/external_full_library/independent_full_library/benchmark_report.json')
 if full:
  record({'version':'2026-11-15.external.massbank.library.v1','code_sha256':code,
   'model':'Full measured acquisition library; no model quality score','dataset_version':'MassBank2026.11/full-library-v1',
   'kernel_version':1,'local_tested':False,'kaggle_tested':True,'colab_tested':False,
   'external_molecules':full['measured_compounds'],'external_spectra':full['measured_ms2_spectra'],
   'validation_protocol':'Same independent compounds as frozen panel, with every eligible acquisition retained.',
   'kaggle_runtime_seconds':full['seconds'],'notes':'Multiple spectra per compound increase acquisition diversity, not independent molecule count. No model fitting or quality score.'})
 if external:
  m=external['metrics']['selected'];record({'version':'2026-11-15.external.massbank.eval.v2','code_sha256':code,
   'model':'Frozen weights, source-preserving output; external measured MS/MS','dataset_version':'MassBank2026.11/benchmark-v2','kernel_version':2,
   'local_tested':False,'kaggle_tested':True,'colab_tested':False,'external_mrr25':m['mrr25'],'external_molecules':m['molecules'],
   **{k:m[k] for k in ['top1','top5','top10','top25']},'candidate_recall':external['candidate_recall'],
   'mrr_absolute_delta':external['mrr_absolute_delta'],'mrr_delta_ci95':external['paired_identity_bootstrap_delta95'],
   'validation_protocol':external['protocol'],'kaggle_runtime_seconds':external['seconds'],
   'notes':'Single external evaluation after frozen selection; no correct targets injected into candidate catalog. Not a Kaggle leaderboard score.'})
 v2=read('reports/official_submission/v2/official_result.json');ex2=read('reports/official_submission/v2/execution/submission_audit.json')
 rq2=read('reports/official_submission/v2/request_receipt.json')
 row2={'version':'2026-11-15.fragment.submission.v2','code_sha256':code,'model':'Same frozen weights; preserve source SMILES for official metric',
  'dataset_version':4,'kernel_version':2,'local_tested':False,'kaggle_tested':bool(ex2),'colab_tested':False,
  'official_submission_requested':bool(rq2),'public_lb_score':v2['public_score'] if v2 else None,'private_lb_score':None,
  'kaggle_runtime_seconds':ex2['seconds'] if ex2 else None,'gold_probability':None,'target_gold_probability':.8,
  'validation_protocol':'Representation-only repair; every output key checked independently. No feature or weight changes.',
  'notes':'External evaluation v1 failed at duplicate output-key assertion before metrics. v2 preserves first-pass official identities.'}
 if rq2:
  m=re.search(r'Submission ref:\s*(\d+)',rq2.get('stdout',''))
  if m:row2['official_submission_ref']=int(m[1])
 record(row2)
 results=[r for r in [official,v2] if r]
 if results:
  best=max(results,key=lambda r:r['public_score']);index.update(official_public_score=best['public_score'],participation_confirmed=True,
   best_official_kernel_version=best['kernel_version'],best_official_submission_ref=best['submission'].get('ref'))
 # Kaggle may report COMPLETE for a failed hidden rerun. A nonempty
 # errorDescription is authoritative and must not be called a scored entry.
 current=read('reports/progress_20261118/generalization/control/current_official_status.json')
 if current:
  for submission in current.get('submissions',[]):
   version={58383900:'2026-11-15.fragment.submission.v1',58385027:'2026-11-15.fragment.submission.v2'}.get(submission.get('ref'))
   if version and submission.get('errorDescription'):
    record({'version':version,'status':'official_hidden_rerun_failed','official_submission_error':submission['errorDescription'],
     'public_lb_score':None,'private_lb_score':None,'official_scoring_verified':False,
     'notes':'Public execution succeeded, but latest official API errorDescription confirms hidden rerun failed. COMPLETE is not scoring success.'})
  if current.get('submissions') and all(s.get('errorDescription') for s in current['submissions']):
   index.update(participation_confirmed=False,official_public_score=None,official_failure_checked_utc=current['utc'],
    official_failure_reason='All observed attempts have nonempty errorDescription despite COMPLETE status')
 (ROOT/'reports/run_index.json').write_text(json.dumps(index,indent=2))
 print(json.dumps({'official_score':official['public_score'] if official else None,'participation_confirmed':bool(official),
  'dataset_report':bool(dataset),'full_library_report':bool(full),'external_score_report':bool(external)}))

if __name__=='__main__':main()
