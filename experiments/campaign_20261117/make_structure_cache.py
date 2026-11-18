"""Package structure-only preprocessing on Kaggle CPU; no learned labels."""
from pathlib import Path
import ast,json
BASE=Path(__file__).parent;folder=BASE/'kaggle/casmi26-canonical-structure-cache';folder.mkdir(parents=True,exist_ok=True)
source="from pathlib import Path\nimport sys,subprocess,json,importlib.metadata,shutil,hashlib\nPROJECT=Path('/tmp/casmi26_structure_cache');PROJECT.mkdir(exist_ok=True)\n"
for name in ['build_structure_cache.py','numeric_contract.py','fragment_contract.py','polars_catalogue_inference.py','isolated_catalog_runtime.py']:
    text=(BASE/name).read_text();ast.parse(text);source+=f"(PROJECT/{name!r}).write_text({text!r})\n"
source+='''INPUT=Path('/kaggle/input');PINNED=PROJECT/'pinned'
try:version=importlib.metadata.version('rdkit')
except importlib.metadata.PackageNotFoundError:version='0'
if tuple(map(int,version.split('.')))!=(2026,3,3):
    dirs=sorted({str(p.parent) for p in INPUT.rglob('rdkit-2026.3.3-*.whl')})
    subprocess.run([sys.executable,'-m','pip','install','--no-index',*[x for d in dirs for x in ['--find-links',d]],'rdkit==2026.3.3','--no-deps','--target',str(PINNED)],check=True)
ASSETS=next(INPUT.rglob('training_candidate_catalog.parquet')).parent
CATALOG=next(INPUT.rglob('pubchem_pure_shard_01.parquet')).parent.parent
QUERIES=next(INPUT.rglob('test.parquet'));OUT=Path('/kaggle/working/structure_cache');OUT.mkdir(exist_ok=True)
arguments=[x for name,value in [('assets',ASSETS),('catalog',CATALOG),('queries',QUERIES),('out',OUT)] for x in ['--'+name,str(value)]]
subprocess.run([sys.executable,str(PROJECT/'isolated_catalog_runtime.py'),'--worker',str(PROJECT/'build_structure_cache.py'),'--pinned',str(PINNED),
    '--extra-packages-json','["scipy"]','--timeout-seconds','28000','--args-json',json.dumps(arguments)],check=True,timeout=29000)
shutil.copyfile(PROJECT/'runtime_manifest.json',OUT/'runtime_manifest.json')
(OUT/'source_manifest.json').write_text(json.dumps({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in PROJECT.glob('*.py')},indent=2))
print((OUT/'structure_cache_report.json').read_text())
'''
ast.parse(source)
(folder/'notebook.ipynb').write_text(json.dumps({'nbformat':4,'nbformat_minor':5,'metadata':{'kernelspec':{'name':'python3','display_name':'Python 3','language':'python'}},'cells':[
    {'cell_type':'markdown','metadata':{},'source':['# Structure-only chemical normalization cache\n',
        'Move the unchanged expensive structure normalization to CPU preprocessing. Store no query IDs, spectra, query features or predictions.\n',
        'Mass windows select useful catalogue structures; the cache is keyed only by the raw structure and has a generic inference fallback for misses. No labels or fitting.\n']},
    {'cell_type':'code','metadata':{},'execution_count':None,'outputs':[],'source':source.splitlines(True)}]},indent=1))
(folder/'kernel-metadata.json').write_text(json.dumps({'id':'develuse/casmi26-canonical-structure-cache','title':'CASMI26 canonical structure cache',
    'code_file':'notebook.ipynb','language':'python','kernel_type':'notebook','is_private':True,'enable_gpu':False,'enable_tpu':False,'enable_internet':False,
    'dataset_sources':['develuse/casmi26-ensemble-assets','rishavae/casmi-2026-candidate-database'],'kernel_sources':[],
    'competition_sources':['enveda-CASMI26-molecule-id-mass-spectra']},indent=2))
print(folder)
