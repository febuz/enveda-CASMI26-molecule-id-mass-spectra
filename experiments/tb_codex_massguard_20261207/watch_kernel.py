"""Readiness worker only: exact-version status then canonical DRY RUN, never live."""
import datetime
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path
sys.modules['pandas'] = None
from kaggle.api.kaggle_api_extended import KaggleApi

HERE = Path(__file__).resolve().parent
REPO = HERE/'guard_repo'
KERNEL = 'develuse/casmi26-tb-codex-massguard'
NB_SHA = '61d45b821c375f152de75ebd83136fe92ad5016f254e5f2540047ba681d6dc1b'


def state(status, **fields):
    result = {'status':status,'pid':os.getpid(),'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
              'kernel':KERNEL+'/1','official_submit_calls':0,**fields}
    tmp=HERE/'watch_status.tmp';tmp.write_text(json.dumps(result,indent=2)+'\n');tmp.replace(HERE/'watch_status.json')
    print(json.dumps(result),flush=True)


if __name__ == '__main__':
    assert not str(HERE).startswith('/Users/')
    api=KaggleApi();api.authenticate();deadline=time.monotonic()+4*3600
    while time.monotonic()<deadline:
        try:
            status=str(api.kernels_status(KERNEL+'/1').status).split('.')[-1].upper()
        except Exception as error:
            state('STATUS_RETRY',error=type(error).__name__);time.sleep(60);continue
        if status=='COMPLETE':break
        if status in ('ERROR','CANCELLED','CANCELED'):
            state('KERNEL_FAILED',kernel_status=status);raise SystemExit(1)
        state('WAITING',kernel_status=status);time.sleep(60)
    else:
        state('WAIT_TIMEOUT');raise SystemExit(1)
    nb=REPO/'experiments/tb_codex_massguard_20261207/kaggle/casmi26-tb-codex-massguard/notebook.ipynb'
    assert hashlib.sha256(nb.read_bytes()).hexdigest()==NB_SHA
    command=[sys.executable,'experiments/final_notebook/submit_own.py','--agent','codex','--profile','trackb',
             '--kernel',KERNEL,'--version','1','--winner','TB-Codex-MassGuard','--label','TB-Codex-MassGuard',
             '--window','0,1','--authorization','Owner 07-12: werk nu eerst aan de submissie; nog 3 en jij krijgt er 1',
             '--dry-run']
    state('CANONICAL_DRY_RUN')
    with (HERE/'dry_run.log').open('w') as log:
        r=subprocess.run(command,cwd=REPO,stdout=log,stderr=subprocess.STDOUT,timeout=2400)
    state('DRY_RUN_FINISHED_REVIEW_AND_LIVE_REMAIN_MANUAL',returncode=r.returncode,
          dry_log_sha256=hashlib.sha256((HERE/'dry_run.log').read_bytes()).hexdigest())
