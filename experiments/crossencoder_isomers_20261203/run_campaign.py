"""Local orchestration only. All data/model operations execute remotely."""
from datetime import datetime,timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tarfile
import tempfile
import time

BASE=Path(__file__).resolve().parent; ROOT=BASE.parents[1]
OUT=ROOT/'reports/crossencoder_isomers_20261203'; OUT.mkdir(parents=True,exist_ok=True)
CLI='/Users/develuse/bin/colab'
CONFIG='/private/tmp/casmi-crossencoder-colab-20261203.json'
PREP='codex-crossencoder-prep-20261203'; GPU='codex-crossencoder-gpu-20261203'
DEADLINE=time.monotonic()+75*60


def xce_colab_call(arguments,timeout=180,check=True):
    result=subprocess.run([CLI,'--config',CONFIG,*arguments],capture_output=True,text=True,timeout=timeout)
    if result.stdout: print(result.stdout[-1600:],flush=True)
    if result.stderr: print(result.stderr[-1200:],flush=True)
    if check and result.returncode: raise RuntimeError('Colab command failed: '+arguments[0])
    return result


def xce_remote_code(session,code,timeout=180):
    with tempfile.NamedTemporaryFile('w',suffix='.py',prefix='xce_control_',delete=False) as handle:
        handle.write(code); path=Path(handle.name)
    try: return xce_colab_call(['exec','-s',session,'-f',str(path),'--timeout',str(timeout)],timeout+30)
    finally: path.unlink(missing_ok=True)


def xce_wait_download(session,remote,local):
    while time.monotonic()<DEADLINE:
        result=xce_colab_call(['download','-s',session,remote,str(local)],timeout=120,check=False)
        if result.returncode==0 and local.exists(): return json.loads(local.read_text())
        print(json.dumps({'waiting_for':remote,'utc':datetime.now(timezone.utc).isoformat()}),flush=True)
        time.sleep(20)
    raise TimeoutError('Campaign deadline while awaiting remote receipt')


