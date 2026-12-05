"""Bounded metadata-only monitoring; no training, submission or Git mutation."""
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import sys
import time

base = Path(__file__).resolve().parent
root = base.parents[1]
out = root/'reports/fragment_gpu_proof_20261203'
start = time.monotonic()
deadline = start + 90*60
attempt = 0
while time.monotonic() < deadline:
    attempt += 1
    minutes = min(15, max(1, int((deadline-time.monotonic())/60)))
    receipt = {'status':'MONITORING','attempt':attempt,
               'started_utc':datetime.now(timezone.utc).isoformat(),
               'max_monitor_seconds':5400,'competition_submission_capability':False}
    (out/'background_monitor_status.json').write_text(json.dumps(receipt,indent=2))
    try:
        run = subprocess.run([sys.executable,str(base/'collect_kaggle.py'),
                              '--max-minutes',str(minutes)],cwd=root,timeout=minutes*60+90)
    except subprocess.TimeoutExpired:
        run = None
    if run is not None and run.returncode == 0:
        subprocess.run([sys.executable,str(base/'compare_reports.py')],cwd=root,check=True)
        report = json.loads((out/'platform_comparison.json').read_text())
        if report['status'] != 'PENDING_KAGGLE_GPU_RESULT':
            receipt.update(status='RESULT_COMPARED',comparison=report,
                           elapsed_seconds=time.monotonic()-start)
            (out/'background_monitor_status.json').write_text(json.dumps(receipt,indent=2))
            break
        status = json.loads((out/'gpu_status.json').read_text())['status']['status']
        if status in ('ERROR','CANCELED','CANCELLED','CANCEL_ACKNOWLEDGED'):
            receipt.update(status='REMOTE_TERMINAL_WITHOUT_QUALITY_RESULT',remote_status=status)
            (out/'background_monitor_status.json').write_text(json.dumps(receipt,indent=2))
            break
    time.sleep(20)
else:
    receipt.update(status='MONITOR_LIMIT_REACHED_RESULT_UNVERIFIED',
                   elapsed_seconds=time.monotonic()-start)
    (out/'background_monitor_status.json').write_text(json.dumps(receipt,indent=2))
print(json.dumps(receipt),flush=True)
