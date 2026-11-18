"""Package candidate-based neural features; keep confirmation labels unopened."""
from pathlib import Path
import ast
import argparse
import json

BASE=Path(__file__).parent;ROOT=BASE.parents[1]
parser=argparse.ArgumentParser();parser.add_argument('--role',choices=['both','development','confirmation','stress'],default='both');args=parser.parse_args()
slug={'both':'casmi26-mist-ranking-input-preparation','development':'casmi26-mist-development-inputs','confirmation':'casmi26-mist-confirmation-inputs','stress':'casmi26-mist-stress-inputs'}[args.role]
folder=BASE/'kaggle'/slug;folder.mkdir(parents=True,exist_ok=True)
source="from pathlib import Path\nimport os,sys,subprocess,json,zipfile,hashlib,importlib.metadata,shutil\nWORK=Path('/kaggle/working');PROJECT=Path('/tmp/casmi26_mist_ranking_prep');PROJECT.mkdir(exist_ok=True)\n"
files={'prepare_mist_ranking_inputs.py':BASE/'prepare_mist_ranking_inputs.py',
       'isolated_catalog_runtime.py':BASE/'isolated_catalog_runtime.py',
       'chemistry_contract_adapter.py':ROOT/'experiments/campaign_20261116/chemistry_contract_adapter.py'}
for name,path in files.items():
    text=path.read_text();ast.parse(text);source+=f"(PROJECT/{name!r}).write_text({text!r})\n"
source+='''INPUT=next(Path('/kaggle/input').rglob('mist_artifact_manifest.json')).parent
manifest=json.loads((INPUT/'mist_artifact_manifest.json').read_text());item=next(i for i in manifest['files'] if i['name']=='mist_source.zip')
assert hashlib.file_digest((INPUT/'mist_source.zip').open('rb'),'sha256').hexdigest()==item['sha256']
SOURCE=Path('/tmp/casmi26_mist_ranking_publisher');SOURCE.mkdir(exist_ok=True)
with zipfile.ZipFile(INPUT/'mist_source.zip') as archive:
    for name in archive.namelist():assert (SOURCE/name).resolve().is_relative_to(SOURCE.resolve())
    archive.extractall(SOURCE)
MIST=next(SOURCE.iterdir())/'src';PINNED=PROJECT/'pinned'
try:version=importlib.metadata.version('rdkit')
except importlib.metadata.PackageNotFoundError:version='0'
if tuple(map(int,version.split('.')))!=(2026,3,3):
    dirs=sorted({str(p.parent) for p in Path('/kaggle/input').rglob('rdkit-2026.3.3-*.whl')})
    assert dirs
    subprocess.run([sys.executable,'-m','pip','install','--no-index',*[x for d in dirs for x in ['--find-links',d]],'rdkit==2026.3.3','--no-deps','--target',str(PINNED)],check=True)
OUT=WORK/'mist_ranking_inputs';OUT.mkdir(exist_ok=True)
arguments=['--out',str(OUT)]
'''
source+='role='+repr(args.role)+'\n'
source+='''arguments+=['--role',role]
if role in ('both','development'):
    DEVELOPMENT=next(Path('/kaggle/input').rglob('ranking_quality_report.json')).parent
    QUERIES=next(Path('/kaggle/input').rglob('external_measured_queries.parquet'))
    arguments+=['--development',str(DEVELOPMENT),'--queries',str(QUERIES)]
if role in ('both','confirmation','stress'):
    CONFIRMATION=next(Path('/kaggle/input').rglob('fresh_queries.parquet')).parent
    arguments+=['--confirmation',str(CONFIRMATION)]
subprocess.run([sys.executable,str(PROJECT/'isolated_catalog_runtime.py'),'--worker',str(PROJECT/'prepare_mist_ranking_inputs.py'),'--pinned',str(PINNED),'--extra-packages-json','["mist","h5py"]','--timeout-seconds','12000','--args-json',json.dumps(arguments)],check=True,timeout=12400,env={**os.environ,'PYTHONPATH':str(MIST)})
shutil.copyfile(PROJECT/'runtime_manifest.json',OUT/'runtime_manifest.json')
(OUT/'source_manifest.json').write_text(json.dumps({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in PROJECT.glob('*.py')},indent=2))
print((OUT/'mist_ranking_preparation_report.json').read_text())
'''
ast.parse(source)
nb={'nbformat':4,'nbformat_minor':5,'metadata':{'kernelspec':{'display_name':'Python 3','name':'python3','language':'python'}},
    'cells':[{'cell_type':'markdown','metadata':{},'source':['# Neural ranking input preparation\n','External332 becomes development. Fresh128 stays sealed. Query observations and candidate structures only; no query truth formula or fingerprint labels.\n']},
             {'cell_type':'code','metadata':{},'execution_count':None,'outputs':[],'source':source.splitlines(True)}]}
(folder/'notebook.ipynb').write_text(json.dumps(nb,indent=1))
kernels=['develuse/casmi26-msg-model-artifact-preparation']
if args.role in ('both','development'):kernels+=['develuse/casmi26-expanded-catalogue-ranking','develuse/casmi26-independent-spectra-benchmark']
if args.role in ('both','confirmation','stress'):kernels+=['develuse/casmi26-fresh-catalogue-confirmation']
title={'both':'CASMI26 MIST ranking input preparation','development':'CASMI26 MIST development inputs','confirmation':'CASMI26 MIST confirmation inputs','stress':'CASMI26 MIST stress inputs'}[args.role]
(folder/'kernel-metadata.json').write_text(json.dumps({'id':'develuse/'+slug,'title':title,
    'code_file':'notebook.ipynb','language':'python','kernel_type':'notebook','is_private':True,'enable_gpu':False,'enable_tpu':False,'enable_internet':False,
    'dataset_sources':['develuse/casmi26-ensemble-assets'],
    'kernel_sources':kernels,
    'competition_sources':[]},indent=2))
print(json.dumps({'folder':str(folder),'remote_prerequisites':'expanded ranking and fresh confirmation must both complete before push'}))
