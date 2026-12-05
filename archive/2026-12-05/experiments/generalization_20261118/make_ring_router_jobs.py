"""Two remote modules: curate grouped data, then fit/calibrate with PySpark."""
from pathlib import Path
import ast,datetime,hashlib,json
BASE=Path(__file__).parent;ROOT=BASE.parents[1];OLD=ROOT/'experiments/campaign_20261117'
def package(slug,files,code,kernels,competition=False,internet=False):
    setup="from pathlib import Path\nimport sys,subprocess,json,hashlib\nPROJECT=Path('/tmp/"+slug+"');PROJECT.mkdir(exist_ok=True)\n"
    for n,p in files.items():
        text=p.read_text();ast.parse(text);setup+=f"(PROJECT/{n!r}).write_text({text!r})\n"
    setup+=code;ast.parse(setup)
    cells=[{'cell_type':'markdown','metadata':{},'source':['# '+slug.replace('-',' ')+'\n',
        'Separate experimental branch. Predict ring-family probabilities from measured spectra; query target structures/scaffold labels never enter model features. No new strict256 or older locked augmentation panel is mounted.\n',
        'Parent/scaffold groups stay together. Training-only noise is marked synthetic. Classification results are not CASMI MRR or an official score. Polars/Arrow/Parquet -> PySpark/SynapseML, no pandas or GPU.\n']},
        {'cell_type':'code','metadata':{},'execution_count':None,'outputs':[],'source':setup.splitlines(True)}]
    for c in cells:c['id']=hashlib.sha256(''.join(c['source']).encode()).hexdigest()[:12]
    folder=BASE/'kaggle'/slug;folder.mkdir(exist_ok=True)
    (folder/'notebook.ipynb').write_text(json.dumps({'nbformat':4,'nbformat_minor':5,'metadata':{'kernelspec':{'name':'python3','language':'python','display_name':'Python 3'}},'cells':cells},indent=1))
    (folder/'kernel-metadata.json').write_text(json.dumps({'id':'develuse/'+slug,'title':slug.replace('-',' '),'code_file':'notebook.ipynb','language':'python','kernel_type':'notebook','is_private':True,
        'enable_gpu':False,'enable_tpu':False,'enable_internet':internet,'dataset_sources':['develuse/casmi26-ensemble-assets'],
        'competition_sources':['enveda-CASMI26-molecule-id-mass-spectra'] if competition else [],'kernel_sources':kernels},indent=2));print(folder)

files={n:BASE/n for n in ['ring_ontology.py','prepare_ring_router.py']}
files.update({n:OLD/n for n in ['numeric_contract.py','fragment_contract.py','polars_catalogue_inference.py','isolated_catalog_runtime.py']})
code=f"(PROJECT/'reserved_public_identity_hashes.json').write_text({(OLD/'reserved_public_identity_hashes.json').read_text()!r})\n"
code+='''INPUT=Path('/kaggle/input');PINNED=PROJECT/'pinned'
dirs=sorted({str(p.parent) for p in INPUT.rglob('rdkit-2026.3.3-*.whl')});assert dirs
subprocess.run([sys.executable,'-m','pip','install','--no-index','--no-deps',*[x for d in dirs for x in ['--find-links',d]],'--target',str(PINNED),'rdkit==2026.3.3'],check=True)
TRAIN=next(INPUT.rglob('train.parquet'));PRIOR=next(INPUT.rglob('external_labels.parquet')).parent;CONSUMED=next(INPUT.rglob('sealed_fresh_labels.parquet')).parent
OUT=Path('/kaggle/working/ring_data');OUT.mkdir(exist_ok=True)
arguments=[x for n,v in [('train',TRAIN),('prior',PRIOR),('consumed',CONSUMED),('out',OUT)] for x in ['--'+n,str(v)]]
subprocess.run([sys.executable,str(PROJECT/'isolated_catalog_runtime.py'),'--worker',str(PROJECT/'prepare_ring_router.py'),'--pinned',str(PINNED),
    '--extra-packages-json','["scipy"]','--timeout-seconds','1800','--args-json',json.dumps(arguments)],check=True,timeout=1850)
(OUT/'source_manifest.json').write_text(json.dumps({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in PROJECT.glob('*.py')},indent=2))
'''
package('casmi26-ring-family-training-data',files,code,['develuse/casmi26-independent-spectra-benchmark','develuse/casmi26-fresh-catalogue-confirmation'],competition=True)
files={'train_ring_router.py':BASE/'train_ring_router.py','spark_runtime.py':ROOT/'experiments/advanced_ml_20261116/spark_runtime.py'}
code='''INPUT=Path('/kaggle/input');DATA=next(INPUT.rglob('ring_data_report.json')).parent
OUT=Path('/kaggle/working/ring_router');OUT.mkdir(exist_ok=True)
subprocess.run([sys.executable,str(PROJECT/'spark_runtime.py'),'--backend','synapse','--ablation',str(DATA),'--out',str(OUT),'--worker','train_ring_router.py'],check=True,timeout=1500)
(OUT/'source_manifest.json').write_text(json.dumps({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in PROJECT.glob('*.py')},indent=2))
'''
package('casmi26-ring-family-synapse-router',files,code,['develuse/casmi26-ring-family-training-data'],internet=True)
plan={'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'ontology_worker_sha256':hashlib.sha256((BASE/'ring_ontology.py').read_bytes()).hexdigest(),
    'data_worker_sha256':hashlib.sha256((BASE/'prepare_ring_router.py').read_bytes()).hexdigest(),'training_worker_sha256':hashlib.sha256((BASE/'train_ring_router.py').read_bytes()).hexdigest(),
    'classification_variants':['metadata_shape','spectral_histograms'],'temperatures':[.7,1.,1.5,2.,3.],'selection':'Minimum development logloss, then one separate scaffold validation; no MRR or new strict256 use.',
    'new_branch_only':True,'training_parent_pool':'Subset of original14032 pool; entire8448 augmentation superset and consumed/public held identities excluded',
    'maximum_per_role_family':{'train':384,'development':96,'validation':96},'training_noise_repeats':1,'gpu_requested':False,'external_data_used_in_this_pilot':False}
(BASE/'ring_router_plan.json').write_text(json.dumps(plan,indent=2))
