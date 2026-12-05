from pathlib import Path
import ast,hashlib,json
BASE=Path(__file__).parent;ROOT=BASE.parents[1];slug='casmi26-quantum-soft-ranking-experts'
s="from pathlib import Path\nimport subprocess,sys,json,hashlib\nPROJECT=Path('/tmp/physics_experts');PROJECT.mkdir(exist_ok=True)\n"
for n,p in {'train_physics_experts.py':BASE/'train_physics_experts.py','spark_runtime.py':ROOT/'experiments/advanced_ml_20261116/spark_runtime.py'}.items():
    text=p.read_text();ast.parse(text);s+=f"(PROJECT/{n!r}).write_text({text!r})\n"
s+='''INPUT=Path('/kaggle/input');OUT=Path('/kaggle/working/physics_experts');OUT.mkdir(exist_ok=True)
subprocess.run([sys.executable,str(PROJECT/'spark_runtime.py'),'--backend','synapse','--ablation',str(INPUT),'--out',str(OUT),'--worker','train_physics_experts.py'],check=True,timeout=1600)
(OUT/'source_manifest.json').write_text(json.dumps({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in PROJECT.glob('*.py')},indent=2))
''';ast.parse(s)
cells=[{'cell_type':'markdown','metadata':{},'source':['# Learned experts weighted by predicted electronic regime\n',
    'Train one global,four quantum-regime and four matched ring-regime rankers with identical features/parameters. Grouped OOF and leave-source-out tests. Compare uniform and permuted physics gates. Query regimes come from spectra, never the correct unknown structure. No new confirmation labels or pandas.\n']},
    {'cell_type':'code','metadata':{},'execution_count':None,'outputs':[],'source':s.splitlines(True)}]
for c in cells:c['id']=hashlib.sha256(''.join(c['source']).encode()).hexdigest()[:12]
folder=BASE/'kaggle'/slug;folder.mkdir(parents=True,exist_ok=True)
(folder/'notebook.ipynb').write_text(json.dumps({'nbformat':4,'nbformat_minor':5,'metadata':{'kernelspec':{'name':'python3','language':'python','display_name':'Python 3'}},'cells':cells},indent=1))
(folder/'kernel-metadata.json').write_text(json.dumps({'id':'develuse/'+slug,'title':slug.replace('-',' '),'code_file':'notebook.ipynb','language':'python','kernel_type':'notebook','is_private':True,
    'enable_gpu':False,'enable_tpu':False,'enable_internet':True,'dataset_sources':[],'competition_sources':[],
    'kernel_sources':['develuse/casmi26-relative-evidence-synapse','develuse/casmi26-quantum-regime-classifiers','develuse/casmi26-ring-family-training-data']},indent=2));print(folder)
