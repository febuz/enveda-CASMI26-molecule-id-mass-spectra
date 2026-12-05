"""Build a private CPU retrieval notebook; --push submits the frozen source only."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess

base=Path(__file__).resolve().parent; root=base.parents[1]
parser=argparse.ArgumentParser(); parser.add_argument('--push',action='store_true')
args=parser.parse_args()
slug='develuse/casmi26-iceberg-atlas-retrieve-20261204'
directory=base/'kaggle/casmi26-iceberg-atlas-retrieve-20261204'; directory.mkdir(parents=True,exist_ok=True)
source=(base/'retrieve.py').read_text(); config=(base/'config.json').read_text()
source_hash=hashlib.sha256(source.encode()).hexdigest()
code='from pathlib import Path\nimport hashlib,json,subprocess,sys\n'
code+="work=Path('/kaggle/working/atlas_retrieval'); work.mkdir(exist_ok=True)\n"
code+='(work/"retrieve.py").write_text('+repr(source)+')\n'
code+='(work/"config.json").write_text('+repr(config)+')\n'
code+='assert hashlib.sha256((work/"retrieve.py").read_bytes()).hexdigest()=='+repr(source_hash)+'\n'
execution='''# Consuming cell: retrieval source is fully embedded in atlas_retrieval_source above.
# Replication notebook: develuse/casmi26-iceberg-atlas-retrieve-20261204/1
# Exact per-formula URLs and SHA-256 values are in atlas_output/retrieval_receipt.json.
# Raw MGF files stay in these private outputs; no labels, training or quality scoring.
subprocess.run([sys.executable,'-I','-S',str(work/'retrieve.py'),
                '--config',str(work/'config.json'),'--out','/kaggle/working/atlas_output'],
               check=True,timeout=600)
'''
cells=[{'cell_type':'markdown','id':'atlas_provenance','metadata':{},'source':[
       '# Reproducible permitted ICEBERG PubChem atlas retrieval\n',
       'Issue #54; fixed two-formula CPU smoke. Public predicted spectra; authors report NIST23-trained ICEBERG2.1, distinct from MassSpecGym checkpoints. No CASMI quality claim.\n'] }]
for identifier,text in [('atlas_retrieval_source',code),('atlas_smoke_execute',execution)]:
    cells.append({'cell_type':'code','id':identifier,'metadata':{},'execution_count':None,
                  'outputs':[],'source':text.splitlines(keepends=True)})
notebook={'nbformat':4,'nbformat_minor':5,'metadata':{'kernelspec':{'display_name':'Python 3',
          'language':'python','name':'python3'}},'cells':cells}
(directory/'notebook.ipynb').write_text(json.dumps(notebook,indent=1)+'\n')
metadata={'id':slug,'title':'casmi26 iceberg atlas retrieve 20261204','code_file':'notebook.ipynb',
          'language':'python','kernel_type':'notebook','is_private':True,'enable_gpu':False,
          'enable_internet':True,'dataset_sources':[],'competition_sources':[],'kernel_sources':[]}
(directory/'kernel-metadata.json').write_text(json.dumps(metadata,indent=2)+'\n')
if args.push:
    assert not subprocess.check_output(['git','status','--porcelain','--',str(base)],cwd=root,text=True).strip(),'Publish source before remote execution'
    from kaggle.api.kaggle_api_extended import KaggleApi
    api=KaggleApi(); api.authenticate()
    receipt={'kernel':slug,'push':json.loads(str(api.kernels_push(str(directory),timeout='900'))),
             'source_sha256':source_hash,'config_sha256':hashlib.sha256(config.encode()).hexdigest(),
             'notebook_sha256':hashlib.sha256((directory/'notebook.ipynb').read_bytes()).hexdigest(),
             'git_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=root,text=True).strip(),
             'recorded_utc':datetime.now(timezone.utc).isoformat(),'official_submission':False}
    out=root/'reports/atlas_retrieval_20261204'; out.mkdir(parents=True,exist_ok=True)
    (out/'push.json').write_text(json.dumps(receipt,indent=2)+'\n'); print(json.dumps(receipt),flush=True)
