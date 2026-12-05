"""Control-plane monitoring only. Poll remote jobs; fetch small evidence files.

Usage: run with an authenticated Kaggle CLI. Model/data computation is remote.
Stops on an error and never hides a failed run behind a later successful run.
"""
from pathlib import Path
import subprocess,time,json,argparse
ROOT=Path(__file__).parent
JOBS={'audit':('casmi26-fragment-ablation-and-audit','kaggle_ablation_v1',
       r'^fragment_ablation/(metrics\.json|frozen_plan\.json|frozen_selection\.json|preparation\.json|audit_per_molecule\.csv)$'),
 'mist_prepare':('casmi26-msg-model-artifact-preparation','kaggle_mist_preparation',r'^mist_artifact_manifest\.json$'),
 'mist_test':('casmi26-mist-msg-offline-functional-test','kaggle_mist_functional',r'^mist_functional_report\.json$')}

def cli(args,check=True):return subprocess.run(['kaggle',*args],capture_output=True,text=True,check=check)
def main():
 p=argparse.ArgumentParser();p.add_argument('--launch-mist-test',action='store_true');a=p.parse_args()
 done=set();started_test=False;last={}
 while len(done)<3:
  for name,(slug,folder,pattern) in JOBS.items():
   if name in done or (name=='mist_test' and not started_test):continue
   result=cli(['kernels','status','develuse/'+slug]);status=result.stdout.strip()
   if last.get(name)!=status:print(json.dumps({'job':name,'status':status,'utc':time.time()}),flush=True);last[name]=status
   if 'ERROR' in status.upper() or 'CANCEL' in status.upper():
    print(json.dumps({'job':name,'status':'failed','output':status}),flush=True);raise SystemExit(1)
   if 'COMPLETE' in status.upper():
    cli(['kernels','output','develuse/'+slug+'/1','-p',str(ROOT/'reports'/folder),'--file-pattern',pattern,'-q'])
    done.add(name);print(json.dumps({'job':name,'evidence_fetched':True}),flush=True)
    if name=='mist_prepare' and a.launch_mist_test:
     response=cli(['kernels','push','-p',str(ROOT/'kaggle'/JOBS['mist_test'][0]),'--timeout','32400'])
     print(response.stdout,flush=True);started_test=True
  if len(done)<3:time.sleep(30)
 print('All remote evidence collected.',flush=True)

if __name__=='__main__':main()
