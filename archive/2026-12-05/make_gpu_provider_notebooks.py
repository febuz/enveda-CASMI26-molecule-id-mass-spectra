"""Generate self-contained remote notebooks without running code locally."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).parent
REPO=Path('/Users/develuse/Kaggle/CASMI/CASMI2026')

def cell(kind, text):
    c={'cell_type':kind,'metadata':{},'source':text.splitlines(True),'id':hashlib.sha256(text.encode()).hexdigest()[:12]}
    if kind=='code':c.update(execution_count=None,outputs=[])
    return c

def notebook(cells):
    return {'nbformat':4,'nbformat_minor':5,'metadata':{'kernelspec':{'display_name':'Python 3','language':'python','name':'python3'},'accelerator':'GPU'},'cells':cells}

writer="from pathlib import Path\nimport os,sys,json,subprocess\nWORK=Path('/kaggle/working') if Path('/kaggle/working').exists() else Path('/content/casmi26_gpu') if Path('/content').exists() else Path.cwd()/'casmi26_gpu'\nWORK.mkdir(exist_ok=True)\nPROJECT=WORK/'project';PROJECT.mkdir(exist_ok=True)\n"
for name,p in [('dreams_adapter.py',REPO/'src/dreams_adapter.py'),('gpu_provider_validation.py',ROOT/'gpu_provider_validation.py')]:
    writer+=f"(PROJECT/{name!r}).write_text({p.read_text()!r})\n"

title='''# CASMI26: Colab / Deepnote GPU validation

For the narrated batch/precision matrix and both Spark engines, use
[the comprehensive notebook](https://colab.research.google.com/github/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/main/notebooks/casmi26_advanced_ml_gpu_pyspark_polars.ipynb).
This file is the short fixture parity check.

Use a free GPU runtime when available. This notebook does not purchase compute,
train on test labels, or submit to the competition. It downloads the publisher's
SHA-pinned DreaMS checkpoint on the REMOTE runtime and reads our private Kaggle
fixture plus CPU reference there. No datasets or weights return to the laptop.

Set KAGGLE_API_TOKEN in Colab Secrets (notebook access enabled) or Deepnote
environment secrets. Never paste credentials in a cell. In Colab select
Runtime → Change runtime type → GPU. If no GPU is assigned, the notebook stops.
Kaggle stays the final execution/competition test platform.
'''
setup='''import importlib.util
missing=[name for name in ['kaggle','six','pyarrow','polars'] if importlib.util.find_spec(name) is None]
if missing: subprocess.run([sys.executable,'-m','pip','install','--quiet',*missing],check=True)
import torch
assert torch.cuda.is_available(), 'Select a GPU runtime first. No GPU test has run.'
if not os.environ.get('KAGGLE_API_TOKEN'):
 try:
  from google.colab import userdata
  os.environ['KAGGLE_API_TOKEN']=userdata.get('KAGGLE_API_TOKEN')
 except Exception as exc:
  raise RuntimeError('Provide KAGGLE_API_TOKEN through provider Secrets; do not paste a token in notebook code.') from None
assert os.environ.get('KAGGLE_API_TOKEN'), 'Missing Kaggle secret'
from kaggle.api.kaggle_api_extended import KaggleApi
api=KaggleApi();api.authenticate()
DATA=WORK/'inputs';DATA.mkdir(exist_ok=True)
api.dataset_download_file('develuse/casmi26-ensemble-assets','parity_fixture.parquet',path=str(DATA),quiet=True)
import zipfile
for archive in DATA.glob('*.zip'):
 with zipfile.ZipFile(archive) as z:z.extractall(DATA)
REFERENCE=DATA/'cpu_reference';REFERENCE.mkdir(exist_ok=True)
api.kernels_output('develuse/casmi26-gpu-provider-cpu-reference',path=str(REFERENCE),
                   file_pattern=r'(^|/)(fixture_embeddings.npy|gpu_provider_report.json)$',quiet=True)
REFERENCE=next(REFERENCE.rglob('gpu_provider_report.json')).parent
print('GPU assigned:',torch.cuda.get_device_name(0))
'''
download='''import requests,hashlib
from_url='https://huggingface.co/roman-bushuiev/DreaMS/resolve/c81a62766b10dd1d39fcda3edec5ef88623e5f6b/DreaMS_embedding_model_torchscript.pt'
CHECKPOINT=DATA/'DreaMS_embedding_model_torchscript.pt'
expected='df69866990b194b27d5497e440f87f6ceca568ee512e7c22cb1f278721376f0c'
if not CHECKPOINT.exists() or hashlib.file_digest(CHECKPOINT.open('rb'),'sha256').hexdigest()!=expected:
 with requests.get(from_url,stream=True,timeout=120) as r:
  r.raise_for_status()
  with CHECKPOINT.open('wb') as f:
   for block in r.iter_content(8*1024*1024):
    if block:f.write(block)
assert hashlib.file_digest(CHECKPOINT.open('rb'),'sha256').hexdigest()==expected
subprocess.run([sys.executable,str(PROJECT/'gpu_provider_validation.py'),'--fixture',str(next(DATA.rglob('parity_fixture.parquet'))),'--checkpoint',str(CHECKPOINT),'--reference',str(REFERENCE),'--device','cuda','--out',str(WORK/'gpu_validation')],check=True)
print((WORK/'gpu_validation/gpu_provider_report.json').read_text())
'''
export='''# Small evidence only; weights and spectra stay on the remote runtime.
report=WORK/'gpu_validation/gpu_provider_report.json'
try:
 from google.colab import files
 files.download(str(report))
except ImportError:
 print('Save this small evidence file from the provider:',report)
'''
out=ROOT/'notebooks';out.mkdir(exist_ok=True)
gpu_nb=notebook([cell('markdown',title),cell('code',writer),cell('code',setup),cell('code',download),cell('code',export)])
(out/'casmi26_colab_deepnote_gpu_validation.ipynb').write_text(json.dumps(gpu_nb,indent=1))
cpu_code=writer+'''INPUT=Path('/kaggle/input')
fixture=next(INPUT.rglob('parity_fixture.parquet'))
checkpoint=next(INPUT.rglob('DreaMS_embedding_model_torchscript.pt'))
subprocess.run([sys.executable,str(PROJECT/'gpu_provider_validation.py'),'--fixture',str(fixture),'--checkpoint',str(checkpoint),'--device','cpu','--out',str(WORK/'cpu_reference')],check=True)
print((WORK/'cpu_reference/gpu_provider_report.json').read_text())
'''
folder=ROOT/'kaggle/casmi26-gpu-provider-cpu-reference';folder.mkdir(parents=True,exist_ok=True)
cpu_nb=notebook([cell('markdown','# Kaggle CPU reference for external GPU parity\n\nFrozen model, fixed fixture and identical validation source. CPU only; no training or competition submission.'),cell('code',cpu_code)])
cpu_nb['metadata'].pop('accelerator',None)
(folder/'notebook.ipynb').write_text(json.dumps(cpu_nb,indent=1))
(folder/'kernel-metadata.json').write_text(json.dumps({'id':'develuse/casmi26-gpu-provider-cpu-reference','title':'CASMI26 GPU provider CPU reference','code_file':'notebook.ipynb','language':'python','kernel_type':'notebook','is_private':True,'enable_gpu':False,'enable_tpu':False,'enable_internet':False,'dataset_sources':['develuse/casmi26-ensemble-assets'],'kernel_sources':['develuse/casmi26-approved-model-preparation'],'competition_sources':[]},indent=2))
print(out/'casmi26_colab_deepnote_gpu_validation.ipynb')
