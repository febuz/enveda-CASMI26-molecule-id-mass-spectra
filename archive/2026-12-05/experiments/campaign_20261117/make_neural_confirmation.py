"""Package one-shot frozen confirmation; run only after selection COMPLETE."""
from pathlib import Path
import ast,json
BASE=Path(__file__).parent;folder=BASE/'kaggle/casmi26-mist-frozen-confirmation';folder.mkdir(parents=True,exist_ok=True)
source="from pathlib import Path\nimport os,sys,subprocess,json,hashlib,importlib.metadata,shutil\nWORK=Path('/kaggle/working');PROJECT=Path('/tmp/casmi26_neural_confirmation');PROJECT.mkdir(exist_ok=True)\n"
for name in ['confirm_neural_ensemble.py','neural_fusion.py','numeric_contract.py','fragment_contract.py','polars_catalogue_inference.py','isolated_catalog_runtime.py']:
    text=(BASE/name).read_text();ast.parse(text);source+=f"(PROJECT/{name!r}).write_text({text!r})\n"
source+='''PINNED=PROJECT/'pinned'
try:version=importlib.metadata.version('rdkit')
except importlib.metadata.PackageNotFoundError:version='0'
if tuple(map(int,version.split('.')))!=(2026,3,3):
    dirs=sorted({str(p.parent) for p in Path('/kaggle/input').rglob('rdkit-2026.3.3-*.whl')})
    subprocess.run([sys.executable,'-m','pip','install','--no-index',*[x for d in dirs for x in ['--find-links',d]],'rdkit==2026.3.3','--no-deps','--target',str(PINNED)],check=True)
SELECTION=next(Path('/kaggle/input').rglob('neural_ranker.txt')).parent
FRESH=next(Path('/kaggle/input').rglob('fresh_queries.parquet')).parent
SCORES=next(Path('/kaggle/input').rglob('mist_candidate_scoring_report.json')).parent
OUT=WORK/'neural_confirmation';OUT.mkdir(exist_ok=True)
arguments=[x for name,value in [('selection',SELECTION),('fresh',FRESH),('scores',SCORES),('out',OUT)] for x in ['--'+name,str(value)]]
subprocess.run([sys.executable,str(PROJECT/'isolated_catalog_runtime.py'),'--worker',str(PROJECT/'confirm_neural_ensemble.py'),'--pinned',str(PINNED),
    '--extra-packages-json','["scipy","lightgbm"]','--timeout-seconds','1800','--args-json',json.dumps(arguments)],check=True,timeout=1900)
shutil.copyfile(PROJECT/'runtime_manifest.json',OUT/'runtime_manifest.json')
(OUT/'source_manifest.json').write_text(json.dumps({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in PROJECT.glob('*.py')},indent=2))
print((OUT/'confirmation_report.json').read_text())
'''
ast.parse(source)
nb={'nbformat':4,'nbformat_minor':5,'metadata':{'kernelspec':{'name':'python3','display_name':'Python 3','language':'python'}},'cells':[
    {'cell_type':'markdown','metadata':{},'source':['# Frozen MIST + SynapseML confirmation\n',
        'No model selection, no fit calls. All clean and noisy predictions are saved before the fresh labels are opened.\n',
        'Report conditional catalogue retrieval, identity-level paired uncertainty, subgroup results and noise losses separately from any leaderboard result.\n']},
    {'cell_type':'code','metadata':{},'execution_count':None,'outputs':[],'source':source.splitlines(True)}]}
(folder/'notebook.ipynb').write_text(json.dumps(nb,indent=1))
(folder/'kernel-metadata.json').write_text(json.dumps({'id':'develuse/casmi26-mist-frozen-confirmation','title':'CASMI26 MIST frozen confirmation',
    'code_file':'notebook.ipynb','language':'python','kernel_type':'notebook','is_private':True,'enable_gpu':False,'enable_tpu':False,'enable_internet':False,
    'dataset_sources':['develuse/casmi26-ensemble-assets'],
    'kernel_sources':['develuse/casmi26-mist-synapse-selection','develuse/casmi26-fresh-catalogue-confirmation','develuse/casmi26-mist-candidate-scoring-t4'],
    'competition_sources':[]},indent=2))
print(folder)
