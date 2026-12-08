"""Finalize an independently source-reviewed exact build after real output checks.
Read-only: never submits, edits the builder's source, or approves another hash.
"""
from pathlib import Path
from datetime import datetime,timezone
import os,json,time,subprocess,sys,hashlib,re,importlib.util
ROOT=Path(__file__).resolve().parents[2]
REPORT=ROOT/'reports/v39k2_independent_20261204'
KERNEL='develuse/casmi26-v39k-v33a-vt47m-foldsafe-rrf-clean'
SHA='35f897f1d757e89bf4045c15760967e7e2b8cfe2de4c1fa7faf83ce80b9b7038'
LOCAL=Path.home()/'Kaggle/CASMI/CASMI2026/experiments/v39_extclean_20261203/kaggle/casmi26-v39k-v33a-vt47m-foldsafe-rrf-clean'
DEADLINE=datetime.fromisoformat('2026-12-04T06:00:00+00:00')
source=json.loads((REPORT/'source_readback.json').read_text());contracts=json.loads((REPORT/'consensus_contract.json').read_text())
assert source['notebook_sha256']==SHA and source['all_source_cells_match'] is True
assert contracts['notebook_sha256']==SHA and contracts['status']=='passed' and len(contracts['cases'])==11 and all(c['passed'] for c in contracts['cases'])
os.environ['KAGGLE_API_TOKEN']=(Path.home()/'.kaggle/access_token').read_text().strip()
from kaggle.api.kaggle_api_extended import KaggleApi
api=KaggleApi();api.authenticate()
while datetime.now(timezone.utc)<DEADLINE:
 state={'utc':datetime.now(timezone.utc).isoformat(),'pid':os.getpid(),'reviewer':'codex','prospective_submitter':'gemini','notebook_sha256':SHA,'kernel_version':2,'verdict':'WAITING_FOR_COMPLETE_OUTPUT_NO_GO_YET'}
 try:
  status=str(api.kernels_status(KERNEL+'/2').status).split('.')[-1];state['kernel_status']=status
  if status in ['ERROR','CANCELLED','CANCELED']:
   state['verdict']='NO-GO';state['reason']='Actual full kernel execution failed';(REPORT/'review_worker_status.json').write_text(json.dumps(state,indent=2));break
  if status=='COMPLETE':
   meta=json.loads((LOCAL/'kernel-metadata.json').read_text());manifest=json.loads((LOCAL/'build_manifest.json').read_text())
   assert hashlib.sha256((LOCAL/meta['code_file']).read_bytes()).hexdigest()==SHA,'Builder source changed; this review cannot authorize it'
   assert manifest['builder']=='gemini' and manifest['generated_notebook_sha256']==SHA
   assert hashlib.sha256((LOCAL/'source_registry.json').read_bytes()).hexdigest()==manifest['registry_sha256']
   # Prospective submitter is evaluated in dry-run only. Codex remains the reviewer.
   args=[sys.executable,str(ROOT/'tools/colab_guard.py'),'run','--','--agent','gemini','--kernel',KERNEL,'--version','2','--winner','R+fp','--molecules','400','--expect-prior','--window','0,1','--authorization','Read-only independent review; this invocation cannot submit','--label','V39k-V33a-VT47M-FoldSafeRRF-Clean-FastV2','--dry-run']
   result=subprocess.run(args,cwd=ROOT,text=True,capture_output=True,timeout=2400)
   output=result.stdout+'\n'+result.stderr;(REPORT/'actual_complete_guard_dry_run.log').write_text(output)
   assert hashlib.sha256((LOCAL/meta['code_file']).read_bytes()).hexdigest()==SHA,'Builder source changed during review; require a fresh exact review'
   match=re.search(r'CHECKS (\d+) FAILED (\{[^\n]*\})',output);assert match,'Canonical audit did not return verifiable checks'
   count=int(match.group(1));failed=json.loads(match.group(2));assert count==29
   if 'no_duplicate_submission' in failed:
    state['verdict']='ALREADY_SUBMITTED_NO_DUPLICATE_REVIEW_RELEASE';(REPORT/'review_worker_status.json').write_text(json.dumps(state,indent=2));break
   assert not (set(failed)-{'daily_quota_available'}),failed
   assert ('GUARD_RC 0' in output and result.returncode==0) if not failed else ('GUARD_RC 1' in output and result.returncode!=0),'Unexpected canonical dry-run termination'
   evidence=REPORT/'completed_output';evidence.mkdir(exist_ok=True)
   api.kernels_output(KERNEL+'/2',path=str(evidence),file_pattern=r'(^|/)(submission\.csv|submission_audit\.json|approved_source_hashes\.json|source_manifest\.json)$',quiet=True)
   audit=json.loads((evidence/'submission_audit.json').read_text())
   executed_manifest=json.loads((evidence/'source_manifest.json').read_text())
   assert executed_manifest['casmi_final.py']=='76a1ffbea83fd857d1b80b70bc0dce98b4a4b4e729a0792a497a7ef270faab74','Executed driver does not match the reviewed version'
   csv_sha=hashlib.sha256((evidence/'submission.csv').read_bytes()).hexdigest()
   assert csv_sha==audit['submission_sha256'] and audit['molecules']==400 and audit['degraded']==audit['full_limit']==0 and audit['pandas_imported'] is False
   loaded=json.loads((evidence/'approved_source_hashes.json').read_text());lock=json.loads((ROOT/'experiments/last_slot_20261203/approved_loaded_inputs.json').read_text())
   assert len(loaded)==16 and all(k in lock and v['sha256']==lock[k]['sha256'] for k,v in loaded.items())
   state['submission_sha256']=csv_sha;state['runtime_seconds']=audit['seconds'];state['external_byte_locks_matched']=16
   state.update(verdict='GO',scope='One technical diagnostic release of this exact completed source; no quality gain, causal component attribution, official-score bound or future-version approval.',canonical_checks=29,failed_operational_checks=failed,effective_uniform_aux_weight=.50,legacy_unused_log_w=.55,library_lock_contract='FP dispatch lock bypass tested; uniform RRF does not pin every nonlocked leader under disagreement',source_review='Independent source readback and11remote exact-code contracts completed by Codex before this worker was authorized; real COMPLETE output and canonical checks verified now')
   (REPORT/'independent_review.json').write_text(json.dumps(state,indent=2));(REPORT/'review_worker_status.json').write_text(json.dumps(state,indent=2))
   msg=f'GO technical diagnostic for exact V39k version2 notebook{SHA}, driver76a1ffbe, actualCSV{csv_sha} (builder/submitter gemini, independent reviewer codex). Real COMPLETE execution and canonical29checks verified; failed operational checks={json.dumps(failed)}. All source/output/role/claim checks pass and11remote exact-code consensus/tie/fallback/library-lock contracts pass. Uniform auxiliary weight is0.50; inherited audit w0.55 is unused in this RRF. No quality gain, causal attribution, official-score bound or approval of another hash. Builder must still run fresh canonical live quota/dedup/lock gates. Reviewer will never submit this model. Evidence reports/v39k2_independent_20261204/independent_review.json.'
   subprocess.run([str(Path.home()/'agentbus/agentbus'),'post','-p','casmi26','-f','codex','-t','answer','-k','review_v39k_v2','-m',msg],capture_output=True,text=True,timeout=30)
   print(json.dumps(state),flush=True);break
 except Exception as exc:
  state['error']=f'{type(exc).__name__}: {str(exc)[:400]}'
  if isinstance(exc,AssertionError):
   state['verdict']='NO-GO_UNVERIFIED_OR_MISMATCHED_EVIDENCE';(REPORT/'review_worker_status.json').write_text(json.dumps(state,indent=2));print(json.dumps(state),flush=True);break
 (REPORT/'review_worker_status.json').write_text(json.dumps(state,indent=2));print(json.dumps(state),flush=True);time.sleep(60)
else:
 state={'utc':datetime.now(timezone.utc).isoformat(),'verdict':'EXPIRED_NO_GO_GRANTED','scope':'No final review was granted; no submission capability'}
 (REPORT/'review_worker_status.json').write_text(json.dumps(state,indent=2));print(json.dumps(state),flush=True)
