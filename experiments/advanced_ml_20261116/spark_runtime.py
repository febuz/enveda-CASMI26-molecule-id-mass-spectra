"""Bootstrap a pinned REMOTE-only Spark runtime and stop its entire process group."""
from pathlib import Path
import argparse,hashlib,json,os,shutil,signal,subprocess,sys,tarfile,time,urllib.request

def main():
    p=argparse.ArgumentParser();p.add_argument('--backend',required=True);p.add_argument('--ablation',required=True,type=Path)
    p.add_argument('--out',required=True,type=Path);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    assert Path('/kaggle/working').exists() or Path('/content').exists() or os.environ.get('DEEPNOTE_PROJECT_ID'), 'Remote notebooks only'
    runtime=Path('/tmp/casmi26_spark_runtime');runtime.mkdir(exist_ok=True)
    subprocess.run([sys.executable,'-m','pip','install','--quiet','uv'],check=True)
    uv=shutil.which('uv');assert uv
    env={**os.environ,'UV_CACHE_DIR':str(runtime/'cache'),'UV_PYTHON_INSTALL_DIR':str(runtime/'python'),
         'SPARK_LOCAL_IP':'127.0.0.1','CUDA_VISIBLE_DEVICES':'','OPENBLAS_NUM_THREADS':'2','OMP_NUM_THREADS':'2'}
    python=runtime/'venv/bin/python'
    if not python.exists():
        subprocess.run([uv,'venv','--python','3.11',str(runtime/'venv')],check=True,env=env)
        packages=['setuptools==70.3.0','numpy==1.26.4','polars==1.35.2','pyarrow==19.0.1','lightgbm==4.6.0','scikit-learn==1.6.1',
                  'pyspark==3.5.3','synapseml==1.1.3','h2o_pysparkling_3.5==3.46.0.6.post1','h2o==3.46.0.6']
        subprocess.run([uv,'pip','install','--python',str(python),*packages],check=True,env=env)
    for parent in Path('/usr/lib/jvm').glob('*17*'):
        if (parent/'bin/java').exists():env['JAVA_HOME']=str(parent);break
    if not env.get('JAVA_HOME') or '17' not in env['JAVA_HOME']:
        jdk=runtime/'jdk17';jdk.mkdir(exist_ok=True)
        homes=list(jdk.glob('*/bin/java'))
        if not homes:
            url='https://api.adoptium.net/v3/assets/latest/17/hotspot?architecture=x64&image_type=jdk&os=linux&vendor=eclipse'
            with urllib.request.urlopen(url,timeout=60) as response:assets=json.load(response)
            package=assets[0]['binary']['package'];archive=runtime/'jdk17.tar.gz'
            urllib.request.urlretrieve(package['link'],archive)
            assert hashlib.file_digest(archive.open('rb'),'sha256').hexdigest()==package['checksum']
            (runtime/'jdk_manifest.json').write_text(json.dumps(package,indent=2))
            with tarfile.open(archive) as t:t.extractall(jdk,filter='data')
            archive.unlink();homes=list(jdk.glob('*/bin/java'))
        assert homes,'Java 17 extraction failed'
        env['JAVA_HOME']=str(homes[0].parents[1])
    env['PATH']=env['JAVA_HOME']+'/bin'+os.pathsep+env.get('PATH','')
    env['PYSPARK_PYTHON']=str(python);env['PYSPARK_DRIVER_PYTHON']=str(python)
    worker=Path(__file__).parent/'spark_candidate_test.py'
    args=[str(python),str(worker),'--backend',a.backend,'--ablation',str(a.ablation),'--out',str(a.out)]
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
