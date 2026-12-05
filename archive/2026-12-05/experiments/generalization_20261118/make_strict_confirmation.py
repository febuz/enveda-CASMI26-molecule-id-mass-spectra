from pathlib import Path
import ast,hashlib,json
BASE=Path(__file__).parent;ROOT=BASE.parents[1];OLD=ROOT/'experiments/campaign_20261117'

def write(slug,source,inputs,gpu=False):
    ast.parse(source);folder=BASE/'kaggle'/slug;folder.mkdir(parents=True,exist_ok=True)
    cells=[{'cell_type':'markdown','metadata':{},'source':['# '+slug.replace('-',' ')+'\n',
        'One frozen primary model; no selection or fitting on strict outcomes. The relative ranker is not selected using this panel. All full data stay remote; no pandas.\n']},
        {'cell_type':'code','metadata':{},'execution_count':None,'outputs':[],'source':source.splitlines(True)}]
    for c in cells:c['id']=hashlib.sha256(''.join(c['source']).encode()).hexdigest()[:12]
    (folder/'notebook.ipynb').write_text(json.dumps({'nbformat':4,'nbformat_minor':5,'metadata':{'kernelspec':{'name':'python3','display_name':'Python 3','language':'python'},**({'accelerator':'GPU'} if gpu else {})},'cells':cells},indent=1))
    (folder/'kernel-metadata.json').write_text(json.dumps({'id':'develuse/'+slug,'title':slug.replace('-',' '),'code_file':'notebook.ipynb','language':'python','kernel_type':'notebook','is_private':True,
        'enable_gpu':gpu,'enable_tpu':False,'enable_internet':False,'dataset_sources':['develuse/casmi26-ensemble-assets'],'kernel_sources':inputs,'competition_sources':[]},indent=2));print(folder)

nb=json.loads((BASE/'kaggle/casmi26-fiora-native-t4/notebook.ipynb').read_text());original=''.join(nb['cells'][1]['source']);s=original.split("TRAINING=next(INPUT.rglob('train_spectra.parquet'))")[0]
for name in ['predict_strict_forward.py','replay_forward_gates.py']:
    code=(BASE/name).read_text();ast.parse(code);s+=f"(PROJECT/{name!r}).write_text({code!r})\n"
s+=f"(PROJECT/'frozen_primary_forward.json').write_text({(BASE/'frozen_primary_forward.json').read_text()!r})\n"
packages=next(ast.literal_eval(n.value) for n in ast.parse(original).body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='packages' for t in n.targets))
s+='''SPLIT=next(INPUT.rglob('strict_split_report.json')).parent
BASELINE=next(INPUT.rglob('blind_baseline_report.json')).parent
CACHE=next(INPUT.rglob('fiora_rerank_report.json')).parent
OUT=Path('/kaggle/working/strict_forward');OUT.mkdir(exist_ok=True)
arguments=[x for n,v in [('source',SOURCE),('artifacts',ARTIFACTS),('split',SPLIT),('baseline',BASELINE),('cache',CACHE),('selection',PROJECT/'frozen_primary_forward.json'),('out',OUT)] for x in ['--'+n,str(v)]]
'''+f"packages={packages!r}\n"+'''subprocess.run([sys.executable,str(PROJECT/'isolated_catalog_runtime.py'),'--worker',str(PROJECT/'predict_strict_forward.py'),'--pinned',str(PINNED),'--extra-packages-json',json.dumps(packages),'--gpu','--timeout-seconds','1600','--args-json',json.dumps(arguments)],
    check=True,timeout=1650,env={**os.environ,'PYTHONPATH':str(SOURCE)+os.pathsep+str(PINNED)})
(OUT/'source_manifest.json').write_text(json.dumps({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in PROJECT.glob('*.py')},indent=2))
'''
write('casmi26-strict-forward-inference',s,['develuse/casmi26-fiora-open-artifact-prep','develuse/casmi26-strict-locked-panel','develuse/casmi26-strict-blind-baseline','develuse/casmi26-fiora-forward-rerank'],True)
s="from pathlib import Path\nimport sys,subprocess,json,hashlib,importlib.metadata\nPROJECT=Path('/tmp/casmi26_strict_evaluation');PROJECT.mkdir(exist_ok=True)\n"
for name,path in {'evaluate_strict_forward.py':BASE/'evaluate_strict_forward.py',**{n:OLD/n for n in ['numeric_contract.py','fragment_contract.py','polars_catalogue_inference.py','isolated_catalog_runtime.py']}}.items():
    text=path.read_text();ast.parse(text);s+=f"(PROJECT/{name!r}).write_text({text!r})\n"
s+='''INPUT=Path('/kaggle/input');PINNED=PROJECT/'pinned'
dirs=sorted({str(p.parent) for p in INPUT.rglob('rdkit-2026.3.3-*.whl')});assert dirs
subprocess.run([sys.executable,'-m','pip','install','--no-index','--no-deps',*[x for d in dirs for x in ['--find-links',d]],'--target',str(PINNED),'rdkit==2026.3.3'],check=True)
SPLIT=next(INPUT.rglob('strict_split_report.json')).parent;BASELINE=next(INPUT.rglob('blind_baseline_report.json')).parent
SELECTED=next(INPUT.rglob('strict_forward_report.json')).parent;ASSETS=next(INPUT.rglob('references.parquet')).parent
OUT=Path('/kaggle/working/strict_evaluation');OUT.mkdir(exist_ok=True)
arguments=[x for n,v in [('split',SPLIT),('baseline',BASELINE),('selected',SELECTED),('assets',ASSETS),('out',OUT)] for x in ['--'+n,str(v)]]
subprocess.run([sys.executable,str(PROJECT/'isolated_catalog_runtime.py'),'--worker',str(PROJECT/'evaluate_strict_forward.py'),'--pinned',str(PINNED),
    '--extra-packages-json','["scipy"]','--timeout-seconds','3300','--args-json',json.dumps(arguments)],check=True,timeout=3400)
(OUT/'source_manifest.json').write_text(json.dumps({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in PROJECT.glob('*.py')},indent=2))
'''
write('casmi26-strict-forward-confirmation',s,['develuse/casmi26-strict-locked-panel','develuse/casmi26-strict-blind-baseline','develuse/casmi26-strict-forward-inference'])
