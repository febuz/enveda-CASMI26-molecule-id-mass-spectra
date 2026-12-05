"""Remote-only pinned environment for the same Kaggle/Colab Spark session worker."""
from pathlib import Path
import hashlib,json,os,shutil,subprocess,sys,time

PACKAGES=['setuptools==70.3.0','jdk4py==17.0.9.2','numpy==1.26.4',
          'polars==1.35.2','pyarrow==19.0.1','pyspark==3.5.3']


def prepare(root):
    assert Path('/kaggle/working').exists() or Path('/content').exists(),'Remote notebook runtime required'
    start=time.monotonic();root=Path(root);root.mkdir(parents=True,exist_ok=True)
    subprocess.run([sys.executable,'-m','pip','install','-q','uv'],check=True)
    uv=shutil.which('uv'); assert uv
    env={**os.environ,'UV_CACHE_DIR':str(root/'cache'),'UV_PYTHON_INSTALL_DIR':str(root/'python'),
         'SPARK_LOCAL_IP':'127.0.0.1','OMP_NUM_THREADS':'2','OPENBLAS_NUM_THREADS':'2'}
    python=root/'venv/bin/python'
    if not python.exists(): subprocess.run([uv,'venv','--python','3.11',str(root/'venv')],check=True,env=env)
    subprocess.run([uv,'pip','install','--python',str(python),*PACKAGES],check=True,env=env)
    java=subprocess.check_output([str(python),'-c','from jdk4py import JAVA_HOME; print(JAVA_HOME)'],env=env,text=True).strip()
    env.update(JAVA_HOME=java,PYSPARK_PYTHON=str(python),PYSPARK_DRIVER_PYTHON=str(python))
    env['PATH']=java+'/bin'+os.pathsep+env.get('PATH','')
    assert (Path(java)/'bin/java').is_file()
    proof={'packages':PACKAGES,'bootstrap_seconds':time.monotonic()-start,
           'python':str(python),'java_home':java,'pandas_allowed_in_worker':False,'gpu_requested':False}
    (root/'bootstrap_report.json').write_text(json.dumps(proof,indent=2))
    print(json.dumps(proof),flush=True)
    return python,env
