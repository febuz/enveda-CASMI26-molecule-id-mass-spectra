"""Remote GPU lifecycle: bootstrap, verify, train, privately archive, emit exit."""
from datetime import datetime,timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

base=Path('/content/xce'); source=base/'src'; out=base/'out'; out.mkdir(parents=True,exist_ok=True)
started=time.monotonic(); result={'stage':'initializing','started_utc':datetime.now(timezone.utc).isoformat()}
try:
    manifest=json.loads((source/'source_manifest.json').read_text())
    for name,sha in manifest.items():
        assert hashlib.sha256((source/name).read_bytes()).hexdigest()==sha,name
    cpu=json.loads((base/'kaggle_cpu_fixtures.json').read_text())
    assert cpu['status']=='passed' and cpu['pandas_available'] is False
    subprocess.run([sys.executable,str(source/'bootstrap.py')],check=True,timeout=300)
    subprocess.run([sys.executable,str(source/'enable_torch.py')],check=True,timeout=120)
    python=str(base/'env/bin/python')
    # Credentials remain in the VM's protected standard token file, never in code.
    download='''from pathlib import Path
from kaggle.api.kaggle_api_extended import KaggleApi
p=Path('/content/xce/prepared'); p.mkdir(exist_ok=True)
a=KaggleApi(); a.authenticate()
a.dataset_download_files('develuse/casmi26-crossencoder-inputs-20261203/1',path=str(p),unzip=True,quiet=True)
import json
metadata=[r for r in a.dataset_list(mine=True,search='crossencoder inputs') if r.ref=='develuse/casmi26-crossencoder-inputs-20261203']
assert len(metadata)==1 and metadata[0].is_private and metadata[0].current_version_number==1
Path('/content/xce/prepared_dataset_metadata.json').write_text(str(metadata[0]))
'''
    subprocess.run([python,'-c',download],check=True,timeout=300)
    data=base/'prepared'
    artifact=json.loads((data/'artifact_manifest.json').read_text())
    for name,sha in artifact.items():
        assert hashlib.sha256((data/name).read_bytes()).hexdigest()==sha,name
    prepared_receipt={'dataset':'develuse/casmi26-crossencoder-inputs-20261203','version':1,
                      'is_private':True,'files_sha256_verified':artifact,
                      'metadata':json.loads((base/'prepared_dataset_metadata.json').read_text())}
    (data/'archive_receipt.json').write_text(json.dumps(prepared_receipt,indent=2))
    subprocess.run([python,str(source/'fixtures.py'),'--out',str(base/'gpu_fixtures')],check=True,timeout=120)
    fixture=json.loads((base/'gpu_fixtures/fixtures.json').read_text())
    assert fixture['cuda_tested'] is True
    (out/'gpu_fixtures.json').write_text(json.dumps(fixture,indent=2))
    result['stage']='training'; (base/'pipeline_status.json').write_text(json.dumps(result,indent=2))
    run=subprocess.run([python,str(source/'train.py'),'--data',str(data),'--out',str(out)],
                       env={**os.environ,'PYTHONUNBUFFERED':'1','CUBLAS_WORKSPACE_CONFIG':':4096:8'},timeout=3600)
    result['train_exit_code']=run.returncode
    (out/'source_manifest.json').write_text(json.dumps(manifest,indent=2))
    for p in source.iterdir():
        if p.suffix in ('.py','.json'):
            __import__('shutil').copy2(p,out/p.name)
    result['stage']='archiving'; (base/'pipeline_status.json').write_text(json.dumps(result,indent=2))
    archive=subprocess.run([python,str(source/'archive.py'),'--mode','models'],timeout=600)
    result['archive_exit_code']=archive.returncode
    result['stage']='complete' if run.returncode==0 and archive.returncode==0 else 'failed'
except Exception as error:
    result.update(stage='failed',error_type=type(error).__name__,error=str(error)[:1000])
finally:
    result['elapsed_seconds']=time.monotonic()-started
    (base/'pipeline_exit.json').write_text(json.dumps(result,indent=2))
    print(json.dumps(result),flush=True)
