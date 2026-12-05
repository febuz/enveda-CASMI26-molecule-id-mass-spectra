"""One bounded, fail-closed V14 submit controller. Owner explicitly authorized.
Runs existing submit_own.py checks and verifies Z1; no training or threshold tuning.
"""
from pathlib import Path
import json,subprocess,sys,datetime,time,hashlib,fcntl
from kaggle.api.kaggle_api_extended import KaggleApi
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'reports/official_submission/v14_h1_pcp300';OUT.mkdir(parents=True,exist_ok=True)
K='develuse/casmi26-h1-pcp300';LABEL='V14-H1-PCP300';N=ROOT/'experiments/final_notebook/kaggle/casmi26-h1-pcp300/notebook.ipynb';FROZEN=json.loads((OUT/'freeze.json').read_text())['notebook_sha256'];assert hashlib.sha256(N.read_bytes()).hexdigest()==FROZEN,'Frozen notebook mismatch';api=KaggleApi();api.authenticate()
def now():return datetime.datetime.now(datetime.timezone.utc)
def post(msg):subprocess.run(['/Users/develuse/agentbus/agentbus','post','-p','casmi26','-f','codex','-t','status','-k','V14-first-submission','-m',msg],check=True)
def state(**kw):r={'utc':now().isoformat(),'kernel':K,'version':1,'label':LABEL,'notebook_sha256':FROZEN,**kw};(OUT/'controller_status.json').write_text(json.dumps(r,indent=2));print(json.dumps(r),flush=True)
with (OUT/'controller.lock').open('a+') as lock:
 fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 for attempt in range(360):
  if now().date()!=datetime.date(2026,11,23):state(state='stopped_UTC_day_changed');break
  if (OUT/'api_attempted.json').exists():state(state='prior_attempt_requires_receipt_reconciliation');break
  today=[s for s in api.competition_submissions('enveda-CASMI26-molecule-id-mass-spectra') if s.date.date()==now().date()]
  if today:state(state='stopped_other_submission_today',references=[str(s.ref) for s in today]);post('V14 controller stopped: another official submission today exists; no duplicate slot consumed.');break
  statuses={k:str(api.kernels_status(k).status).split('.')[-1] for k in [K,'develuse/casmi26-h1-incumbent','develuse/casmi26-parity-h1']};state(state='waiting',dependencies=statuses)
  if any(s in ['ERROR','CANCELLED'] for s in statuses.values()):post('V14 stopped: prerequisite kernel failed. See controller_status.json.');state(state='prerequisite_failed',dependencies=statuses);break
  if all(s=='COMPLETE' for s in statuses.values()):
   api.kernels_output('develuse/casmi26-h1-incumbent',path=str(OUT/'incumbent'),file_pattern=r'(^|/)h1_incumbent.json$',quiet=True)
   r=json.loads(next((OUT/'incumbent').rglob('h1_incumbent.json')).read_text());arm=r['arms']['PCP300']
   if arm.get('tier')!='A_improvement':state(state='incumbent_gate_failed',incumbent=arm);post('V14 not submitted: fixed PCP300 incumbent gate not tier A. No threshold changes.');break
   parity_dir=OUT/'parity';api.kernels_output('develuse/casmi26-parity-h1',path=str(parity_dir),file_pattern=r'(^|/)(submission_audit.json|source_manifest.json)$',quiet=True)
   parity=json.loads(next(parity_dir.rglob('submission_audit.json')).read_text())
   if parity.get('submission_sha256')!='0b8ac104e7f44b2e6e41eebed10da191c865a6d69c9c884b9ce52bccd7a5978c':
    state(state='baseline_parity_hash_failed',observed=parity.get('submission_sha256'));post('V14 stopped: baseline parity SHA does not match V12.');break
   import ast
   nb=json.loads(N.read_text());embedded={}
   for cell in nb['cells']:
    if cell['cell_type']!='code':continue
    for node in ast.walk(ast.parse(''.join(cell['source']))):
     if isinstance(node,ast.Call) and isinstance(node.func,ast.Attribute) and node.func.attr=='write_text' and isinstance(node.func.value,ast.BinOp) and isinstance(node.func.value.right,ast.Constant) and node.func.value.right.value=='casmi_final.py':embedded['driver_sha']=hashlib.sha256(ast.literal_eval(node.args[0]).encode()).hexdigest()
   manifest=json.loads(next(parity_dir.rglob('source_manifest.json')).read_text())
   if manifest.get('casmi_final.py')!=embedded.get('driver_sha'):state(state='driver_parity_source_mismatch');post('V14 stopped: tested baseline driver differs from frozen product driver.');break
   assert hashlib.sha256(N.read_bytes()).hexdigest()==FROZEN,'Notebook changed after preregistration'
   cmd=[sys.executable,str(ROOT/'experiments/final_notebook/submit_own.py'),'--kernel',K,'--version','1','--winner','R+fp','--window','0.325,0.361','--authorization','Owner 23Nov: schiet op met de eerste inzending; daily submissions authorized','--label',LABEL,'--expect-prior']
   dry=subprocess.run([*cmd,'--dry-run'],cwd=ROOT,text=True,capture_output=True);(OUT/'dry_run.txt').write_text(dry.stdout+'\n'+dry.stderr)
   if dry.returncode:state(state='preflight_failed',returncode=dry.returncode);post('V14 not submitted: existing runtime/source preflight failed, report saved.');break
   (OUT/'api_attempted.json').write_text(json.dumps({'utc':now().isoformat(),'kernel':K,'version':1,'label':LABEL,'hash':FROZEN,'preregistered_incumbent':arm},indent=2))
   post('V14 prechecks passed; invoking official submit ONCE for casmi26-h1-pcp300 v1. No duplicate submissions please.')
   result=subprocess.run(cmd,cwd=ROOT,text=True,capture_output=True);(OUT/'submit_output.txt').write_text(result.stdout+'\n'+result.stderr)
   state(state='submitted_check_receipt' if result.returncode==0 else 'submit_response_needs_reconciliation',returncode=result.returncode)
   post('V14 submit command finished rc='+str(result.returncode)+'. See reports/official_submission/casmi26-h1-pcp300/v1_request_receipt.json; reconcile before any retry.')
   break
  time.sleep(45)