def xce_campaign():
    state={'issue':47,'started_utc':datetime.now(timezone.utc).isoformat(),'stage':'awaiting_preparation',
           'official_submission':False,'fresh_confirmation_opened':False}
    (OUT/'campaign_state.json').write_text(json.dumps(state,indent=2))
    audit=xce_wait_download(PREP,'/content/xce/prepared/preparation_audit.json',OUT/'preparation_audit.json')
    assert audit['train_evaluation_identity_overlap']==0 and audit['train_evaluation_row_overlap']==0
    assert audit['all_positive_negative_roles_in_frozen_allowed_corpus']
    assert not audit['fresh_phase3_labels_loaded']
    cpu=json.loads((OUT/'kaggle_cpu/xce_fixtures/fixtures.json').read_text()); assert cpu['status']=='passed'
    source_checks=json.loads((OUT/'kaggle_cpu_source_validation.json').read_text())
    assert all(source_checks['exact_source_checks'].values())
    bundle=OUT/'source.tar.gz'
    manifest={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in BASE.iterdir()
              if p.suffix in ('.py','.json','.rst') and p.name!='source_manifest.json'}
    (BASE/'source_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    with tarfile.open(bundle,'w:gz') as archive:
        for p in BASE.iterdir():
            if p.suffix in ('.py','.json','.rst'): archive.add(p,arcname=p.name)
    xce_colab_call(['upload','-s',PREP,str(bundle),'/content/xce/source.tar.gz'])
    xce_remote_code(PREP,"import tarfile\nwith tarfile.open('/content/xce/source.tar.gz') as a: a.extractall('/content/xce/src')\n")
    command=['/content/xce/env/bin/python','/content/xce/src/archive.py','--mode','prepared']
    supervisor="import subprocess,json\nfrom pathlib import Path\ntry:\n r=subprocess.run("+repr(command)+",timeout=600)\n record={'exit_code':r.returncode}\nexcept Exception as e:\n record={'exit_code':1,'error':str(e)}\nPath('/content/xce/prep_archive_exit.json').write_text(json.dumps(record))\n"
    xce_remote_code(PREP,"import subprocess\nfrom pathlib import Path\np=Path('/content/xce/archive_supervisor.py'); p.write_text("+repr(supervisor)+")\nsubprocess.Popen(['python3',str(p)],stdout=open('/content/xce/archive.log','w'),stderr=subprocess.STDOUT,start_new_session=True)\nprint('PREP_ARCHIVE_STARTED')\n")
    archive_exit=xce_wait_download(PREP,'/content/xce/prep_archive_exit.json',OUT/'prep_archive_exit.json')
    if archive_exit['exit_code']!=0:
        xce_colab_call(['download','-s',PREP,'/content/xce/archive.log',str(OUT/'prep_archive.log')],check=False)
        raise RuntimeError('Private prepared-asset archive failed')
    receipt=xce_wait_download(PREP,'/content/xce/prepared/archive_receipt.json',OUT/'prepared_archive_receipt.json')
    assert receipt['is_private'] and len(receipt['files_sha256_verified'])>=6
    xce_colab_call(['stop','-s',PREP]); state['stage']='allocating_gpu'
    (OUT/'campaign_state.json').write_text(json.dumps(state,indent=2))
    created=False
    try:
        xce_colab_call(['new','-s',GPU,'--gpu','T4'],timeout=600); created=True
        xce_remote_code(GPU,"from pathlib import Path\nPath('/content/xce/src').mkdir(parents=True,exist_ok=True)\nPath('/root/.kaggle').mkdir(exist_ok=True)\n")
        xce_colab_call(['upload','-s',GPU,'/Users/develuse/.kaggle/access_token','/root/.kaggle/access_token'])
        xce_colab_call(['upload','-s',GPU,str(bundle),'/content/xce/source.tar.gz'])
        xce_colab_call(['upload','-s',GPU,str(OUT/'kaggle_cpu/xce_fixtures/fixtures.json'),'/content/xce/kaggle_cpu_fixtures.json'])
        xce_remote_code(GPU,"import tarfile,subprocess,os\nwith tarfile.open('/content/xce/source.tar.gz') as a: a.extractall('/content/xce/src')\nos.chmod('/root/.kaggle/access_token',0o600)\nsubprocess.Popen(['python3','/content/xce/src/gpu_pipeline.py'],stdout=open('/content/xce/gpu_pipeline.log','w'),stderr=subprocess.STDOUT,start_new_session=True)\nprint('GPU_PIPELINE_STARTED')\n")
        state['stage']='gpu_pipeline_running'; state['gpu_session']=GPU
        (OUT/'campaign_state.json').write_text(json.dumps(state,indent=2))
        exit_receipt=xce_wait_download(GPU,'/content/xce/pipeline_exit.json',OUT/'pipeline_exit.json')
        for remote,name in [('/content/xce/gpu_pipeline.log','gpu_pipeline.log'),
                            ('/content/xce/out/result.json','colab_result.json'),
                            ('/content/xce/out/archive_receipt.json','models_archive_receipt.json'),
                            ('/content/xce/out/gpu_fixtures.json','colab_gpu_fixtures.json')]:
            xce_colab_call(['download','-s',GPU,remote,str(OUT/name)],check=False)
        if exit_receipt['stage']!='complete': raise RuntimeError('GPU pipeline did not complete; inspect exit and log')
        result=json.loads((OUT/'colab_result.json').read_text())
        assert result['official_submission'] is False and result['fresh_confirmation_opened'] is False
        state.update(stage='complete',decision=result['status'],result_file='reports/crossencoder_isomers_20261203/colab_result.json')
    finally:
        if created: xce_colab_call(['stop','-s',GPU],timeout=180,check=False)
    state['finished_utc']=datetime.now(timezone.utc).isoformat()
    (OUT/'campaign_state.json').write_text(json.dumps(state,indent=2)); print(json.dumps(state),flush=True)


if __name__=='__main__':
    try: xce_campaign()
    except Exception as error:
        failure={'stage':'failed','issue':47,'error':str(error),'utc':datetime.now(timezone.utc).isoformat(),
                 'official_submission':False}
        (OUT/'campaign_failure.json').write_text(json.dumps(failure,indent=2)); print(json.dumps(failure),flush=True)
        raise
