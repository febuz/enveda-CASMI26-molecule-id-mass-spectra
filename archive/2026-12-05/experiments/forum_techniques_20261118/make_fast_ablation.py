"""Build an offline CPU ablation notebook; generate code locally, execute remotely."""
from pathlib import Path
import ast,hashlib,json
BASE=Path(__file__).parent;ROOT=BASE.parents[1];OLD=ROOT/'experiments/campaign_20261117'
folder=BASE/'kaggle/casmi26-forum-shortlist-fast-ablation';folder.mkdir(parents=True,exist_ok=True)
source="from pathlib import Path\nimport sys,subprocess,json,hashlib,shutil,importlib.metadata\nPROJECT=Path('/tmp/casmi26_forum_ablation');PROJECT.mkdir(exist_ok=True)\n"
for name,path in {'forum_shortlist_ablation.py':BASE/'forum_shortlist_fast_ablation.py','numeric_contract.py':OLD/'numeric_contract.py','fragment_contract.py':OLD/'fragment_contract.py','isolated_catalog_runtime.py':OLD/'isolated_catalog_runtime.py'}.items():
 text=path.read_text();ast.parse(text);source+=f"(PROJECT/{name!r}).write_text({text!r})\n"
source+=f"(PROJECT/'ablation_plan.json').write_text({(BASE/'ablation_plan.json').read_text()!r})\n"
source+='''INPUT=Path('/kaggle/input');PINNED=PROJECT/'pinned'
try:version=importlib.metadata.version('rdkit')
except importlib.metadata.PackageNotFoundError:version='0'
if tuple(map(int,version.split('.')))!=(2026,3,3):
    dirs=sorted({str(p.parent) for p in INPUT.rglob('rdkit-2026.3.3-*.whl')});assert dirs
    subprocess.run([sys.executable,'-m','pip','install','--no-index',*[x for d in dirs for x in ['--find-links',d]],'rdkit==2026.3.3','--no-deps','--target',str(PINNED)],check=True)
EXTERNAL=next(p.parent for p in INPUT.rglob('external_evaluation.json') if (p.parent/'inference/inference_features.parquet').exists())
BENCHMARK=next(INPUT.rglob('external_measured_queries.parquet')).parent
OUT=Path('/kaggle/working/forum_ablation');OUT.mkdir(exist_ok=True)
arguments=[x for key,value in [('external',EXTERNAL),('benchmark',BENCHMARK),('out',OUT),('plan',PROJECT/'ablation_plan.json')] for x in ['--'+key,str(value)]]
subprocess.run([sys.executable,str(PROJECT/'isolated_catalog_runtime.py'),'--worker',str(PROJECT/'forum_shortlist_ablation.py'),'--pinned',str(PINNED),
    '--extra-packages-json','["scipy"]','--timeout-seconds','3300','--args-json',json.dumps(arguments)],check=True,timeout=3400)
shutil.copyfile(PROJECT/'runtime_manifest.json',OUT/'runtime_manifest.json')
(OUT/'source_manifest.json').write_text(json.dumps({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in PROJECT.glob('*') if p.is_file()},indent=2))
print((OUT/'forum_ablation_report.json').read_text())
'''
ast.parse(source)
cells=[{'cell_type':'markdown','metadata':{},'source':['# CASMI26: one-change forum ablations\n',
'Compare eight declared variants independently against the same frozen top25 on332 previously observed DEVELOPMENT identities. This is not a fresh holdout or official score.\n',
'No training, test data or new models. Pure Polars/Arrow and RDKit in an isolated no-pandas CPU worker; no GPU quota.\n',
'Graph reranking uses only unlabeled query spectra and neighbours\' predicted candidates. A permuted-graph placebo, component bootstrap and all negative results are retained.\n',
'Noise tests hold the original baseline lists fixed, so they measure postprocessor sensitivity, not full-pipeline robustness. The candidate set cannot grow.\n']},
{'cell_type':'code','metadata':{},'execution_count':None,'outputs':[],'source':source.splitlines(True)}]
for c in cells:c['id']=hashlib.sha256(''.join(c['source']).encode()).hexdigest()[:12]
(folder/'notebook.ipynb').write_text(json.dumps({'nbformat':4,'nbformat_minor':5,'metadata':{'kernelspec':{'name':'python3','display_name':'Python 3','language':'python'}},'cells':cells},indent=1))
(folder/'kernel-metadata.json').write_text(json.dumps({'id':'develuse/casmi26-forum-shortlist-fast-ablation','title':'CASMI26 forum shortlist fast ablation','code_file':'notebook.ipynb','language':'python','kernel_type':'notebook','is_private':True,'enable_gpu':False,'enable_tpu':False,'enable_internet':False,'dataset_sources':['develuse/casmi26-ensemble-assets'],'kernel_sources':['develuse/casmi26-external-frozen-evaluation','develuse/casmi26-independent-spectra-benchmark'],'competition_sources':[]},indent=2))
print(folder)
