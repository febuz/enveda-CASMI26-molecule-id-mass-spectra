from pathlib import Path
import ast,hashlib,json
BASE=Path(__file__).parent;ROOT=BASE.parents[1];OLD=ROOT/'experiments/campaign_20261117'

def package(slug,worker,files,code,inputs,description):
    folder=BASE/'kaggle'/slug;folder.mkdir(parents=True,exist_ok=True)
    s="from pathlib import Path\nimport sys,subprocess,json,hashlib,shutil,importlib.metadata\nPROJECT=Path('/tmp/"+slug+"');PROJECT.mkdir(exist_ok=True)\n"
    for name,path in files.items():
        text=path.read_text();ast.parse(text);s+=f"(PROJECT/{name!r}).write_text({text!r})\n"
    s+='''INPUT=Path('/kaggle/input');PINNED=PROJECT/'pinned'
try:version=importlib.metadata.version('rdkit')
except importlib.metadata.PackageNotFoundError:version='0'
if tuple(map(int,version.split('.')))!=(2026,3,3):
    dirs=sorted({str(p.parent) for p in INPUT.rglob('rdkit-2026.3.3-*.whl')});assert dirs
    subprocess.run([sys.executable,'-m','pip','install','--no-index',*[x for d in dirs for x in ['--find-links',d]],'rdkit==2026.3.3','--no-deps','--target',str(PINNED)],check=True)
'''+code
    ast.parse(s);cells=[{'cell_type':'markdown','metadata':{},'source':['# '+slug.replace('-',' ')+'\n',description+'\n']},
        {'cell_type':'code','metadata':{},'execution_count':None,'outputs':[],'source':s.splitlines(True)}]
    for c in cells:c['id']=hashlib.sha256(''.join(c['source']).encode()).hexdigest()[:12]
    (folder/'notebook.ipynb').write_text(json.dumps({'nbformat':4,'nbformat_minor':5,'metadata':{'kernelspec':{'name':'python3','display_name':'Python 3','language':'python'}},'cells':cells},indent=1))
    (folder/'kernel-metadata.json').write_text(json.dumps({'id':'develuse/'+slug,'title':slug.replace('-',' '),'code_file':'notebook.ipynb','language':'python','kernel_type':'notebook','is_private':True,
        'enable_gpu':False,'enable_tpu':False,'enable_internet':False,'dataset_sources':['develuse/casmi26-ensemble-assets'],'kernel_sources':inputs,'competition_sources':[]},indent=2));print(folder)

code='''ASSETS=next(INPUT.rglob('references.parquet')).parent
MODEL=next(INPUT.rglob('experimental_ranker.txt'))
SPLIT=next(INPUT.rglob('strict_split_report.json')).parent
CACHE=next(INPUT.rglob('structure_cache_manifest.json')).parent
OUT=Path('/kaggle/working/blind_baseline');OUT.mkdir(exist_ok=True)
arguments=[x for n,v in [('assets',ASSETS),('model',MODEL),('split',SPLIT),('cache',CACHE),('out',OUT)] for x in ['--'+n,str(v)]]
subprocess.run([sys.executable,str(PROJECT/'isolated_catalog_runtime.py'),'--worker',str(PROJECT/'blind_baseline.py'),'--pinned',str(PINNED),
    '--extra-packages-json','["scipy","lightgbm"]','--timeout-seconds','27000','--args-json',json.dumps(arguments)],check=True,timeout=28000)
(OUT/'source_manifest.json').write_text(json.dumps({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in PROJECT.glob('*.py')},indent=2))
'''
package('casmi26-strict-blind-baseline','blind_baseline.py',{'blind_baseline.py':BASE/'blind_baseline.py',**{n:OLD/n for n in ['numeric_contract.py','fragment_contract.py','polars_catalogue_inference.py','isolated_catalog_runtime.py']}},code,
    ['develuse/casmi26-strict-locked-panel','develuse/casmi26-fragment-ablation-and-audit','develuse/casmi26-canonical-structure-cache'],
    'Generic label-blind baseline inference and reusable candidate features for256 strictly reserved real spectra. Read only observed queries and a prepared reference mask; validate reference-asset hashes. No accuracy evaluation or ground-truth access.')
code='''CACHE=next(INPUT.rglob('fiora_rerank_report.json')).parent
EXTERNAL=next(INPUT.rglob('external_measured_queries.parquet')).parent
EXPANDED=next(INPUT.rglob('ranking_quality_report.json')).parent
CONSUMED=next(INPUT.rglob('sealed_fresh_labels.parquet')).parent
OUT=Path('/kaggle/working/forward_gates');OUT.mkdir(exist_ok=True)
arguments=[x for n,v in [('cache',CACHE),('external',EXTERNAL),('expanded',EXPANDED),('consumed',CONSUMED),('out',OUT)] for x in ['--'+n,str(v)]]
subprocess.run([sys.executable,str(PROJECT/'isolated_catalog_runtime.py'),'--worker',str(PROJECT/'replay_forward_gates.py'),'--pinned',str(PINNED),
    '--timeout-seconds','600','--args-json',json.dumps(arguments)],check=True,timeout=650)
(OUT/'source_manifest.json').write_text(json.dumps({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in PROJECT.glob('*.py')},indent=2))
'''
package('casmi26-forward-quality-gates','replay_forward_gates.py',{'replay_forward_gates.py':BASE/'replay_forward_gates.py','isolated_catalog_runtime.py':OLD/'isolated_catalog_runtime.py'},code,
    ['develuse/casmi26-fiora-forward-rerank','develuse/casmi26-independent-spectra-benchmark','develuse/casmi26-expanded-catalogue-ranking','develuse/casmi26-fresh-catalogue-confirmation'],
    'Two prespecified gates based only on predicted/measured cosine, margin and matched-peak count. Replay frozen forward-cache results exactly first. Development-only selection; no new locked data mounted, no fitting, no GPU.')
