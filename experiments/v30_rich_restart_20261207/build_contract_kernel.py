"""Create an exact-source private Kaggle CPU verification notebook."""
import json
from pathlib import Path
HERE=Path(__file__).parent
OUT=HERE/'kaggle'
OUT.mkdir(exist_ok=True)
sources={name:(HERE/name).read_text() for name in ('retention.py','identities.py','query_context.py','source_annotations.py','verify_contract.py')}
code='''import json, os, subprocess, sys
from pathlib import Path
sources=__SOURCES__
for name, text in sources.items():Path('/kaggle/working',name).write_text(text)
wheels=list(Path('/kaggle/input').rglob('rdkit-2026.3.3-*.whl'))
wheel=next(p for p in wheels if f'cp{sys.version_info.major}{sys.version_info.minor}-' in p.name)
subprocess.run([sys.executable,'-m','pip','install','--no-index','--no-deps','--target','/kaggle/working/pinned',str(wheel)],check=True)
env={**os.environ,'PYTHONPATH':'/kaggle/working/pinned:/kaggle/working','POLARS_MAX_THREADS':'2','OPENBLAS_NUM_THREADS':'1'}
subprocess.run([sys.executable,'/kaggle/working/verify_contract.py'],env=env,check=True)
'''.replace('__SOURCES__',repr(sources))
(OUT/'notebook.ipynb').write_text(json.dumps({'nbformat':4,'nbformat_minor':5,'metadata':{'kernelspec':{'display_name':'Python 3','language':'python','name':'python3'}},'cells':[{'cell_type':'code','id':'v30-rich-retention','metadata':{},'execution_count':None,'outputs':[],'source':code.splitlines(True)}]}))
(OUT/'kernel-metadata.json').write_text(json.dumps({'id':'develuse/casmi26-v30-rich-retention-contract','title':'CASMI26 V30 Rich Retention Contract','code_file':'notebook.ipynb','language':'python','kernel_type':'notebook','is_private':True,'enable_gpu':False,'enable_internet':False,'dataset_sources':['develuse/casmi26-ensemble-assets','develuse/casmi26-v30-rich-readiness'],'competition_sources':[],'kernel_sources':[]},indent=2))
