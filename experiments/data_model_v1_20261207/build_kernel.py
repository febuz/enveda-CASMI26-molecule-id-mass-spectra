"""Generate private CPU verification for the physical v1 contract."""
import json
from pathlib import Path
here=Path(__file__).parent;out=here/'kaggle';out.mkdir(exist_ok=True)
sources={n:(here/n).read_text() for n in ('validate.py','verify_contract.py','schema.json')}
code='''import os,subprocess,sys
from pathlib import Path
sources=__SOURCES__
for name,text in sources.items():Path('/kaggle/working',name).write_text(text)
env={**os.environ,'POLARS_MAX_THREADS':'2','OMP_NUM_THREADS':'2','OPENBLAS_NUM_THREADS':'1','PYTHONDONTWRITEBYTECODE':'1'}
subprocess.run([sys.executable,'/kaggle/working/verify_contract.py'],cwd='/kaggle/working',env=env,check=True)
'''.replace('__SOURCES__',repr(sources))
nb={'nbformat':4,'nbformat_minor':5,'metadata':{'kernelspec':{'display_name':'Python 3','language':'python','name':'python3'}},
    'cells':[{'cell_type':'code','id':'casmi-data-model-v1','metadata':{},'execution_count':None,'outputs':[],'source':code.splitlines(True)}]}
(out/'notebook.ipynb').write_text(json.dumps(nb))
(out/'kernel-metadata.json').write_text(json.dumps({'id':'develuse/casmi26-data-model-v1-contract','title':'CASMI26 Data Model V1 Contract',
    'code_file':'notebook.ipynb','language':'python','kernel_type':'notebook','is_private':True,'enable_gpu':False,'enable_internet':False,
    'dataset_sources':[],'competition_sources':[],'kernel_sources':[]},indent=2))
