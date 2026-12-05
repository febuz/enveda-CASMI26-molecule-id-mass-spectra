"""Bounded remote quantum labels and frozen-T4 embeddings, no local tests."""
from pathlib import Path
import ast,datetime,hashlib,json
BASE=Path(__file__).parent;ROOT=BASE.parents[1];OLD=ROOT/'experiments/campaign_20261117';RING=ROOT/'experiments/generalization_20261118'
def package(slug,s,kernels,gpu=False,internet=False,datasets=True):
    ast.parse(s);cells=[{'cell_type':'markdown','metadata':{},'source':['# '+slug.replace('-',' ')+'\n',
        'Physics-informed research, no guarantee of a medal. Actual ion descriptors are computed only for known training structures; query encoders read spectra only. Frozen source/identity/scaffold groups; no new confirmation inputs mounted.\n']},
        {'cell_type':'code','metadata':{},'execution_count':None,'outputs':[],'source':s.splitlines(True)}]
    for c in cells:c['id']=hashlib.sha256(''.join(c['source']).encode()).hexdigest()[:12]
    folder=BASE/'kaggle'/slug;folder.mkdir(parents=True,exist_ok=True)
    (folder/'notebook.ipynb').write_text(json.dumps({'nbformat':4,'nbformat_minor':5,'metadata':{'kernelspec':{'name':'python3','language':'python','display_name':'Python 3'},**({'accelerator':'GPU'} if gpu else {})},'cells':cells},indent=1))
    (folder/'kernel-metadata.json').write_text(json.dumps({'id':'develuse/'+slug,'title':slug.replace('-',' '),'code_file':'notebook.ipynb','language':'python','kernel_type':'notebook',
        'is_private':True,'enable_gpu':gpu,'enable_tpu':False,'enable_internet':internet,'dataset_sources':['develuse/casmi26-ensemble-assets'] if datasets else [],'competition_sources':[],'kernel_sources':kernels},indent=2));print(folder)

s="from pathlib import Path\nimport subprocess,sys,os,json,shutil,hashlib\nPROJECT=Path('/tmp/physics_quantum');PROJECT.mkdir(exist_ok=True)\n"
text=(BASE/'quantum_labels.py').read_text();ast.parse(text);s+=f"(PROJECT/'quantum_labels.py').write_text({text!r})\n"
s+='''INPUT=Path('/kaggle/input');PARENTS=next(INPUT.rglob('ring_router_measured_parents.parquet'))
OUT=Path('/kaggle/working/physics_quantum');OUT.mkdir(exist_ok=True)
subprocess.run([sys.executable,'-m','pip','install','--quiet','uv'],check=True);uv=shutil.which('uv');runtime=Path('/tmp/physics_quantum_runtime')
env={**os.environ,'OMP_NUM_THREADS':'2','OPENBLAS_NUM_THREADS':'2','MKL_NUM_THREADS':'2','CUDA_VISIBLE_DEVICES':''}
subprocess.run([uv,'venv','--python','3.11',str(runtime)],check=True,env=env);python=runtime/'bin/python'
subprocess.run([uv,'pip','install','--python',str(python),'numpy==1.26.4','polars==1.35.2','rdkit==2026.3.3','xtb==22.1','typing_extensions==4.15.0'],check=True,env=env)
subprocess.run([str(python),str(PROJECT/'quantum_labels.py'),'--parents',str(PARENTS),'--out',str(OUT)],check=True,env=env,timeout=3300)
(OUT/'source_manifest.json').write_text(json.dumps({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in PROJECT.glob('*.py')},indent=2))
'''
package('casmi26-ion-quantum-labels',s,['develuse/casmi26-ring-family-training-data'],internet=True,datasets=False)
s="from pathlib import Path\nimport subprocess,sys,os,json,hashlib\nPROJECT=Path('/tmp/physics_embeddings');PROJECT.mkdir(exist_ok=True)\n"
files={'encode_physics_spectra.py':BASE/'encode_physics_spectra.py','dreams_adapter.py':ROOT/'experiments/advanced_ml_20261116/dreams_adapter.py',
    'prepare_ring_router.py':RING/'prepare_ring_router.py','ring_ontology.py':RING/'ring_ontology.py',**{n:OLD/n for n in ['numeric_contract.py','fragment_contract.py','polars_catalogue_inference.py','isolated_catalog_runtime.py']}}
