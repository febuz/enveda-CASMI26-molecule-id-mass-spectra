"""Generate private CPU contract notebook from exact source, not local execution."""
import hashlib
import json
from pathlib import Path

here=Path(__file__).parent
out=here/'kaggle';out.mkdir(exist_ok=True)
sources={n:(here/n).read_text() for n in ('factory.py','forward_benchmark.py','verify_contract.py')}
sources['identities.py']=(here.parent/'v30_rich_restart_20261207/identities.py').read_text()
code='''import json, os, subprocess, sys
from pathlib import Path
sources=__SOURCES__
for name,text in sources.items():Path('/kaggle/working',name).write_text(text)
wheels=list(Path('/kaggle/input').rglob('rdkit-2026.3.3-*.whl'))
wheel=next(p for p in wheels if f'cp{sys.version_info.major}{sys.version_info.minor}-' in p.name)
subprocess.run([sys.executable,'-m','pip','install','--no-index','--no-deps','--target','/tmp/mass_factory_pinned',str(wheel)],check=True)
env={**os.environ,'PYTHONPATH':'/tmp/mass_factory_pinned:/kaggle/working','POLARS_MAX_THREADS':'2','OPENBLAS_NUM_THREADS':'1','OMP_NUM_THREADS':'2','PYTHONDONTWRITEBYTECODE':'1'}
subprocess.run([sys.executable,'/kaggle/working/verify_contract.py'],cwd='/kaggle/working',env=env,check=True)
'''.replace('__SOURCES__',repr(sources))
nb={'nbformat':4,'nbformat_minor':5,'metadata':{'kernelspec':{'display_name':'Python 3','language':'python','name':'python3'}},
    'cells':[{'cell_type':'code','id':'mass-factory-contract','metadata':{},'execution_count':None,'outputs':[],'source':code.splitlines(True)}]}
(out/'notebook.ipynb').write_text(json.dumps(nb))
(out/'kernel-metadata.json').write_text(json.dumps({'id':'develuse/casmi26-mass-factory-cpu-contract','title':'CASMI26 Mass Factory CPU Contract',
    'code_file':'notebook.ipynb','language':'python','kernel_type':'notebook','is_private':True,'enable_gpu':False,'enable_internet':False,
    'dataset_sources':['develuse/casmi26-ensemble-assets'],'competition_sources':[],'kernel_sources':[]},indent=2))
(out/'source_manifest.json').write_text(json.dumps({n:hashlib.sha256(s.encode()).hexdigest() for n,s in sources.items()},indent=2))
