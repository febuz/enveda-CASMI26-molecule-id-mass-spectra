"""Resume the frozen experiment from the verified private prepared dataset."""
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import tarfile
import time
import run_campaign as campaign

base=Path(__file__).resolve().parent; root=base.parents[1]; out=campaign.OUT
campaign.CONFIG='/private/tmp/casmi-crossencoder-colab-20261204.json'
campaign.GPU='codex-crossencoder-gpu-20261204'
gpu=campaign.GPU
manifest={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in base.iterdir()
          if p.suffix in ('.py','.json','.rst') and p.name!='source_manifest.json'}
(base/'source_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
bundle=out/'source_resume_20261204.tar.gz'
with tarfile.open(bundle,'w:gz') as archive:
    for p in base.iterdir():
        if p.suffix in ('.py','.json','.rst'): archive.add(p,arcname=p.name)
old_failure=out/'campaign_failure.json'
if old_failure.exists(): old_failure.replace(out/'campaign_failure_20261203.json')
state={'issue':47,'started_utc':datetime.now(timezone.utc).isoformat(),'stage':'gpu_pipeline_running',
       'gpu_session':gpu,'prepared_dataset':'develuse/casmi26-crossencoder-inputs-20261203/1',
       'frozen_training_config_unchanged':True,'official_submission':False,'fresh_confirmation_opened':False}
(out/'campaign_state.json').write_text(json.dumps(state,indent=2))
try:
    campaign.xce_colab_call(['upload','-s',gpu,str(bundle),'/content/xce/source.tar.gz'])
    campaign.xce_colab_call(['upload','-s',gpu,str(out/'kaggle_cpu/xce_fixtures/fixtures.json'),'/content/xce/kaggle_cpu_fixtures.json'])
    campaign.xce_remote_code(gpu,"import tarfile,subprocess,os\nwith tarfile.open('/content/xce/source.tar.gz') as a: a.extractall('/content/xce/src',filter='data')\nos.chmod('/root/.kaggle/access_token',0o600)\nsubprocess.Popen(['python3','/content/xce/src/gpu_pipeline.py'],stdout=open('/content/xce/gpu_pipeline.log','w'),stderr=subprocess.STDOUT,start_new_session=True)\nprint('GPU_PIPELINE_STARTED')\n")
    exit_receipt=campaign.xce_wait_download(gpu,'/content/xce/pipeline_exit.json',out/'pipeline_exit.json')
    for remote,name in [('/content/xce/gpu_pipeline.log','gpu_pipeline.log'),
                        ('/content/xce/out/result.json','colab_result.json'),
                        ('/content/xce/out/archive_receipt.json','models_archive_receipt.json'),
                        ('/content/xce/out/gpu_fixtures.json','colab_gpu_fixtures.json'),
                        ('/content/xce/prepared/archive_receipt.json','prepared_archive_receipt.json')]:
        campaign.xce_colab_call(['download','-s',gpu,remote,str(out/name)],check=False)
    assert exit_receipt['stage']=='complete',exit_receipt
    result=json.loads((out/'colab_result.json').read_text())
    state.update(stage='complete',decision=result['status'],finished_utc=datetime.now(timezone.utc).isoformat())
    (out/'campaign_state.json').write_text(json.dumps(state,indent=2))
except Exception as error:
    failure={**state,'stage':'failed','error':str(error),'utc':datetime.now(timezone.utc).isoformat()}
    (out/'campaign_failure.json').write_text(json.dumps(failure,indent=2))
    raise
finally:
    campaign.xce_colab_call(['stop','-s',gpu],timeout=180,check=False)
print(json.dumps(state),flush=True)