for n,p in files.items():
    text=p.read_text();ast.parse(text);s+=f"(PROJECT/{n!r}).write_text({text!r})\n"
s+='''INPUT=Path('/kaggle/input');PINNED=PROJECT/'pinned';dirs=sorted({str(p.parent) for p in INPUT.rglob('rdkit-2026.3.3-*.whl')});assert dirs
subprocess.run([sys.executable,'-m','pip','install','--no-index','--no-deps',*[x for d in dirs for x in ['--find-links',d]],'--target',str(PINNED),'rdkit==2026.3.3'],check=True)
PARENTS=next(INPUT.rglob('ring_router_measured_parents.parquet'));EXTRA=next(INPUT.rglob('eligible_existing_training_acquisitions.parquet'))
EXTERNAL=next(INPUT.rglob('external_measured_queries.parquet'));CONSUMED=next(INPUT.rglob('fresh_queries.parquet'));CHECKPOINT=next(INPUT.rglob('DreaMS_embedding_model_torchscript.pt'))
OUT=Path('/kaggle/working/physics_embeddings');OUT.mkdir(exist_ok=True)
arguments=[x for n,v in [('parents',PARENTS),('extra',EXTRA),('external',EXTERNAL),('consumed',CONSUMED),('checkpoint',CHECKPOINT),('out',OUT)] for x in ['--'+n,str(v)]]
packages=['scipy','torch','torchgen','functorch','nvidia','triton','sympy','mpmath','networkx','jinja2','markupsafe','filelock','fsspec','yaml','einops']
subprocess.run([sys.executable,str(PROJECT/'isolated_catalog_runtime.py'),'--worker',str(PROJECT/'encode_physics_spectra.py'),'--pinned',str(PINNED),'--extra-packages-json',json.dumps(packages),
    '--gpu','--timeout-seconds','1050','--args-json',json.dumps(arguments)],check=True,timeout=1100)
(OUT/'source_manifest.json').write_text(json.dumps({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in PROJECT.glob('*.py')},indent=2))
'''
package('casmi26-physics-regime-dreams-t4',s,['develuse/casmi26-ring-family-training-data','develuse/casmi26-ring-family-extra-data','develuse/casmi26-approved-model-preparation',
    'develuse/casmi26-independent-spectra-benchmark','develuse/casmi26-fresh-catalogue-confirmation'],gpu=True)
plan={'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'quantum_labels_sha256':hashlib.sha256((BASE/'quantum_labels.py').read_bytes()).hexdigest(),
    'embedding_worker_sha256':hashlib.sha256((BASE/'encode_physics_spectra.py').read_bytes()).hexdigest(),'quantum_parent_caps':{'train':512,'development':128,'validation':128},
    'quantum_targets':['positive-part atomic charge participation','heavy-bond-order response to explicit protonation','raw neutral charge-state energy curvature'],
    'quantum_scope':'GFN2-xTB single points at classical geometries, up to2 protomers; not BDE/PA/free energies or measured mechanisms',
    'learning':'Compare histogram controls with DreaMS/hybrid for quantum descriptor classes and ring families; probabilities from MS only; PySpark/SynapseML fits',
    'identification':'Development OOF with predicted-regime weighted experts; require a new frozen confirmation before any promotion',
    'new_locked_panels_used':False,'t4_timeout_seconds':1200,'final_gpu_reserve_seconds':12600,'gold_probability':None}
(BASE/'physics_router_plan.json').write_text(json.dumps(plan,indent=2))
