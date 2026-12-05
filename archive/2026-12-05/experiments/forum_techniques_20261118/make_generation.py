"""Package a separate follow-up: generation coverage, not MRR."""
from pathlib import Path
import ast,hashlib,json
BASE=Path(__file__).parent;ROOT=BASE.parents[1];OLD=ROOT/'experiments/campaign_20261117'
folder=BASE/'kaggle/casmi26-forum-parent-generation';folder.mkdir(parents=True,exist_ok=True)
source="from pathlib import Path\nimport sys,subprocess,json,hashlib,shutil,importlib.metadata\nPROJECT=Path('/tmp/casmi26_forum_generation');PROJECT.mkdir(exist_ok=True)\n"
for name,path in {'forum_parent_generation.py':BASE/'forum_parent_generation.py','numeric_contract.py':OLD/'numeric_contract.py','isolated_catalog_runtime.py':OLD/'isolated_catalog_runtime.py'}.items():
 text=path.read_text();ast.parse(text);source+=f"(PROJECT/{name!r}).write_text({text!r})\n"
source+=f"(PROJECT/'generation_plan.json').write_text({(BASE/'generation_plan.json').read_text()!r})\n"
source+='''INPUT=Path('/kaggle/input');PINNED=PROJECT/'pinned'
try:version=importlib.metadata.version('rdkit')
except importlib.metadata.PackageNotFoundError:version='0'
if tuple(map(int,version.split('.')))!=(2026,3,3):
    dirs=sorted({str(p.parent) for p in INPUT.rglob('rdkit-2026.3.3-*.whl')});assert dirs
    subprocess.run([sys.executable,'-m','pip','install','--no-index',*[x for d in dirs for x in ['--find-links',d]],'rdkit==2026.3.3','--no-deps','--target',str(PINNED)],check=True)
EXTERNAL=next(p.parent for p in INPUT.rglob('external_evaluation.json') if (p.parent/'inference/inference_features.parquet').exists())
BENCHMARK=next(INPUT.rglob('external_measured_queries.parquet')).parent
OUT=Path('/kaggle/working/parent_generation');OUT.mkdir(exist_ok=True)
arguments=[x for key,value in [('external',EXTERNAL),('benchmark',BENCHMARK),('out',OUT),('plan',PROJECT/'generation_plan.json')] for x in ['--'+key,str(value)]]
subprocess.run([sys.executable,str(PROJECT/'isolated_catalog_runtime.py'),'--worker',str(PROJECT/'forum_parent_generation.py'),'--pinned',str(PINNED),
    '--extra-packages-json','["scipy"]','--timeout-seconds','3300','--args-json',json.dumps(arguments)],check=True,timeout=3400)
shutil.copyfile(PROJECT/'runtime_manifest.json',OUT/'runtime_manifest.json')
(OUT/'source_manifest.json').write_text(json.dumps({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in PROJECT.glob('*') if p.is_file()},indent=2))
print((OUT/'generation_report.json').read_text())
'''
ast.parse(source)
cells=[{'cell_type':'markdown','metadata':{},'source':['# More parents or more diverse parents?\n',
'Four source-inspired, predeclared generation settings on64 hash-selected reused development molecules. No actual test or sealed confirmation.\n',
'Generation coverage is a separate question from ranking: no MRR gain is claimed in this experiment. Molecules are sanitized, formula-preserving and mass-consistent; no target formula or target structure enters generation.\n']},
{'cell_type':'code','metadata':{},'execution_count':None,'outputs':[],'source':source.splitlines(True)}]
for c in cells:c['id']=hashlib.sha256(''.join(c['source']).encode()).hexdigest()[:12]
(folder/'notebook.ipynb').write_text(json.dumps({'nbformat':4,'nbformat_minor':5,'metadata':{'kernelspec':{'name':'python3','display_name':'Python 3','language':'python'}},'cells':cells},indent=1))
(folder/'kernel-metadata.json').write_text(json.dumps({'id':'develuse/casmi26-forum-parent-generation','title':'CASMI26 forum parent generation','code_file':'notebook.ipynb','language':'python','kernel_type':'notebook','is_private':True,'enable_gpu':False,'enable_tpu':False,'enable_internet':False,'dataset_sources':['develuse/casmi26-ensemble-assets'],'kernel_sources':['develuse/casmi26-external-frozen-evaluation','develuse/casmi26-independent-spectra-benchmark'],'competition_sources':[]},indent=2))
print(folder)
