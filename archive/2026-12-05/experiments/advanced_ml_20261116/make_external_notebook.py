"""Package one remote-only frozen export validation, with narrative cells."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).parent
def cell(kind,text):
    c={'cell_type':kind,'metadata':{},'source':text.splitlines(True),'id':hashlib.sha256(text.encode()).hexdigest()[:12]}
    if kind=='code':c.update(execution_count=None,outputs=[])
    return c

setup="from pathlib import Path\nimport json,os,sys,subprocess\nWORK=Path('/kaggle/working') if Path('/kaggle/working').exists() else Path('/content/casmi26_external_spark')\nWORK.mkdir(exist_ok=True)\nPROJECT=WORK/'project';PROJECT.mkdir(exist_ok=True)\n"
for name in ['spark_runtime.py','external_spark_evaluation.py']:
    setup+=f"(PROJECT/{name!r}).write_text({(ROOT/name).read_text()!r})\n"
setup+='''INPUT=Path('/kaggle/input')
if not INPUT.exists():
    assert Path('/content').exists(),'Use a remote Kaggle or Colab runtime'
    subprocess.run([sys.executable,'-m','pip','install','--quiet','kaggle','six'],check=True)
    from google.colab import userdata
    os.environ['KAGGLE_API_TOKEN']=userdata.get('KAGGLE_API_TOKEN')
    from kaggle.api.kaggle_api_extended import KaggleApi
    api=KaggleApi();api.authenticate();INPUT=WORK/'inputs';INPUT.mkdir(exist_ok=True)
    for slug in ['casmi26-synapse-polars-spark-test','casmi26-sparkling-polars-spark-test','casmi26-fragment-ablation-and-audit','casmi26-external-frozen-evaluation','casmi26-independent-spectra-benchmark']:
        api.kernels_output('develuse/'+slug,path=str(INPUT/slug),quiet=True)
ABLATION=next(p.parent for p in INPUT.rglob('pairs.parquet') if (p.parent/'experimental_ranker.txt').exists())
EXTERNAL=next(p.parent for p in INPUT.rglob('external_evaluation.json') if (p.parent/'inference/inference_features.parquet').exists())
BENCHMARK=next(INPUT.rglob('external_measured_queries.parquet')).parent
SYNAPSE=next(p.parent for p in INPUT.rglob('backend_report.json') if json.loads(p.read_text()).get('backend')=='synapse')
SPARKLING=next(p.parent for p in INPUT.rglob('backend_report.json') if json.loads(p.read_text()).get('backend')=='sparkling')
print('Frozen input artifacts located; no data loaded in the notebook kernel.')
'''
run='''OUT=WORK/'external_spark'
extra=[item for name,value in [('external',EXTERNAL),('benchmark',BENCHMARK),('synapse',SYNAPSE),('sparkling',SPARKLING)] for item in ['--'+name,str(value)]]
subprocess.run([sys.executable,str(PROJECT/'spark_runtime.py'),'--backend','sparkling','--worker','external_spark_evaluation.py','--ablation',str(ABLATION),'--out',str(OUT),'--extra-args-json',json.dumps(extra)],check=True)
'''
show='''from IPython.display import display,HTML
import html
report=json.loads((OUT/'external_spark_report.json').read_text())
display(HTML('<pre style="padding:20px;background:#eef6f7;border-radius:12px;white-space:pre-wrap">'+html.escape(json.dumps(report,indent=2))+'</pre>'))
print((OUT/'process_cleanup.json').read_text())
del report
'''
cells=[cell('markdown','''# CASMI26 · Frozen Spark exports on measured external spectra

Validate native LightGBM and H2O MOJO against their original predictions first.
Then evaluate both fixed, development-selected fusions on 332 measured external
identities. The panel has previously been observed and is not a fresh holdout.
No model is trained or selected here. No target is added to the catalogue.
The prediction path uses Polars, native Parquet, Spark and H2O, without pandas.
'''),cell('markdown','''## 1 · Locate versioned remote artifacts

Kaggle mounts the completed model exports and feature tables. Colab downloads
them remotely using its secret store. The laptop receives only small receipts.
'''),cell('code',setup),cell('markdown','''## 2 · Check portability and freeze predictions

Require native prediction parity on 59,709 original candidate rows. Save model
hashes and the already-selected weights before reading external labels.
The isolated process owns the Spark/H2O JVM and is stopped after execution.
'''),cell('code',run),cell('markdown','''## 3 · Read the independent-identity results

MRR@25, top-k, unchanged candidate recall and paired identity bootstrap intervals
are separate from the earlier audit with catalogue targets included. This is a
reused external panel, not an official leaderboard score. No production model
or submission is changed automatically.
'''),cell('code',show)]
nb={'nbformat':4,'nbformat_minor':5,'metadata':{'kernelspec':{'display_name':'Python 3','language':'python','name':'python3'}},'cells':cells}
folder=ROOT/'kaggle/casmi26-external-spark-ensemble-validation';folder.mkdir(exist_ok=True)
(folder/'notebook.ipynb').write_text(json.dumps(nb,indent=1))
(folder/'kernel-metadata.json').write_text(json.dumps({'id':'develuse/casmi26-external-spark-ensemble-validation','title':'CASMI26 external Spark ensemble validation','code_file':'notebook.ipynb','language':'python','kernel_type':'notebook','is_private':True,'enable_gpu':False,'enable_tpu':False,'enable_internet':True,'dataset_sources':[],'kernel_sources':['develuse/casmi26-synapse-polars-spark-test','develuse/casmi26-sparkling-polars-spark-test','develuse/casmi26-fragment-ablation-and-audit','develuse/casmi26-external-frozen-evaluation','develuse/casmi26-independent-spectra-benchmark'],'competition_sources':[]},indent=2))
(ROOT.parents[1]/'notebooks/casmi26_external_spark_ensemble_validation.ipynb').write_text(json.dumps(nb,indent=1))
print(folder)
