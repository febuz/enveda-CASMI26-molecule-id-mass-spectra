"""Submit the tested remote notebook once, then retain the official score receipt.

Explicit user authorization: first official CASMI26 submission. This script is
control-plane only: it never downloads datasets/weights or evaluates locally.
"""
from pathlib import Path
import subprocess,json,time,datetime,re,argparse,os,shutil,sys
ROOT=Path(__file__).parent;OUT=ROOT/'reports/official_submission';OUT.mkdir(parents=True,exist_ok=True)
COMP='enveda-CASMI26-molecule-id-mass-spectra';KERNEL='develuse/casmi26-fragment-ensemble-submission';VERSION=1

def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def cli(args,check=True):
 p=subprocess.run(['kaggle',*args],capture_output=True,text=True)
 if check and p.returncode:raise RuntimeError(p.stderr[-4000:] or p.stdout[-4000:])
 return p
def submissions():
 result=cli(['competitions','submissions',COMP,'--format','json']);raw=result.stdout.strip()
 try:d=json.loads(raw)
 except json.JSONDecodeError:d=[]
 if isinstance(d,dict):d=d.get('submissions',[])
 return d

def sync_registry():
 """Receipts drive the authoritative registry, never a second manual log."""
 repo=Path(os.environ.get('CASMI_REPOSITORY',str(ROOT if (ROOT/'VERSIONS.json').exists() else Path('/Users/develuse/Kaggle/CASMI/CASMI2026'))))
 for source in (ROOT/'reports/official_submission').rglob('*'):
  if source.is_file() and source.suffix in {'.json','.log'}:
   target=repo/source.relative_to(ROOT);target.parent.mkdir(parents=True,exist_ok=True)
   if source.resolve()!=target.resolve():shutil.copy2(source,target)
 script=repo/'record_submission_evidence.py'
 if script.exists():
  result=subprocess.run([sys.executable,str(script)],cwd=repo,capture_output=True,text=True)
  if result.returncode:print(json.dumps({'registry_update_error':result.stderr[-1200:]}),flush=True)

def monitor_score(receipt_path):
 receipt=json.loads(receipt_path.read_text());match=re.search(r'Submission ref:\s*(\d+)',receipt.get('stdout',''))
 if not match:raise RuntimeError('No official submission reference in the receipt; inspect before retrying')
 target_ref=match[1];last_state=None;sync_registry()
 while True:
  rows=submissions();(OUT/'official_submissions.json').write_text(json.dumps(rows,indent=2,default=str))
  candidate=next((r for r in rows if str(r.get('ref',r.get('id')))==target_ref),None)
  if candidate:
   state=str(candidate.get('status','')).casefold()
   if state!=last_state:
    print(json.dumps({'utc':now(),'official_submission':candidate},default=str),flush=True);last_state=state;sync_registry()
   error=candidate.get('errorDescription',candidate.get('error_description'))
   if error or any(s in state for s in ['error','failed','cancel']):
    (OUT/'scoring_failure.json').write_text(json.dumps(candidate,indent=2,default=str));sync_registry();raise RuntimeError('Official scoring failed')
   value=candidate.get('publicScore',candidate.get('public_score'))
   if value is not None and str(value) not in ['', 'None','null']:
    final={'completed_utc':now(),'competition':COMP,'kernel':KERNEL,'kernel_version':VERSION,
     'submission':candidate,'public_score':float(value),'score_source':'Official Kaggle submissions API',
     'participation_confirmed':True,'award_claim':False,'colab_tested':False}
    (OUT/'official_result.json').write_text(json.dumps(final,indent=2,default=str));sync_registry();print(json.dumps(final),flush=True);return
  time.sleep(30)

def main():
 global VERSION,OUT
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--version',type=int,default=1)
 args=parser.parse_args();VERSION=args.version
 if VERSION!=1:OUT=OUT/f'v{VERSION}';OUT.mkdir(parents=True,exist_ok=True)
 receipt_path=OUT/'request_receipt.json'
 if receipt_path.exists():
  print('Resuming the exact registered submission; no new submission requested.',flush=True)
  monitor_score(receipt_path);return
 last=None
 while True:
  status=cli(['kernels','status',KERNEL]).stdout.strip()
  if status!=last:print(json.dumps({'utc':now(),'kernel_status':status}),flush=True);last=status
  if any(s in status.upper() for s in ['ERROR','CANCEL']):raise RuntimeError('Submission preparation failed: '+status)
  if 'COMPLETE' in status.upper():break
  time.sleep(30)
 cli(['kernels','output',KERNEL+'/'+str(VERSION),'-p',str(OUT/'execution'),
      '--file-pattern',r'^submission_audit\.json$','-q'])
 audit=json.loads((OUT/'execution/submission_audit.json').read_text())
 assert audit['status']=='passed' and audit['all_ids_once'] and audit['all_smiles_valid'] and audit['metric_unique_candidates']
 assert audit['molecules']>0 and audit['ranker_sha256']=='e82e37753b61d1fc5a9ac1da665a25eac44fb7a97449e93ec30d9f0659a3c5ff'
 assert not audit['internet_required'] and audit['seconds']<28800
 before=submissions();(OUT/'submissions_before.json').write_text(json.dumps(before,indent=2,default=str))
 if not receipt_path.exists():
  result=cli(['competitions','submit',COMP,'-k',KERNEL,'-v',str(VERSION),'-f','submission.csv',
       '-m',f'Frozen fragment ensemble v{VERSION}: 25% analogue + 75% fragment LambdaRank; identity-held-out audit MRR25 0.609316. Output identities checked.'])
  receipt={'requested_utc':now(),'competition':COMP,'kernel':KERNEL,'kernel_version':VERSION,'file':'submission.csv',
       'status':'request_accepted','stdout':result.stdout,'execution_sha256':audit['submission_sha256'],
       'public_score':None,'award_claim':False}
  receipt_path.write_text(json.dumps(receipt,indent=2));print(json.dumps(receipt),flush=True)
 else:print('Existing request receipt found; no duplicate submission created.',flush=True)
 monitor_score(receipt_path)

if __name__=='__main__':main()
