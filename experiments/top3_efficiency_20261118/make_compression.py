from pathlib import Path
import ast,hashlib,json
BASE=Path(__file__).parent;ROOT=BASE.parents[1];FOLDER=BASE/'kaggle/casmi26-structure-cache-compression';FOLDER.mkdir(parents=True,exist_ok=True)
s="from pathlib import Path\nimport sys,subprocess,json,hashlib,shutil,importlib.metadata\nPROJECT=Path('/tmp/casmi26_compression');PROJECT.mkdir(exist_ok=True)\n"
for name,path in {'compression_probe.py':BASE/'compression_probe.py','isolated_catalog_runtime.py':ROOT/'experiments/campaign_20261117/isolated_catalog_runtime.py'}.items():
 text=path.read_text();ast.parse(text);s+=f"(PROJECT/{name!r}).write_text({text!r})\n"
s+='''INPUT=Path('/kaggle/input');PINNED=PROJECT/'pinned'
try:version=importlib.metadata.version('rdkit')
except importlib.metadata.PackageNotFoundError:version='0'
if tuple(map(int,version.split('.')))!=(2026,3,3):
    dirs=sorted({str(p.parent) for p in INPUT.rglob('rdkit-2026.3.3-*.whl')});assert dirs
    subprocess.run([sys.executable,'-m','pip','install','--no-index',*[x for d in dirs for x in ['--find-links',d]],'rdkit==2026.3.3','--no-deps','--target',str(PINNED)],check=True)
ASSETS=next(INPUT.rglob('training_candidate_catalog.parquet')).parent;BENCHMARK=next(INPUT.rglob('external_measured_queries.parquet')).parent
OUT=Path('/kaggle/working/compression');OUT.mkdir(exist_ok=True)
arguments=[x for k,v in [('assets',ASSETS),('benchmark',BENCHMARK),('out',OUT)] for x in ['--'+k,str(v)]]
subprocess.run([sys.executable,str(PROJECT/'isolated_catalog_runtime.py'),'--worker',str(PROJECT/'compression_probe.py'),'--pinned',str(PINNED),
    '--timeout-seconds','1000','--args-json',json.dumps(arguments)],check=True,timeout=1100)
shutil.copyfile(PROJECT/'runtime_manifest.json',OUT/'runtime_manifest.json')
(OUT/'source_manifest.json').write_text(json.dumps({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in PROJECT.glob('*.py')},indent=2))
print((OUT/'compression_report.json').read_text())
''';ast.parse(s)
nb={'nbformat':4,'nbformat_minor':5,'metadata':{'kernelspec':{'name':'python3','display_name':'Python 3','language':'python'}},'cells':[
{'cell_type':'markdown','metadata':{},'source':['# Compact structure sidefiles: measure rather than assume\n',
'8192 real candidate structures, 4096-bit fingerprints, exact bit roundtrip and32 query top25 numerical parity. Compare seven storage formats on CPU.\n',
'Peak-mass numeric fidelity is evaluated separately: small files do not justify degrading chemical mass accuracy. No model accuracy or GPU speedup is claimed by these numeric/storage checks.\n']},
{'cell_type':'code','metadata':{},'execution_count':None,'outputs':[],'source':s.splitlines(True)}]}
for c in nb['cells']:c['id']=hashlib.sha256(''.join(c['source']).encode()).hexdigest()[:12]
(FOLDER/'notebook.ipynb').write_text(json.dumps(nb,indent=1));(FOLDER/'kernel-metadata.json').write_text(json.dumps({'id':'develuse/casmi26-structure-cache-compression','title':'CASMI26 structure cache compression','code_file':'notebook.ipynb','language':'python','kernel_type':'notebook','is_private':True,'enable_gpu':False,'enable_tpu':False,'enable_internet':False,'dataset_sources':['develuse/casmi26-ensemble-assets'],'kernel_sources':['develuse/casmi26-independent-spectra-benchmark'],'competition_sources':[]},indent=2));print(FOLDER)
