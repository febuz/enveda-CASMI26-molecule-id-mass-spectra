from pathlib import Path
import ast,json
BASE=Path(__file__).parent;folder=BASE/'kaggle/casmi26-ranking-stage-profile';folder.mkdir(parents=True,exist_ok=True)
source="from pathlib import Path\nimport sys,subprocess,json,importlib.metadata\nPROJECT=Path('/tmp/casmi26_stage_profile');PROJECT.mkdir(exist_ok=True)\n"
for name in ['profile_ranking_cost.py','numeric_contract.py','fragment_contract.py','polars_catalogue_inference.py','isolated_catalog_runtime.py']:
    text=(BASE/name).read_text();ast.parse(text);source+=f"(PROJECT/{name!r}).write_text({text!r})\n"
source+='''PINNED=PROJECT/'pinned'
try:version=importlib.metadata.version('rdkit')
except importlib.metadata.PackageNotFoundError:version='0'
if tuple(map(int,version.split('.')))!=(2026,3,3):
    dirs=sorted({str(p.parent) for p in Path('/kaggle/input').rglob('rdkit-2026.3.3-*.whl')})
    subprocess.run([sys.executable,'-m','pip','install','--no-index',*[x for d in dirs for x in ['--find-links',d]],'rdkit==2026.3.3','--no-deps','--target',str(PINNED)],check=True)
CATALOG=next(Path('/kaggle/input').rglob('label_blind_generation_manifest.json')).parent
QUERIES=next(Path('/kaggle/input').rglob('external_measured_queries.parquet'))
OUT=Path('/kaggle/working/stage_profile');OUT.mkdir(exist_ok=True)
arguments=['--catalog',str(CATALOG),'--queries',str(QUERIES),'--out',str(OUT)]
subprocess.run([sys.executable,str(PROJECT/'isolated_catalog_runtime.py'),'--worker',str(PROJECT/'profile_ranking_cost.py'),'--pinned',str(PINNED),'--extra-packages-json','["scipy"]','--timeout-seconds','600','--args-json',json.dumps(arguments)],check=True,timeout=650)
print((OUT/'stage_profile.json').read_text())
'''
ast.parse(source)
(folder/'notebook.ipynb').write_text(json.dumps({'nbformat':4,'nbformat_minor':5,'metadata':{'kernelspec':{'name':'python3','display_name':'Python 3','language':'python'}},'cells':[
    {'cell_type':'markdown','metadata':{},'source':['# Label-blind ranking cost profile\n','Four fixed query windows × up to64 hashed candidates. Measure chemical normalization and feature costs separately; no quality selection.\n']},
    {'cell_type':'code','metadata':{},'execution_count':None,'outputs':[],'source':source.splitlines(True)}]},indent=1))
(folder/'kernel-metadata.json').write_text(json.dumps({'id':'develuse/casmi26-ranking-stage-profile','title':'CASMI26 ranking stage profile','code_file':'notebook.ipynb',
    'language':'python','kernel_type':'notebook','is_private':True,'enable_gpu':False,'enable_tpu':False,'enable_internet':False,
    'dataset_sources':['develuse/casmi26-ensemble-assets'],'kernel_sources':['develuse/casmi26-candidate-coverage-dilution-audit','develuse/casmi26-independent-spectra-benchmark'],'competition_sources':[]},indent=2))
print(folder)
