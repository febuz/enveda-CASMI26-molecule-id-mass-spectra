"""Package development-only PySpark/SynapseML model selection, remote CPU."""
from pathlib import Path
import ast,json,hashlib
BASE=Path(__file__).parent;ROOT=BASE.parents[1]
folder=BASE/'kaggle/casmi26-mist-synapse-selection';folder.mkdir(parents=True,exist_ok=True)
source="from pathlib import Path\nimport os,sys,subprocess,json,hashlib\nWORK=Path('/kaggle/working');PROJECT=Path('/tmp/casmi26_neural_selection');PROJECT.mkdir(exist_ok=True)\n"
files={'neural_fusion.py':BASE/'neural_fusion.py','select_neural_synapse.py':BASE/'select_neural_synapse.py',
    'spark_runtime.py':ROOT/'experiments/advanced_ml_20261116/spark_runtime.py'}
for name,path in files.items():
    text=path.read_text();ast.parse(text);source+=f"(PROJECT/{name!r}).write_text({text!r})\n"
source+='''INPUT=Path('/kaggle/input')
PANELS=next(INPUT.rglob('ranking_quality_report.json')).parent/'candidate_panels'
SCORES=next(p.parent for p in INPUT.rglob('mist_candidate_scoring_report.json'))/'development/candidate_scores'
LABELS=next(INPUT.rglob('external_labels.parquet'))
assert PANELS.is_dir() and SCORES.is_dir()
OUT=WORK/'neural_selection';OUT.mkdir(exist_ok=True)
extra=[x for name,value in [('panels',PANELS),('scores',SCORES),('labels',LABELS)] for x in ['--'+name,str(value)]]
subprocess.run([sys.executable,str(PROJECT/'spark_runtime.py'),'--backend','synapse','--ablation',str(PANELS),'--out',str(OUT),
    '--worker','select_neural_synapse.py','--extra-args-json',json.dumps(extra)],check=True)
(OUT/'source_manifest.json').write_text(json.dumps({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in PROJECT.glob('*.py')},indent=2))
print((OUT/'selection_report.json').read_text())
print((OUT/'frozen_selection.json').read_text())
'''
ast.parse(source)
cells=[{'cell_type':'markdown','metadata':{},'source':['# MIST + SynapseML: development-only selection\n',
    '332 previously observed identities are development. All spectra of one identity share a fold. Fresh confirmation labels are not mounted.\n',
    'Polars → Arrow → Parquet → PySpark/SynapseML. Native export must match JVM predictions before it is frozen. No GPU or pandas.\n']},
    {'cell_type':'code','metadata':{},'execution_count':None,'outputs':[],'source':source.splitlines(True)}]
(folder/'notebook.ipynb').write_text(json.dumps({'nbformat':4,'nbformat_minor':5,'metadata':{'kernelspec':{'name':'python3','display_name':'Python 3','language':'python'}},'cells':cells},indent=1))
(folder/'kernel-metadata.json').write_text(json.dumps({'id':'develuse/casmi26-mist-synapse-selection','title':'CASMI26 MIST Synapse selection',
    'code_file':'notebook.ipynb','language':'python','kernel_type':'notebook','is_private':True,'enable_gpu':False,'enable_tpu':False,'enable_internet':True,
    'dataset_sources':[],'kernel_sources':['develuse/casmi26-expanded-catalogue-ranking','develuse/casmi26-independent-spectra-benchmark','develuse/casmi26-mist-candidate-scoring-t4'],'competition_sources':[]},indent=2))
print(folder)
