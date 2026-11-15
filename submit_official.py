"""Submit the tested remote notebook once, then retain the official score receipt.

Explicit user authorization: first official CASMI26 submission. This script is
control-plane only: it never downloads datasets/weights or evaluates locally.
"""
from pathlib import Path
import subprocess,json,time,datetime,re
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

def main():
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
 receipt_path=OUT/'request_receipt.json'
 if not receipt_path.exists():
  result=cli(['competitions','submit',COMP,'-k',KERNEL,'-v',str(VERSION),'-f','submission.csv',
       '-m','Frozen fragment ensemble v1: 25% analogue + 75% fragment LambdaRank; identity-held-out audit MRR25 0.609316.'])
  receipt={'requested_utc':now(),'competition':COMP,'kernel':KERNEL,'kernel_version':VERSION,'file':'submission.csv',
       'status':'request_accepted','stdout':result.stdout,'execution_sha256':audit['submission_sha256'],
       'public_score':None,'award_claim':False}
  receipt_path.write_text(json.dumps(receipt,indent=2));print(json.dumps(receipt),flush=True)
 else:print('Existing request receipt found; no duplicate submission created.',flush=True)
 initial={str(x.get('ref',x.get('id'))) for x in before}
 while True:
  rows=submissions();(OUT/'official_submissions.json').write_text(json.dumps(rows,indent=2,default=str))
  fresh=[r for r in rows if str(r.get('ref',r.get('id'))) not in initial]
  candidate=fresh[0] if fresh else (rows[0] if rows else None)
  if candidate:
   print(json.dumps({'utc':now(),'official_submission':candidate},default=str),flush=True)
   state=str(candidate.get('status','')).casefold()
   if any(s in state for s in ['error','failed','cancel']):
    (OUT/'scoring_failure.json').write_text(json.dumps(candidate,indent=2,default=str));raise RuntimeError('Official scoring failed')
   value=candidate.get('publicScore',candidate.get('public_score'))
   if value is not None and str(value) not in ['', 'None','null']:
    final={'completed_utc':now(),'competition':COMP,'kernel':KERNEL,'kernel_version':VERSION,
     'submission':candidate,'public_score':float(value),'score_source':'Official Kaggle submissions API',
     'participation_confirmed':True,'award_claim':False,'colab_tested':False}
    (OUT/'official_result.json').write_text(json.dumps(final,indent=2,default=str));print(json.dumps(final),flush=True);break
  time.sleep(30)

if __name__=='__main__':main()
