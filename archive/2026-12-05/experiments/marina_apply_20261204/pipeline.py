"""Remote CPU: prepare, actually apply MARINA to pinned base, archive privately."""
from datetime import datetime,timezone
import hashlib,json,os,shutil,subprocess,sys,time
from pathlib import Path

ROOT=Path('/content/marina'); SRC=ROOT/'src'; OUT=ROOT/'asset'

def marina_cpu_pipeline():
    subprocess.run([sys.executable,str(SRC/'bootstrap.py')],check=True,timeout=420)
    python='/content/xce/env/bin/python'
    subprocess.run([python,str(SRC/'prepare_asset.py')],check=True,timeout=7200)
    subprocess.run([python,str(SRC/'apply_and_archive.py')],check=True,timeout=3600)


if __name__=='__main__':
    receipt={'started_utc':datetime.now(timezone.utc).isoformat(),'gpu_used':False}
    try:
        marina_cpu_pipeline(); receipt['status']='COMPLETE'
    except Exception as error:
        receipt.update(status='FAILED',error=str(error)); raise
    finally:
        receipt['finished_utc']=datetime.now(timezone.utc).isoformat()
        (ROOT/'exit.json').write_text(json.dumps(receipt,indent=2)+'\n')
