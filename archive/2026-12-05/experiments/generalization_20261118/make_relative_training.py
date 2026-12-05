from pathlib import Path
import ast,hashlib,json
BASE=Path(__file__).parent;ROOT=BASE.parents[1];OLD=ROOT/'experiments/campaign_20261117';folder=BASE/'kaggle/casmi26-relative-evidence-synapse';folder.mkdir(parents=True,exist_ok=True)
s="from pathlib import Path\nimport sys,subprocess,json,hashlib,shutil,importlib.metadata\nPROJECT=Path('/tmp/casmi26_relative_evidence');PROJECT.mkdir(exist_ok=True)\n"
for name,path in {'prepare_relative_features.py':BASE/'prepare_relative_features.py','train_relative_synapse.py':BASE/'train_relative_synapse.py',
    'isolated_catalog_runtime.py':OLD/'isolated_catalog_runtime.py','spark_runtime.py':ROOT/'experiments/advanced_ml_20261116/spark_runtime.py'}.items():
    text=path.read_text();ast.parse(text);s+=f"(PROJECT/{name!r}).write_text({text!r})\n"
s+='''INPUT=Path('/kaggle/input');PINNED=PROJECT/'pinned'
try:version=importlib.metadata.version('rdkit')
except importlib.metadata.PackageNotFoundError:version='0'
if tuple(map(int,version.split('.')))!=(2026,3,3):
    dirs=sorted({str(p.parent) for p in INPUT.rglob('rdkit-2026.3.3-*.whl')});assert dirs
    subprocess.run([sys.executable,'-m','pip','install','--no-index',*[x for d in dirs for x in ['--find-links',d]],'rdkit==2026.3.3','--no-deps','--target',str(PINNED)],check=True)
EXPANDED=next(INPUT.rglob('ranking_quality_report.json')).parent;BENCHMARK=next(INPUT.rglob('external_labels.parquet')).parent
CONSUMED=next(INPUT.rglob('sealed_fresh_labels.parquet')).parent;SCORES=next(INPUT.rglob('mist_candidate_scoring_report.json')).parent
OUT=Path('/kaggle/working/relative_evidence');OUT.mkdir(exist_ok=True);PREP=OUT/'prepared';PREP.mkdir(exist_ok=True)
arguments=[x for n,v in [('expanded',EXPANDED),('benchmark',BENCHMARK),('consumed',CONSUMED),('scores',SCORES),('out',PREP)] for x in ['--'+n,str(v)]]
subprocess.run([sys.executable,str(PROJECT/'isolated_catalog_runtime.py'),'--worker',str(PROJECT/'prepare_relative_features.py'),'--pinned',str(PINNED),
    '--extra-packages-json','["scipy"]','--timeout-seconds','600','--args-json',json.dumps(arguments)],check=True,timeout=650)
TRAINING=OUT/'training';TRAINING.mkdir(exist_ok=True)
subprocess.run([sys.executable,str(PROJECT/'spark_runtime.py'),'--backend','synapse','--ablation',str(PREP),'--out',str(TRAINING),'--worker','train_relative_synapse.py'],check=True,timeout=1400)
(OUT/'source_manifest.json').write_text(json.dumps({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in PROJECT.glob('*.py')},indent=2))
''';ast.parse(s)
cells=[{'cell_type':'markdown','metadata':{},'source':['# Relative spectral evidence and source-transfer tests\n',
    'Mass precision changed50x across our earlier cohorts. Remove continuous sub-ppm and absolute-chemistry shortcuts; compare relative-only evidence with a coarse5ppm-bin variant.\n',
    'Polars/Arrow preparation -> native Parquet -> PySpark/SynapseML. Grouped OOF AND leave-entire-cohort-out controls. Select only if the worst of four development deltas is positive, with at most1 lost top1.\n',
    'Both development cohorts are consumed data. Neither new locked panel is mounted. Final native-model export must match Spark predictions. No GPU and no pandas.\n']},
    {'cell_type':'code','metadata':{},'execution_count':None,'outputs':[],'source':s.splitlines(True)}]
for c in cells:c['id']=hashlib.sha256(''.join(c['source']).encode()).hexdigest()[:12]
(folder/'notebook.ipynb').write_text(json.dumps({'nbformat':4,'nbformat_minor':5,'metadata':{'kernelspec':{'name':'python3','display_name':'Python 3','language':'python'}},'cells':cells},indent=1))
(folder/'kernel-metadata.json').write_text(json.dumps({'id':'develuse/casmi26-relative-evidence-synapse','title':'CASMI26 relative evidence Synapse','code_file':'notebook.ipynb','language':'python','kernel_type':'notebook','is_private':True,
    'enable_gpu':False,'enable_tpu':False,'enable_internet':True,'dataset_sources':['develuse/casmi26-ensemble-assets'],
    'kernel_sources':['develuse/casmi26-expanded-catalogue-ranking','develuse/casmi26-independent-spectra-benchmark','develuse/casmi26-fresh-catalogue-confirmation','develuse/casmi26-mist-candidate-scoring-t4'],'competition_sources':[]},indent=2));print(folder)
