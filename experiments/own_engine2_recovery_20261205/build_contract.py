"""Generate one small CPU contract notebook; never launches training/submission."""
from pathlib import Path
import ast, json, hashlib

ROOT=Path(__file__).resolve().parents[2]; HERE=Path(__file__).resolve().parent
files={str(p.relative_to(HERE)):p.read_text() for p in [HERE/'runtime_contract.py',HERE/'train.py',HERE/'test_contract.py',
       HERE/'vendor/fpmodel.py',*sorted((HERE/'recovered_prepare').iterdir())] if p.is_file()}
reference=ROOT/'reports/team_reintegration_20261205/v39s/embedded/numeric_contract.py'
node=next(n for n in ast.parse(reference.read_text()).body if isinstance(n,ast.FunctionDef) and n.name=='identity')
files['reference_identity.py']='from functools import lru_cache\nfrom rdkit import Chem\nfrom rdkit.Chem.MolStandardize import rdMolStandardize\nTAUT=rdMolStandardize.TautomerEnumerator()\nKNOWN_IDENTITIES={}\n'+ast.unparse(node)+'\n'
setup='''import pathlib,subprocess,sys,venv,importlib.util,json,hashlib
src=pathlib.Path('/tmp/engine2_contract_source');src.mkdir(exist_ok=True)
for name,text in FILES.items():
 p=src/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text)
env=pathlib.Path('/tmp/engine2_contract_env');venv.EnvBuilder(with_pip=False).create(env)
python=str(env/'bin/python')
site=pathlib.Path(subprocess.check_output([python,'-c','import site;print(site.getsitepackages()[0])'],text=True).strip())
subprocess.run([sys.executable,'-m','pip','install','-q','--target',str(site),'numpy==2.2.6','polars==1.35.2','pyarrow==21.0.0','rdkit==2026.03.3'],check=True)
for package in ['torch','functorch','torchgen','triton','nvidia','filelock','typing_extensions','sympy','mpmath','networkx','jinja2','markupsafe','fsspec','packaging']:
 spec=importlib.util.find_spec(package)
 if spec is None:continue
 if spec.submodule_search_locations:
  locations=list(spec.submodule_search_locations);assert len(locations)==1,(package,locations);target=pathlib.Path(locations[0]);link=site/package
 else:target=pathlib.Path(spec.origin);link=site/target.name
 if not link.exists():link.symlink_to(target,target_is_directory=target.is_dir())
subprocess.run([python,str(src/'test_contract.py')],check=True,timeout=600)
pathlib.Path('/kaggle/working/engine2_contract_source_hashes.json').write_text(json.dumps({k:hashlib.sha256(v.encode()).hexdigest() for k,v in FILES.items()},indent=2))
'''
slug='casmi26-engine2-contract-20261205';out=HERE/'kaggle'/slug;out.mkdir(parents=True,exist_ok=True)
nb={'nbformat':4,'nbformat_minor':5,'metadata':{'kernelspec':{'display_name':'Python 3','language':'python','name':'python3'}},'cells':[
 {'cell_type':'markdown','metadata':{},'source':'# Engine2 CPU contracts\nActual own prepared-data schema and tiny random model software checks. No quality result, holdout selection, trained weights or competition submission.'},
 {'cell_type':'code','metadata':{},'execution_count':None,'outputs':[],'source':'FILES='+repr(files)+'\n'+setup}]}
(out/'notebook.ipynb').write_text(json.dumps(nb,indent=1)+'\n')
(out/'kernel-metadata.json').write_text(json.dumps({'id':'develuse/'+slug,'title':'CASMI26 Engine2 Contract 20261205','code_file':'notebook.ipynb','language':'python','kernel_type':'notebook','is_private':True,'enable_gpu':False,'enable_internet':True,'dataset_sources':[],'kernel_sources':['develuse/casmi26-own-fp-prepare-20261204'],'competition_sources':[]},indent=2))
(out/'build_manifest.json').write_text(json.dumps({'builder':'codex','purpose':'CPU software contracts only','notebook_sha256':hashlib.sha256((out/'notebook.ipynb').read_bytes()).hexdigest(),'source_hashes':{k:hashlib.sha256(v.encode()).hexdigest() for k,v in files.items()},'reference_identity_module_sha256':hashlib.sha256(reference.read_bytes()).hexdigest(),'gpu_training_launched':False,'official_submission':False},indent=2))
print('built',out)
