"""Remote environment bootstrap: isolated venv, no inherited pandas/packages."""
import json
import os
from pathlib import Path
import subprocess
import sys
import venv

base = Path('/content/xce')
base.mkdir(exist_ok=True)
env = base/'env'
if not (env/'bin/python').exists():
    venv.EnvBuilder(with_pip=False).create(env)
python = str(env/'bin/python')
site = subprocess.check_output([python,'-c','import site; print(site.getsitepackages()[0])'],text=True).strip()
subprocess.run([sys.executable,'-m','pip','install','-q','--target',site,
                'numpy==2.2.6','polars==1.35.2','pyarrow==21.0.0','rdkit==2026.03.3',
                'kaggle==2.2.5','kagglesdk==0.1.38','requests','six'],check=True)
if Path('/root/.kaggle/access_token').exists():
    os.chmod('/root/.kaggle/access_token',0o600)
subprocess.run([python,'-c','import importlib.util; assert importlib.util.find_spec("pandas") is None; import polars,rdkit; print(polars.__version__,rdkit.__version__)'],check=True)
print(json.dumps({'python':python,'isolated_site':site,'pandas_available':False}),flush=True)
