"""Generate private Kaggle CPU stereo-regression proof in a pandas-free venv."""
import json
from pathlib import Path

here = Path(__file__).parent
out = here / 'kaggle_contract'
out.mkdir(exist_ok=True)
sources = {str(Path('data_production_v1_20261208') / name): (here / name).read_text()
           for name in ('production.py', 'verify_production.py')}
sources.update({str(Path('data_model_v1_20261207') / name): (here.parent / 'data_model_v1_20261207' / name).read_text()
                for name in ('validate.py', 'schema.json')})
code = '''import os,subprocess,sys,venv,json
from pathlib import Path
sources=__SOURCES__
base=Path('/kaggle/working/experiments')
for name,text in sources.items():
    p=base/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text)
venv.EnvBuilder(with_pip=False).create('/tmp/casmi_stereo_isolated')
python='/tmp/casmi_stereo_isolated/bin/python'
subprocess.run([sys.executable,'-m','pip','--python',python,'install','--quiet','rdkit==2026.03.3','polars==1.36.1','pyarrow==22.0.0','numpy==2.2.6'],check=True)
env={**os.environ,'POLARS_MAX_THREADS':'2','OMP_NUM_THREADS':'2','OPENBLAS_NUM_THREADS':'1','PYTHONDONTWRITEBYTECODE':'1'}
result=subprocess.run([python,str(base/'data_production_v1_20261208/verify_production.py')],env=env,capture_output=True,text=True)
print(result.stdout);print(result.stderr)
result.check_returncode()
report=json.loads(result.stdout)
Path('/kaggle/working/chemical_regressions.json').write_text(json.dumps(report,indent=2))
freeze=subprocess.check_output([sys.executable,'-m','pip','--python',python,'freeze'],text=True)
Path('/kaggle/working/environment.txt').write_text(freeze)
assert 'pandas' not in freeze.lower()
'''.replace('__SOURCES__', repr(sources))
nb = dict(nbformat=4, nbformat_minor=5,
          metadata={'kernelspec': dict(display_name='Python 3', language='python', name='python3')},
          cells=[dict(cell_type='code', id='stereo-source-recovery', metadata={}, execution_count=None,
                      outputs=[], source=code.splitlines(True))])
(out / 'notebook.ipynb').write_text(json.dumps(nb))
(out / 'kernel-metadata.json').write_text(json.dumps(dict(id='develuse/casmi26-stereo-production-contract',
    title='CASMI26 Stereo Production Contract', code_file='notebook.ipynb', language='python', kernel_type='notebook',
    is_private=True, enable_gpu=False, enable_internet=True, dataset_sources=[], competition_sources=[], kernel_sources=[]), indent=2))
