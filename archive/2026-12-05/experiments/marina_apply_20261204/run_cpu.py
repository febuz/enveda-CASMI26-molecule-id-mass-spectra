"""Local orchestration only; data remains remote. Own CPU runtime is always stopped."""
from datetime import datetime,timezone
import json,os,subprocess,tarfile,time
from pathlib import Path

BASE=Path(__file__).resolve().parent; ROOT=BASE.parents[1]
OUT=ROOT/'reports/marina_apply_20261204';OUT.mkdir(parents=True,exist_ok=True)
CLI='/Users/develuse/bin/colab';CONFIG='/private/tmp/casmi-marina-colab-20261204.json'
SESSION='codex-marina-cpu-20261204'; deadline=time.monotonic()+120*60

def marina_colab(args,timeout=180,check=True):
    r=subprocess.run([CLI,'--config',CONFIG,*args],text=True,capture_output=True,timeout=timeout)
    if check and r.returncode:raise RuntimeError('Colab '+args[0]+': '+r.stderr[-800:])
    return r


if __name__=='__main__':
    state={'status':'STARTING','session':SESSION,'gpu_used':False,'started_utc':datetime.now(timezone.utc).isoformat()}
    created=False
    try:
        assert not subprocess.check_output(['git','status','--porcelain','--',str(BASE)],cwd=ROOT,text=True).strip(),'Publish source first'
        bundle=OUT/'source.tar.gz'
        with tarfile.open(bundle,'w:gz') as archive:
            for p in BASE.iterdir():
                if p.suffix in ('.py','.rst','.json'):archive.add(p,arcname=p.name)
            archive.add(ROOT/'experiments/crossencoder_isomers_20261203/bootstrap.py',arcname='bootstrap.py')
        marina_colab(['new','-s',SESSION]);created=True
        setup=OUT/'setup.py';setup.write_text("from pathlib import Path\nPath('/content/marina/src').mkdir(parents=True,exist_ok=True)\nPath('/root/.kaggle').mkdir(exist_ok=True)\nprint('DIRECTORIES_READY')\n")
        marina_colab(['exec','-s',SESSION,'-f',str(setup),'--timeout','90'],timeout=120)
        marina_colab(['upload','-s',SESSION,str(bundle),'/content/marina/source.tar.gz'])
        marina_colab(['upload','-s',SESSION,str(Path.home()/'.kaggle/access_token'),'/root/.kaggle/access_token'])
        launch=OUT/'launch.py';launch.write_text("import tarfile,subprocess,os\nos.chmod('/root/.kaggle/access_token',0o600)\nwith tarfile.open('/content/marina/source.tar.gz') as a:a.extractall('/content/marina/src',filter='data')\np=subprocess.Popen(['python3','/content/marina/src/pipeline.py'],stdout=open('/content/marina/pipeline.log','w'),stderr=subprocess.STDOUT,start_new_session=True)\nprint('CPU_WORKER_PID',p.pid)\n")
        result=marina_colab(['exec','-s',SESSION,'-f',str(launch),'--timeout','90'],timeout=120)
        print(result.stdout[-1000:],flush=True)
        state['status']='CPU_PREPARING';(OUT/'state.json').write_text(json.dumps(state,indent=2)+'\n')
        while time.monotonic()<deadline:
            r=marina_colab(['download','-s',SESSION,'/content/marina/exit.json',str(OUT/'exit.json')],timeout=120,check=False)
            if not r.returncode and (OUT/'exit.json').exists():break
            time.sleep(30)
        else:raise TimeoutError('Remote CPU campaign time limit')
        for remote,name in [('pipeline.log','pipeline.log'),('asset/marina_provenance.json','marina_provenance.json'),
                            ('asset/contracts.json','contracts.json'),('applied/marina_application.json','marina_application.json'),
                            ('archive_receipt.json','archive_receipt.json')]:
            marina_colab(['download','-s',SESSION,'/content/marina/'+remote,str(OUT/name)],check=False)
        result=json.loads((OUT/'exit.json').read_text());assert result['status']=='COMPLETE',result
        state['status']='COMPLETE'
    except Exception as error:
        state.update(status='FAILED',error=str(error));raise
    finally:
        if created:marina_colab(['stop','-s',SESSION],check=False)
        state['finished_utc']=datetime.now(timezone.utc).isoformat()
        (OUT/'state.json').write_text(json.dumps(state,indent=2)+'\n')
    print(json.dumps(state),flush=True)
