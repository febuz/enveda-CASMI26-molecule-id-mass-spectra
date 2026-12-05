from pathlib import Path
import ast,hashlib,json
BASE=Path(__file__).parent;ROOT=BASE.parents[1];OLD=ROOT/'experiments/campaign_20261117'

def write(slug,code,inputs=None,datasets=None,internet=False,description=''):
    ast.parse(code);folder=BASE/'kaggle'/slug;folder.mkdir(parents=True,exist_ok=True)
    cells=[{'cell_type':'markdown','metadata':{},'source':['# '+slug.replace('-',' ')+'\n',description+'\n']},
           {'cell_type':'code','metadata':{},'execution_count':None,'outputs':[],'source':code.splitlines(True)}]
    for c in cells:c['id']=hashlib.sha256(''.join(c['source']).encode()).hexdigest()[:12]
    (folder/'notebook.ipynb').write_text(json.dumps({'nbformat':4,'nbformat_minor':5,'metadata':{'kernelspec':{'name':'python3','display_name':'Python 3','language':'python'}},'cells':cells},indent=1))
    (folder/'kernel-metadata.json').write_text(json.dumps({'id':'develuse/'+slug,'title':slug.replace('-',' '),'code_file':'notebook.ipynb','language':'python','kernel_type':'notebook','is_private':True,
        'enable_gpu':False,'enable_tpu':False,'enable_internet':internet,'kernel_sources':inputs or [],'dataset_sources':datasets or [],'competition_sources':[]},indent=2));print(folder)

prep=(BASE/'prepare_fiora.py').read_text();write('casmi26-fiora-open-artifact-prep',prep,internet=True,
    description='Download pinned MIT FIORA source and MSnLib-v7 open weights on Kaggle CPU. Prepare pure-Python graph wheels. This job does not run the model or read any evaluation labels.')
s="from pathlib import Path\nimport sys,subprocess,json,hashlib,importlib.metadata,shutil\nPROJECT=Path('/tmp/casmi26_generalization_audit');PROJECT.mkdir(exist_ok=True)\n"
for name,path in {'generalization_audit.py':BASE/'generalization_audit.py','isolated_catalog_runtime.py':OLD/'isolated_catalog_runtime.py'}.items():
    code=path.read_text();ast.parse(code);s+=f"(PROJECT/{name!r}).write_text({code!r})\n"
s+='''INPUT=Path('/kaggle/input');PINNED=PROJECT/'pinned'
try:version=importlib.metadata.version('rdkit')
except importlib.metadata.PackageNotFoundError:version='0'
if tuple(map(int,version.split('.')))!=(2026,3,3):
    dirs=sorted({str(p.parent) for p in INPUT.rglob('rdkit-2026.3.3-*.whl')});assert dirs
    subprocess.run([sys.executable,'-m','pip','install','--no-index',*[x for d in dirs for x in ['--find-links',d]],'rdkit==2026.3.3','--no-deps','--target',str(PINNED)],check=True)
selection=next(INPUT.rglob('frozen_selection.json')).parent
expanded=next(INPUT.rglob('ranking_quality_report.json')).parent
benchmark=next(INPUT.rglob('external_labels.parquet')).parent
consumed=next(INPUT.rglob('sealed_fresh_labels.parquet')).parent
scores=next(INPUT.rglob('mist_candidate_scoring_report.json')).parent
OUT=Path('/kaggle/working/generalization_audit');OUT.mkdir(exist_ok=True)
arguments=[x for name,value in [('selection',selection),('expanded',expanded),('benchmark',benchmark),('consumed',consumed),('scores',scores),('out',OUT)] for x in ['--'+name,str(value)]]
subprocess.run([sys.executable,str(PROJECT/'isolated_catalog_runtime.py'),'--worker',str(PROJECT/'generalization_audit.py'),'--pinned',str(PINNED),
    '--extra-packages-json','["scipy","lightgbm"]','--timeout-seconds','1500','--args-json',json.dumps(arguments)],check=True,timeout=1600)
shutil.copyfile(PROJECT/'runtime_manifest.json',OUT/'runtime_manifest.json')
(OUT/'source_manifest.json').write_text(json.dumps({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in PROJECT.glob('*.py')},indent=2))
'''
write('casmi26-generalization-failure-audit',s,inputs=['develuse/casmi26-mist-synapse-selection','develuse/casmi26-expanded-catalogue-ranking',
    'develuse/casmi26-independent-spectra-benchmark','develuse/casmi26-fresh-catalogue-confirmation','develuse/casmi26-mist-candidate-scoring-t4'],
    datasets=['develuse/casmi26-ensemble-assets'],description='Post-mortem only on the two consumed panels. Reproduce grouped OOF, inspect feature shifts and spectrum-blind controls. Compare bounded baseline-anchored rerankers. The new128 locked set is not mounted.')
