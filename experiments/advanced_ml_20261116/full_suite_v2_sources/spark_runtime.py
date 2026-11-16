"""Bootstrap a pinned REMOTE-only Spark runtime and stop its entire process group."""
from pathlib import Path
import argparse,hashlib,json,os,shutil,signal,subprocess,sys,tarfile,time,urllib.request

def main():
    p=argparse.ArgumentParser();p.add_argument('--backend',required=True);p.add_argument('--ablation',required=True,type=Path)
    p.add_argument('--out',required=True,type=Path)
    p.add_argument('--worker',default='spark_candidate_test.py')
    p.add_argument('--extra-args-json',default='[]')
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    assert Path('/kaggle/working').exists() or Path('/content').exists() or os.environ.get('DEEPNOTE_PROJECT_ID'), 'Remote notebooks only'
    runtime=Path('/tmp/casmi26_spark_runtime');runtime.mkdir(exist_ok=True)
    subprocess.run([sys.executable,'-m','pip','install','--quiet','uv'],check=True)
    uv=shutil.which('uv');assert uv
    env={**os.environ,'UV_CACHE_DIR':str(runtime/'cache'),'UV_PYTHON_INSTALL_DIR':str(runtime/'python'),
         'SPARK_LOCAL_IP':'127.0.0.1','CUDA_VISIBLE_DEVICES':'','OPENBLAS_NUM_THREADS':'2','OMP_NUM_THREADS':'2'}
    python=runtime/'venv/bin/python'
    if not python.exists():
        subprocess.run([uv,'venv','--python','3.11',str(runtime/'venv')],check=True,env=env)
        packages=['setuptools==70.3.0','jdk4py==17.0.9.2','numpy==1.26.4','polars==1.35.2','pyarrow==19.0.1','lightgbm==4.6.0','scikit-learn==1.6.1',
                  'pyspark==3.5.3','synapseml==1.1.3','h2o_pysparkling_3.5==3.46.0.6.post1','h2o==3.46.0.6']
        subprocess.run([uv,'pip','install','--python',str(python),*packages],check=True,env=env)
    # A pinned PyPI JDK avoids the Adoptium API, which returned HTTP 403 on Kaggle.
    installed=subprocess.check_output([str(python),'-c','from jdk4py import JAVA_HOME; print(JAVA_HOME)'],env=env,text=True).strip()
    env['JAVA_HOME']=installed
    assert (Path(installed)/'bin/java').exists(),'Pinned JDK was not installed'
    (runtime/'jdk_manifest.json').write_text(json.dumps({'distribution':'jdk4py','version':'17.0.9.2',
        'linux_x86_64_wheel_sha256':'d9e5235e110182b9291ea09da413309b19dcf12d104d9aa3624abe210e593d7c',
        'java_home':installed},indent=2))
    if a.backend=='sparkling':
        # Sparkling's REST client uses this JDK package; explicitly export it on Java 17.
        flag='--add-exports=java.base/sun.net.www.protocol.http=ALL-UNNAMED'
        env['JAVA_TOOL_OPTIONS']=(env.get('JAVA_TOOL_OPTIONS','')+' '+flag).strip()
    env['PATH']=env['JAVA_HOME']+'/bin'+os.pathsep+env.get('PATH','')
    env['PYSPARK_PYTHON']=str(python);env['PYSPARK_DRIVER_PYTHON']=str(python)
    assert Path(a.worker).name==a.worker,'Worker must be a sibling script'
    worker=Path(__file__).parent/a.worker
    args=[str(python),str(worker),'--backend',a.backend,'--ablation',str(a.ablation),'--out',str(a.out)]
    extra=json.loads(a.extra_args_json)
    assert isinstance(extra,list) and all(isinstance(v,str) for v in extra)
    args.extend(extra)
    started=time.monotonic();proc=None
    try:
        proc=subprocess.Popen(args,env=env,start_new_session=True)
        code=proc.wait(timeout=1200)
        if code:raise RuntimeError('Spark worker failed with exit '+str(code)+'; see backend_report.json')
    finally:
        if proc is not None:
            try:os.killpg(proc.pid,signal.SIGTERM)
            except ProcessLookupError:pass
        (a.out/'process_cleanup.json').write_text(json.dumps({'worker_pid':proc.pid if proc else None,
            'own_process_group_termination_requested':True,'seconds':time.monotonic()-started,'gpu_requested':False},indent=2))

if __name__=='__main__':main()
