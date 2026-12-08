"""Read-only receipt/API/score watcher; cannot submit, review, or change models."""
from pathlib import Path
from datetime import datetime,timezone
import os,time,json,subprocess
ROOT=Path(__file__).resolve().parents[2]
REPORT=ROOT/'reports/casmi_ready_20261204'
RECEIPT=Path.home()/'Kaggle/CASMI/CASMI2026/reports/official_submission/casmi26-v39j-v33a-vt-frozen-sources/v2_request_receipt.json'
DEADLINE=datetime.fromisoformat('2026-12-04T06:00:00+00:00')
os.environ['KAGGLE_API_TOKEN']=(Path.home()/'.kaggle/access_token').read_text().strip()
from kaggle.api.kaggle_api_extended import KaggleApi
api=KaggleApi();api.authenticate()
while datetime.now(timezone.utc)<DEADLINE:
 state={'utc':datetime.now(timezone.utc).isoformat(),'pid':os.getpid(),'scope':'Read-only official API observation; no submission capability','status':'waiting_for_actual_receipt','public_score':None}
 try:
  if RECEIPT.is_file():
   receipt=json.loads(RECEIPT.read_text());ref=receipt.get('submission_ref')
   assert receipt.get('kernel_version')==2
   assert receipt.get('notebook_sha256')=='41f673667ca6c1f64d0f9d81c36e06665efc6e886c57716a05440daa9c54c533'
   if ref:
    state['submission_ref']=ref;state['status']='receipt_present_awaiting_API_readback'
    rows=api.competition_submissions('enveda-CASMI26-molecule-id-mass-spectra',page_size=100)
    row=next((r for r in rows if str(r.ref)==str(ref)),None)
    if row is not None:
     status=str(row.status).split('.')[-1]
     state.update(status='official_API_readback',official_status=status,public_score=row.public_score or None,description=row.description,date=str(row.date))
     (REPORT/'official_readback.json').write_text(json.dumps(state,indent=2))
     if status in ['COMPLETE','ERROR','CANCELLED','CANCELED']:
      (REPORT/'official_score_outcome.json').write_text(json.dumps(state,indent=2));print(json.dumps(state),flush=True)
      score=row.public_score or 'unavailable'
      subprocess.run([str(Path.home()/'agentbus/agentbus'),'post','-p','casmi26','-f','codex','-t','result','-k','v39j-official-readback-20261204','-m',f'#19/#17 Authenticated read-only result: V39j exact kernel version2/source41f67366, ref{ref}, official status{status}, public score{score}. Receipt and live API were verified separately. Evidence reports/casmi_ready_20261204/official_score_outcome.json. No component attribution or medal claim. Model-major policy still needs exact COMPLETE score >=0.390 for V40.'],capture_output=True,text=True,timeout=30)
      break
 except Exception as exc:state['error']=f'{type(exc).__name__}: {str(exc)[:250]}'
 (REPORT/'score_watcher_status.json').write_text(json.dumps(state,indent=2));print(json.dumps(state),flush=True);time.sleep(60)
else:
 state={'utc':datetime.now(timezone.utc).isoformat(),'status':'bounded_window_ended_without_terminal_official_readback','scope':'No submission was attempted by this read-only watcher'}
 (REPORT/'score_watcher_status.json').write_text(json.dumps(state,indent=2));print(json.dumps(state),flush=True)
