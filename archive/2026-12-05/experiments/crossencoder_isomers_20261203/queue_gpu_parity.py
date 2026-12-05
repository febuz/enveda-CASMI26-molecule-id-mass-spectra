"""Historical replay source; new launches disabled by owner GPU budget instruction."""
raise SystemExit(
    'GPU replay disabled: owner requires distinct full model versions only; '
    'no intermediate-stage or duplicate Colab/Kaggle notebook runs.'
)
from datetime import datetime,timezone
import json
from pathlib import Path
import time
from kaggle.api.kaggle_api_extended import KaggleApi

base=Path(__file__).resolve().parent; root=base.parents[1]
out=root/'reports/crossencoder_isomers_20261203'; deadline=time.monotonic()+90*60
while time.monotonic()<deadline:
    failure=out/'campaign_failure.json'; state=out/'campaign_state.json'
    if failure.exists(): raise RuntimeError('Campaign failed; do not queue invalid GPU replay')
    if state.exists() and json.loads(state.read_text())['stage']=='complete': break
    time.sleep(20)
else: raise TimeoutError('No completed Colab campaign within watcher budget')
assert (out/'models_archive_receipt.json').exists()
directory=base/'kaggle/casmi26-crossencoder-gpu-parity-20261203'; directory.mkdir(parents=True,exist_ok=True)
source=base.joinpath('parity.py').read_text()
code='''from pathlib import Path
import subprocess,sys,os,json
root=Path('/kaggle/input')
data=next(root.rglob('arrays.npz')).parent
matches=[]
for p in root.rglob('result.json'):
    r=json.loads(p.read_text())
    if r.get('experiment')=='crossencoder_isomers_20261203': matches.append(p.parent)
assert len(matches)==1
models=matches[0]
subprocess.run([sys.executable,str(models/'bootstrap.py')],check=True,timeout=300)
subprocess.run([sys.executable,str(models/'enable_torch.py')],check=True,timeout=120)
runner=Path('/kaggle/working/parity.py')
'''
code+='runner.write_text('+repr(source)+')\n'
code+='subprocess.run(["/content/xce/env/bin/python",str(runner),"--data",str(data),"--models",str(models),"--out","/kaggle/working/xce_parity"],check=True,timeout=1800,env={**os.environ,"PYTHONPATH":str(models)})\n'
notebook={'nbformat':4,'nbformat_minor':5,'metadata':{'kernelspec':{'display_name':'Python 3','language':'python','name':'python3'}},'cells':[{'cell_type':'code','metadata':{},'execution_count':None,'outputs':[],'source':code.splitlines(keepends=True)}]}
(directory/'notebook.ipynb').write_text(json.dumps(notebook,indent=1)+'\n')
slug='develuse/casmi26-crossencoder-gpu-parity-20261203'
metadata={'id':slug,'title':'casmi26 crossencoder gpu parity 20261203','code_file':'notebook.ipynb',
          'language':'python','kernel_type':'notebook','is_private':True,'enable_gpu':True,'enable_internet':True,
          'dataset_sources':['develuse/casmi26-crossencoder-inputs-20261203','develuse/casmi26-crossencoder-models-20261203'],
          'competition_sources':[],'kernel_sources':[]}
(directory/'kernel-metadata.json').write_text(json.dumps(metadata,indent=2)+'\n')
api=KaggleApi(); api.authenticate()
response=api.kernels_push(str(directory),timeout='2400',acc='NvidiaTeslaT4')
receipt={'kernel':slug,'push':json.loads(str(response)),'recorded_utc':datetime.now(timezone.utc).isoformat(),
         'quality_confirmation':False,'official_submission':False}
(out/'gpu_parity_push.json').write_text(json.dumps(receipt,indent=2)); print(json.dumps(receipt),flush=True)
