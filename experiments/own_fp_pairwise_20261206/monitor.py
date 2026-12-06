"""Read-only bounded watcher for this exact Kaggle run; never starts/retries GPU jobs."""
import argparse,hashlib,json,time
from datetime import datetime,timezone
from pathlib import Path
from kaggle.api.kaggle_api_extended import KaggleApi

ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
a.out.mkdir(parents=True,exist_ok=True)
api=KaggleApi();api.authenticate();deadline=time.monotonic()+4800
kernel='develuse/casmi26-own-fp-pairwise-20261206'
expected='e2dfff159a0ed06144cff26482930f579f05e491ae032a6e0b63f48a4803b620'
while time.monotonic()<deadline:
    try:
        state=json.loads(str(api.kernels_status(kernel)));status=str(state.get('status','UNKNOWN')).upper()
        receipt={'captured_utc':datetime.now(timezone.utc).isoformat(),'kernel':kernel,'version':1,'state':state,'read_only':True,'automatic_gpu_retry':False}
        (a.out/'live_status.json').write_text(json.dumps(receipt,indent=2)+'\n')
        print(json.dumps(receipt),flush=True)
        if status in ('COMPLETE','ERROR','CANCELLED'):
            api.kernels_output(kernel,str(a.out/'output'),file_pattern=r'(pairwise_training_report|single_report|merged_report|pairwise_exact_inputs)\.json',quiet=True)
            reports=list((a.out/'output').rglob('pairwise_training_report.json'))
            summary={'kernel':kernel,'version':1,'platform_status':status,'report_found':len(reports)==1,'official_score':None,'auto_promoted':False,'automatic_gpu_retry':False}
            if len(reports)==1:
                report=json.loads(reports[0].read_text());summary.update(report_status=report.get('status'),source_matches=report.get('source_sha256')==expected,
                    report_sha256=hashlib.sha256(reports[0].read_bytes()).hexdigest(),phase_steps={p['phase']:p['steps'] for p in report.get('phases',[])},
                    phase_selected_steps={p['phase']:p['selected_step'] for p in report.get('phases',[])},holdout_evaluated=report.get('holdout_evaluated'))
            (a.out/'completion_summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary),flush=True);break
    except Exception as error:
        print(json.dumps({'read_error':str(error)[:350],'automatic_gpu_retry':False}),flush=True)
    time.sleep(45)
