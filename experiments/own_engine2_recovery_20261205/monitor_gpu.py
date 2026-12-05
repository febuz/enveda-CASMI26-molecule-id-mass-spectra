"""Bounded read-only monitor. Never restarts a model or downloads model binaries."""
from pathlib import Path
import os, json, time, fcntl, subprocess
from datetime import datetime, timezone
from kaggle.api.kaggle_api_extended import KaggleApi

ROOT=Path(__file__).resolve().parents[2]
REPORT=ROOT/'reports/team_reintegration_20261205'
launch=json.loads((REPORT/'full_gpu_push.json').read_text())
kernel=launch['ref'].replace('/code/','')
lock=(REPORT/'gpu_monitor.lock').open('a+')
fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
(REPORT/'gpu_monitor_pid.json').write_text(json.dumps({'pid':os.getpid(),'kernel':kernel,'read_only':True}))
os.environ['KAGGLE_API_TOKEN']=(Path.home()/'.kaggle/access_token').read_text().strip()
api=KaggleApi();api.authenticate()
started=time.monotonic();last=None;errors=0
while time.monotonic()-started<21600:
    try:
        status=str(api.kernels_status(kernel+'/1').status).split('.')[-1]
        errors=0
    except Exception as exc:
        errors+=1
        (REPORT/'gpu_monitor_api_error.json').write_text(json.dumps({'utc':datetime.now(timezone.utc).isoformat(),'error_type':type(exc).__name__,'consecutive_errors':errors,'model_restarted':False}))
        if errors>=5:
            raise RuntimeError('GPU monitor cannot refresh API; remote training is not cancelled/restarted') from exc
        time.sleep(30);continue
    current={'utc':datetime.now(timezone.utc).isoformat(),'kernel':kernel,'version':1,
             'kernel_id':launch['kernel_id'],'status':status,'notebook_sha256':launch['notebook_sha256'],
             'remote_training_independent_of_laptop':True,'monitor_read_only':True}
    (REPORT/'full_gpu_status.json').write_text(json.dumps(current,indent=2))
    if status!=last:print(json.dumps(current),flush=True);last=status
    if status in ['COMPLETE','ERROR','CANCELLED','CANCELED']:
        out=REPORT/'full_gpu_output';out.mkdir(exist_ok=True)
        api.kernels_output(kernel+'/1',path=str(out),quiet=True,
            file_pattern=r'(^|/)(fp_training_report\.json|single_training\.json|merged_training\.json|feature_schema\.json|config\.json|engine2_training_source_hashes\.json)$')
        if status=='COMPLETE':
            proof=json.loads(next(out.rglob('fp_training_report.json')).read_text())
            assert proof['state']=='FP_MODELS_TRAINED_UNPROMOTED'
            assert len(proof['models'])==2 and all(m['steps']>0 and m['selected_step']>0 for m in proof['models'])
            expected=json.loads((ROOT/'experiments/own_engine2_recovery_20261205/kaggle/casmi26-own-fp-train-20261205/build_manifest.json').read_text())['source_hashes']
            loaded=json.loads(next(out.rglob('engine2_training_source_hashes.json')).read_text())
            assert all(loaded.get(k)==v for k,v in expected.items())
            summary={**current,'verified_source_hashes':True,'models':proof['models'],
                     'ranker_trained':False,'quality_promotion':False,'model_binaries_kept_remote':True}
            (REPORT/'full_gpu_completion.json').write_text(json.dumps(summary,indent=2))
            message='Issue #56: own full GPU campaign COMPLETE, both own FP checkpoints trained/unpromoted. Exact source '+launch['notebook_sha256']+'; actual steps '+str([(m['phase'],m['steps'],m['selected_step']) for m in proof['models']])+'. Small verified reports in '+str(out)+'. Ranker/inference/quality promotion remain separate; no duplicate GPU or official submission.'
        else:
            message='Issue #56: own full GPU campaign '+status+' at '+kernel+'/1; small evidence in '+str(out)+'. No automatic restart or promotion; inspect actual error/checkpoint state before any new action.'
        subprocess.run([str(Path.home()/'agentbus/agentbus'),'post','-p','casmi26','-f','codex','-t','result','-k','full-own-fp-gpu-finished','-m',message],check=True)
        print(message,flush=True);break
    time.sleep(60)
else:
    raise TimeoutError('Six-hour read-only observation ended; no training was restarted')
