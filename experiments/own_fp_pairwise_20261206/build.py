"""Private bounded GPU notebook for a distinct, CPU-contracted pairwise objective."""
import hashlib,json,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
BASE=ROOT/'experiments/own_engine2_recovery_20261205'
original=json.loads((BASE/'kaggle/casmi26-engine2-ranker-20261205/notebook.ipynb').read_text())
setup=''.join(original['cells'][1]['source']).split('\n',1)[1].split('prepared=list(')[0]
setup=setup.replace('engine2_ranker_source','own_pairwise_source').replace('engine2_ranker_env','own_pairwise_env')
setup=setup.replace(",'lightgbm==4.6.0'",'')
files={str(p.relative_to(BASE)):p.read_text() for p in [BASE/'runtime_contract.py',BASE/'vendor/fpmodel.py',
 BASE/'vendor/NOTICE',BASE/'vendor/LICENSE-SOURCE',*sorted((BASE/'recovered_prepare').iterdir())] if p.is_file()}
files['pairwise.py']=(HERE/'pairwise.py').read_text()
hashes={name:hashlib.sha256(value.encode()).hexdigest() for name,value in files.items()}
contract=json.loads((HERE/'cpu_contract_report.json').read_text())
assert contract['status']=='pass' and contract['source_sha256']==hashes['pairwise.py']
setup+='''
import os
os.environ.update(OMP_NUM_THREADS='4',OPENBLAS_NUM_THREADS='4',MKL_NUM_THREADS='4',PYTHONDONTWRITEBYTECODE='1')
expected=SOURCE_HASHES
for name,digest in expected.items():assert hashlib.sha256((src/name).read_bytes()).hexdigest()==digest,name
subprocess.run([python,'-c',"import importlib.util,torch;assert importlib.util.find_spec('pandas') is None;assert torch.cuda.is_available();print('PAIR_GPU',torch.cuda.get_device_name(),torch.cuda.device_count(),flush=True)"],check=True)
prepared=list(pathlib.Path('/kaggle/input').rglob('preparation_receipt.json'));assert len(prepared)==1,prepared
models=list(pathlib.Path('/kaggle/input').rglob('single.pt'));assert len(models)==1,models
for name,digest in PARENT_HASHES.items():
 with (models[0].parent/name).open('rb') as stream:assert hashlib.file_digest(stream,'sha256').hexdigest()==digest,name
with prepared[0].open('rb') as stream:assert hashlib.file_digest(stream,'sha256').hexdigest()=='e9238d5b78b4b64ebc6db9fdb3dda63e28363512887612634b3daf770b72702c'
pathlib.Path('/kaggle/working/pairwise_exact_inputs.json').write_text(json.dumps({'sources':expected,'parents':PARENT_HASHES,'cpu_contract_passed':True},indent=2))
subprocess.run([python,str(src/'pairwise.py'),'--prepared',str(prepared[0].parent),'--models',str(models[0].parent),'--out','/kaggle/working/own_pairwise_models'],check=True,timeout=3400)
'''.replace('SOURCE_HASHES',repr(hashes)).replace('PARENT_HASHES',repr({'single.pt':'b584d4a55de58b33b0a24335b0d57ad1a2bdd15204a0844cf1fae68f7a64b266','merged.pt':'3861cc0c8a9f01bc44b950bef787b3d37e569bb11262213293fadacd21471ffc'}))
code='FILES='+repr(files)+'\n'+setup;compile(code,'pairwise_notebook','exec')
nb={'nbformat':4,'nbformat_minor':5,'metadata':{'kernelspec':{'display_name':'Python 3','language':'python','name':'python3'}},
 'cells':[{'cell_type':'markdown','metadata':{},'source':'# Own FP pairwise mass-hard-negative finetuning\nPrivate research, TRAIN only; fixed DEV, holdout closed. No submission. New loss variant, not a repeated baseline campaign.'},
 {'cell_type':'code','metadata':{},'execution_count':None,'outputs':[],'source':code}]}
p=HERE/'kaggle/casmi26-own-fp-pairwise-20261206';p.mkdir(parents=True,exist_ok=True)
(p/'notebook.ipynb').write_text(json.dumps(nb,indent=1)+'\n')
meta={'id':'develuse/casmi26-own-fp-pairwise-20261206','title':'CASMI26 Own FP Pairwise 20261206','code_file':'notebook.ipynb','language':'python','kernel_type':'notebook','is_private':True,'enable_gpu':True,'enable_internet':True,'dataset_sources':[],
 'kernel_sources':['develuse/casmi26-own-fp-prepare-20261204','develuse/casmi26-full-own-fp-training-20261205'],'competition_sources':[]}
(p/'kernel-metadata.json').write_text(json.dumps(meta,indent=2)+'\n')
manifest={'source_commit_before_build':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),'source_hashes':hashes,
 'notebook_sha256':hashlib.sha256((p/'notebook.ipynb').read_bytes()).hexdigest(),'cpu_contract':contract,
 'max_session_seconds':3600,'trainer_deadline_seconds':3300,'gpu_hours_budget_max':2.0,'parent_training_kernel':'develuse/casmi26-full-own-fp-training-20261205/2','official_submission':False}
(p/'build_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');print(json.dumps({'folder':str(p),'notebook_sha256':manifest['notebook_sha256'],'source':hashes['pairwise.py']}))
