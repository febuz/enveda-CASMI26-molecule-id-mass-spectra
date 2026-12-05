"""User-authorized two code submissions. Kaggle requires notebook output first.
No sequential wait between two variants; each dispatches once when its own run passes.
"""
from pathlib import Path
import json,datetime,time,subprocess,sys,hashlib,fcntl
from kaggle.api.kaggle_api_extended import KaggleApi
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'reports/official_submission/two_simultaneous_20261123';OUT.mkdir(exist_ok=True)
PLAN=Path(__file__).with_name('submission_pair_freeze.json');frozen=json.loads(PLAN.read_text());api=KaggleApi();api.authenticate();COMP='enveda-CASMI26-molecule-id-mass-spectra'
def now():return datetime.datetime.now(datetime.timezone.utc)
def post(text):subprocess.run(['/Users/develuse/agentbus/agentbus','post','-p','casmi26','-f','codex','-t','status','-k','two-official-submissions','-m',text],check=True)
with (OUT/'pair.lock').open('a+') as lock:
 fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 while now().date()==datetime.date(2026,11,23):
  today=[x for x in api.competition_submissions(COMP) if x.date.date()==now().date()];states=[]
  for item in frozen['candidates']:
   label=item['label'];accepted=[x for x in today if label in (x.description or '')]
   if accepted:
    states.append({'label':label,'state':'official_submission_exists','refs':[str(x.ref) for x in accepted]});continue
   if len(today)>=5:states.append({'label':label,'state':'daily_limit_reached'});continue
   if (OUT/(label+'_dispatch_attempt.json')).exists():states.append({'label':label,'state':'prior_dispatch_requires_reconciliation'});continue
   status=str(api.kernels_status(item['kernel']).status).split('.')[-1];state={'label':label,'kernel':item['kernel'],'state':status};states.append(state)
   if status!='COMPLETE':continue
   n=ROOT/item['notebook'];assert hashlib.sha256(n.read_bytes()).hexdigest()==item['sha256'],'Notebook changed'
   cmd=[sys.executable,str(ROOT/'experiments/final_notebook/submit_own.py'),'--kernel',item['kernel'],'--version','1','--winner','R+fp','--window','0.325,0.361','--expect-prior','--label',label,'--authorization','Owner23Nov: nog steeds geen submissie gemaakt doe er2tegelijk; authorized two exploratory fixedH1 code submissions']
   dry=subprocess.run([*cmd,'--dry-run'],cwd=ROOT,capture_output=True,text=True);(OUT/(label+'_dryrun.txt')).write_text(dry.stdout+'\n'+dry.stderr)
   if dry.returncode:state['state']='runtime_or_source_gate_failed';continue
   # Platform refuses a running version; no early repeated requests. All source/runtime checks now passed.
   marker={'utc':now().isoformat(),**item,'owner_instruction':frozen['owner_instruction']};(OUT/(label+'_dispatch_attempt.json')).write_text(json.dumps(marker,indent=2))
   post(label+' completed with runtime/source checks passed. Submitting this immutable version once now.')
   result=subprocess.run(cmd,cwd=ROOT,capture_output=True,text=True);(OUT/(label+'_dispatch_result.txt')).write_text(result.stdout+'\n'+result.stderr);state['state']='api_command_completed' if result.returncode==0 else 'api_response_needs_reconciliation';state['returncode']=result.returncode
   post(label+' submit command returned '+str(result.returncode)+'. Receipt under reports/official_submission/'+item['kernel'].split('/')[1]+'/v1_request_receipt.json. No duplicate retry.')
   today=[x for x in api.competition_submissions(COMP) if x.date.date()==now().date()]
  record={'utc':now().isoformat(),'official_count_today':len(today),'candidates':states,'platform_gate':'Notebook must finish and provide submission.csv'};(OUT/'pair_status.json').write_text(json.dumps(record,indent=2));print(json.dumps(record),flush=True)
  if all(s['state']=='official_submission_exists' for s in states):break
  if all(s['state'] in ['official_submission_exists','ERROR','CANCELLED','daily_limit_reached','prior_dispatch_requires_reconciliation'] for s in states):break
  time.sleep(30)
