"""Offline, fixed small soft-routing ablation using the frozen class model."""
from pathlib import Path
import ast,hashlib,json,datetime
BASE=Path(__file__).parent;ROOT=BASE.parents[1];OLD=ROOT/'experiments/campaign_20261117';slug='casmi26-ring-family-routing-ablation'
s="from pathlib import Path\nimport sys,subprocess,json,hashlib\nPROJECT=Path('/tmp/ring_route_ablation');PROJECT.mkdir(exist_ok=True)\n"
files={n:BASE/n for n in ['ring_ontology.py','prepare_ring_router.py','ring_routing_ablation.py']};files.update({n:OLD/n for n in ['numeric_contract.py','fragment_contract.py','polars_catalogue_inference.py','isolated_catalog_runtime.py']})
for n,p in files.items():
    text=p.read_text();ast.parse(text);s+=f"(PROJECT/{n!r}).write_text({text!r})\n"
s+='''INPUT=Path('/kaggle/input');PINNED=PROJECT/'pinned'
dirs=sorted({str(p.parent) for p in INPUT.rglob('rdkit-2026.3.3-*.whl')});assert dirs
subprocess.run([sys.executable,'-m','pip','install','--no-index','--no-deps',*[x for d in dirs for x in ['--find-links',d]],'--target',str(PINNED),'rdkit==2026.3.3'],check=True)
MODEL=next(INPUT.rglob('frozen_ring_router.json')).parent;PARENTS=next(INPUT.rglob('ring_data_report.json')).parent;CACHE=next(INPUT.rglob('structure_cache_manifest.json')).parent
EXTERNAL=next(INPUT.rglob('external_measured_queries.parquet')).parent;EXPANDED=next(INPUT.rglob('ranking_quality_report.json')).parent;CONSUMED=next(INPUT.rglob('sealed_fresh_labels.parquet')).parent
OUT=Path('/kaggle/working/ring_routing');OUT.mkdir(exist_ok=True)
arguments=[x for n,v in [('model',MODEL),('parents',PARENTS),('cache',CACHE),('external',EXTERNAL),('expanded',EXPANDED),('consumed',CONSUMED),('out',OUT)] for x in ['--'+n,str(v)]]
subprocess.run([sys.executable,str(PROJECT/'isolated_catalog_runtime.py'),'--worker',str(PROJECT/'ring_routing_ablation.py'),'--pinned',str(PINNED),
    '--extra-packages-json','["scipy","lightgbm"]','--timeout-seconds','1800','--args-json',json.dumps(arguments)],check=True,timeout=1850)
(OUT/'source_manifest.json').write_text(json.dumps({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in PROJECT.glob('*.py')},indent=2))
''';ast.parse(s)
cells=[{'cell_type':'markdown','metadata':{},'source':['# Ring-family soft routing: measured identification contribution\n',
    'Frozen classifier,8 prespecified consistency variants and8 family-probability permutations. Query class comes only from measured spectra. Candidate structures may be classified; unknown-query true classes are never used. All460 identities are consumed development, not new confirmation. No new strict256 inputs, fitting, GPU or pandas.\n']},
    {'cell_type':'code','metadata':{},'execution_count':None,'outputs':[],'source':s.splitlines(True)}]
for c in cells:c['id']=hashlib.sha256(''.join(c['source']).encode()).hexdigest()[:12]
folder=BASE/'kaggle'/slug;folder.mkdir(exist_ok=True)
(folder/'notebook.ipynb').write_text(json.dumps({'nbformat':4,'nbformat_minor':5,'metadata':{'kernelspec':{'name':'python3','language':'python','display_name':'Python 3'}},'cells':cells},indent=1))
(folder/'kernel-metadata.json').write_text(json.dumps({'id':'develuse/'+slug,'title':slug.replace('-',' '),'code_file':'notebook.ipynb','language':'python','kernel_type':'notebook',
    'is_private':True,'enable_gpu':False,'enable_tpu':False,'enable_internet':False,'dataset_sources':['develuse/casmi26-ensemble-assets'],'competition_sources':[],
    'kernel_sources':['develuse/casmi26-ring-family-synapse-router','develuse/casmi26-ring-family-training-data','develuse/casmi26-canonical-structure-cache',
        'develuse/casmi26-independent-spectra-benchmark','develuse/casmi26-expanded-catalogue-ranking','develuse/casmi26-fresh-catalogue-confirmation']},indent=2))
(BASE/'ring_routing_ablation_plan.json').write_text(json.dumps({'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'worker_sha256':hashlib.sha256((BASE/'ring_routing_ablation.py').read_bytes()).hexdigest(),
    'kinds':['raw','prior_corrected'],'nominal_weights':[.25,.5],'protect_prefix':[0,1],'confidence':'1-normalized class entropy','tie_policy':'Average class score ranks',
    'unknown_query_truth_used':False,'development_cohorts':[332,128],'fresh_panel_mounted':False,'selection':'Strict positive worst-cohort MRR delta, net top1 loss<=1 and no worse than the paired placebo in either cohort; development only'},indent=2));print(folder)
