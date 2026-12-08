"""Resumable status/guard worker. Never supplies or invents an independent review."""
from pathlib import Path
from datetime import datetime,timezone
import os,json,time,subprocess,sys,hashlib,fcntl,argparse
ROOT=Path(__file__).resolve().parents[2]
REPORT=ROOT/'reports/last_slot_1815utc_20261203'
STATE=REPORT/'worker_status.json'
REVIEW=REPORT/'independent_model_review.json'
SLUG='casmi26-v39j-v33a-vt-frozen-sources'
EXPECTED='e5ecdccc54c719d20706b7e0e8e2f07d57bb7b7cc5b4fa7d8b9de97d049d7be3'
parser=argparse.ArgumentParser()
parser.add_argument('--not-before',default='2026-12-03T00:00:00+00:00')
parser.add_argument('--deadline',default='2026-12-03T23:45:00+00:00')
args=parser.parse_args()
NOT_BEFORE=datetime.fromisoformat(args.not_before);DEADLINE=datetime.fromisoformat(args.deadline)
assert NOT_BEFORE.tzinfo is not None and DEADLINE.tzinfo is not None
assert 0<(DEADLINE-NOT_BEFORE).total_seconds()<=86400,'Explicit window of at most one day required'
lock=(REPORT/'worker.lock').open('a+');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
os.environ['KAGGLE_API_TOKEN']=(Path.home()/'.kaggle/access_token').read_text().strip()
from kaggle.api.kaggle_api_extended import KaggleApi
api=KaggleApi();api.authenticate()
last_dry=0;dry_pass=False;last_error=None
while True:
 now=datetime.now(timezone.utc)
 state={'utc':now.isoformat(),'pid':os.getpid(),'kernel':'develuse/'+SLUG+'/2','independent_review_present':REVIEW.is_file(),'dry_run_passed':dry_pass,'official_submission':False}
 if now>=DEADLINE:
  state['status']='expired_no_automatic_next_day_submission';STATE.write_text(json.dumps(state,indent=2));break
 if now<NOT_BEFORE:
  state['status']='waiting_explicit_UTC_quota_window'
  state['not_before']=NOT_BEFORE.isoformat();state['deadline']=DEADLINE.isoformat()
  STATE.write_text(json.dumps(state,indent=2));print(json.dumps(state),flush=True);time.sleep(60);continue
 try:
  k=api.kernels_status('develuse/'+SLUG+'/2');status=str(k.status).split('.')[-1];state['kernel_status']=status
  if status in ['ERROR','CANCELLED','CANCELED']:
   state['status']='kernel_failed_no_live_request';STATE.write_text(json.dumps(state,indent=2));break
  if status=='COMPLETE':
   dest=REPORT/'v39j_output';dest.mkdir(exist_ok=True)
   if not (dest/'submission.csv').is_file():
    api.kernels_output('develuse/'+SLUG+'/2',path=str(dest),file_pattern=r'(^|/)(submission.csv|submission_audit.json|molecule_detail.jsonl|approved_source_hashes.json|source_policy_report.json)$',quiet=True)
   actual=hashlib.sha256((dest/'submission.csv').read_bytes()).hexdigest()
   assert actual==EXPECTED,'Output parity failed; no live request'
   state['submission_sha256']=actual
   if not dry_pass and time.time()-last_dry>=600:
    last_dry=time.time();result=subprocess.run([sys.executable,str(ROOT/'experiments/last_slot_20261203/release_v39j.py')],cwd=ROOT,text=True,capture_output=True,timeout=1800)
    (REPORT/'guard_latest_dry_run.log').write_text(result.stdout+'\n'+result.stderr)
    dry_pass=result.returncode==0;state['dry_run_passed']=dry_pass
   state['status']='waiting_independent_model_GO' if dry_pass else 'waiting_canonical_dry_run_pass'
   if dry_pass and REVIEW.is_file():
    review=json.loads(REVIEW.read_text())
    if review.get('verdict') in ['NO-GO','NOGO']:
     state['status']='independent_NO_GO_no_live_request';STATE.write_text(json.dumps(state,indent=2));break
    if review.get('verdict')=='GO':
     # The wrapper independently checks all exact hashes and required flags before activation/API access.
     attempt=REPORT/'live_attempt_started.json'
     if attempt.exists():
      state['status']='previous_live_attempt_do_not_retry';STATE.write_text(json.dumps(state,indent=2));break
     attempt.write_text(json.dumps({'utc':now.isoformat(),'review_sha256':hashlib.sha256(REVIEW.read_bytes()).hexdigest()},indent=2))
     result=subprocess.run([sys.executable,str(ROOT/'experiments/last_slot_20261203/release_v39j.py'),'--execute','--review',str(REVIEW)],cwd=ROOT,text=True,capture_output=True,timeout=2400)
     (REPORT/'guard_live_release.log').write_text(result.stdout+'\n'+result.stderr)
     state['release_process_returncode']=result.returncode
     receipt=Path.home()/'Kaggle/CASMI/CASMI2026/reports/official_submission'/SLUG/'v2_request_receipt.json'
     if receipt.is_file():
      rec=json.loads(receipt.read_text());state['submission_ref']=rec.get('submission_ref');state['official_submission']=bool(rec.get('submission_ref'))
      (REPORT/'official_request_receipt.json').write_bytes(receipt.read_bytes())
     state['status']='official_receipt_received' if state.get('submission_ref') else 'live_attempt_finished_reconcile_receipt_do_not_retry'
     STATE.write_text(json.dumps(state,indent=2));break
  else:state['status']='full_Kaggle_run_in_progress'
  last_error=None
 except Exception as exc:
  last_error=f'{type(exc).__name__}: {str(exc)[:350]}';state['status']='error_no_live_retry';state['error']=last_error
  if isinstance(exc,AssertionError):STATE.write_text(json.dumps(state,indent=2));break
 STATE.write_text(json.dumps(state,indent=2));print(json.dumps(state),flush=True);time.sleep(60)
print(json.dumps(state),flush=True)
