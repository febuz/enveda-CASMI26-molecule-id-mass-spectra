"""Detach the lightweight control plane; all models and full data stay remote."""
from pathlib import Path
import subprocess,json,datetime
ROOT=Path(__file__).parent;out=ROOT/'reports/progress_20261118/campaign_control';out.mkdir(parents=True,exist_ok=True)
log=(out/'controller.log').open('ab',buffering=0)
command=['uv','run','--no-project','--with','kaggle==2.2.5','--with','six','python','-u','run_neural_campaign.py']
process=subprocess.Popen(command,cwd=ROOT,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
receipt={'started_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'launcher_pid':process.pid,
    'log':str(out/'controller.log'),'local_model_testing':False,'full_data_downloaded':False,
    'purpose':'Status, dependency-gated remote pushes, evidence collection, private publication, conditional official submission'}
(out/'detached_controller.json').write_text(json.dumps(receipt,indent=2));print(json.dumps(receipt),flush=True)
