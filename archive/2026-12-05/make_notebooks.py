from pathlib import Path
import json,zipfile,hashlib
ROOT=Path(__file__).parent

def md(s):return {'cell_type':'markdown','id':hashlib.sha256(s.encode()).hexdigest()[:12],'metadata':{},'source':s.splitlines(True)}
def code(s):return {'cell_type':'code','id':hashlib.sha256(s.encode()).hexdigest()[:12],'metadata':{},'execution_count':None,'outputs':[],'source':s.splitlines(True)}
def notebook(cells,gpu=False):
 return {'nbformat':4,'nbformat_minor':5,'metadata':{'kernelspec':{'display_name':'Python 3','language':'python','name':'python3'},
 'language_info':{'name':'python'},'colab':{'name':'CASMI26 Colab training and Kaggle compatibility'},**({'accelerator':'GPU'} if gpu else {})},'cells':cells}

bootstrap="""from pathlib import Path
import os,sys,json,subprocess,importlib.util
IS_KAGGLE=Path('/kaggle/input').exists()
IS_COLAB=not IS_KAGGLE and importlib.util.find_spec('google.colab') is not None
WORK=Path('/kaggle/working') if IS_KAGGLE else Path('/content/casmi26') if IS_COLAB else Path.cwd()/'casmi26_work'
WORK.mkdir(parents=True,exist_ok=True)
if IS_COLAB:
    subprocess.run([sys.executable,'-m','pip','install','-q','rdkit==2026.3.3','polars','pyarrow','pandas','scipy','lightgbm','kaggle','six'],check=True)
elif IS_KAGGLE:
    # Offline dependency install: wheels are versioned with our private dataset.
    import importlib.metadata
    try: installed_rdkit=importlib.metadata.version('rdkit')
    except importlib.metadata.PackageNotFoundError: installed_rdkit='0'
    if tuple(int(x) for x in installed_rdkit.split('.'))!=(2026,3,3):
        wheel_dirs=sorted({str(p.parent) for p in Path('/kaggle/input').rglob('rdkit-2026.3.3-*.whl')})
        if not wheel_dirs: raise RuntimeError('Attach CASMI26 Ensemble Assets including matching offline RDKit wheel')
        subprocess.run([sys.executable,'-m','pip','install','--no-index',*[a for d in wheel_dirs for a in ['--find-links',d]],'rdkit==2026.3.3','--no-deps','--target',str(WORK/'pinned')],check=True)
        sys.path.insert(0,str(WORK/'pinned'))
        os.environ['PYTHONPATH']=str(WORK/'pinned')+os.pathsep+os.environ.get('PYTHONPATH','')
"""
source_cell="from pathlib import Path\nimport sys\nPROJECT=WORK/'project';PROJECT.mkdir(exist_ok=True)\n"
for name in ['pipeline.py','training.py','precompute.py','platform_tests.py']:
 source_cell+=f"(PROJECT/{name!r}).write_text({(ROOT/'src'/name).read_text()!r})\n"
source_cell+="sys.path.insert(0,str(PROJECT))\nfrom pipeline import environment_report\nprint(environment_report(WORK/'environment.json'))\n"
source_cell+=f"(PROJECT/'platform_parity.py').write_text({(ROOT/'platform_parity.py').read_text()!r})\n"
data_cell="""if IS_KAGGLE:
    TRAIN=next(Path('/kaggle/input').rglob('train.parquet'))
    TEST=next(p for p in Path('/kaggle/input').rglob('test.parquet') if p.parent==TRAIN.parent)
    ASSETS=next(Path('/kaggle/input').rglob('training_candidate_catalog.parquet')).parent
else:
    # In Colab, add KAGGLE_API_TOKEN under Secrets and grant notebook access.
    if IS_COLAB and not os.environ.get('KAGGLE_API_TOKEN'):
        from google.colab import userdata
        os.environ['KAGGLE_API_TOKEN']=userdata.get('KAGGLE_API_TOKEN')
    from kaggle.api.kaggle_api_extended import KaggleApi
    api=KaggleApi();api.authenticate();DATA=WORK/'data';DATA.mkdir(exist_ok=True)
    ASSETS=WORK/'assets';ASSETS.mkdir(exist_ok=True)
    api.dataset_download_files('develuse/casmi26-ensemble-assets',path=str(ASSETS),unzip=True,quiet=True)
    if not (DATA/'train.parquet').exists():
        api.competition_download_file('enveda-CASMI26-molecule-id-mass-spectra','train.parquet',path=str(DATA),quiet=True)
        import zipfile
        for z in DATA.glob('*.zip'):
            with zipfile.ZipFile(z) as archive: archive.extractall(DATA)
    TRAIN=DATA/'train.parquet';TEST=DATA/'test.parquet'
print({'train':str(TRAIN),'assets':str(ASSETS),'platform':'kaggle' if IS_KAGGLE else 'colab'})
"""
training=[md('# CASMI26 — Colab training, selection and Kaggle compatibility\n\nGPU development runs in Google Colab. Kaggle is used for compatibility and final offline inference. No GPU training is launched by default on Kaggle. All reported scores are local validation, never leaderboard results.\n\nUse the matching source/data hashes and identity split on both platforms. Each method remains **pending dual-platform validation** until both run reports exist. Credentials belong in Colab Secrets; none are embedded here.'),code(bootstrap),code(source_cell),code(data_cell),
 md('## Configuration and reproducibility\n\nTraining time is capped with an export reserve. Colab availability and GPU type are not guaranteed. Checkpoint files should be copied to your mounted Drive or downloaded before disconnecting. Holdout identities must remain excluded from every training spectrum and all retrieval references during validation.'),
 code("""import time,torch
RUN_LONG_TRAINING=IS_COLAB
RUN_H2O=False
RUN_SYNAPSE=False
RUN_CANONICAL_PRECOMPUTE=IS_COLAB
TRAIN_SECONDS=5*3600
if RUN_LONG_TRAINING and not torch.cuda.is_available():
    raise RuntimeError('Select a Colab GPU runtime, or set RUN_LONG_TRAINING=False for CPU-only preparation')
if IS_COLAB:
    from google.colab import drive
    drive.mount('/content/drive')
    OUT=Path('/content/drive/MyDrive/CASMI2026/models')
else:
    OUT=WORK/'models'
OUT.mkdir(parents=True,exist_ok=True)
from pipeline import build_assets,make_lstm
from training import train_neural
if RUN_CANONICAL_PRECOMPUTE:
    from precompute import canonical_catalog
    canonical_status=canonical_catalog(ASSETS,OUT,workers=4,budget_seconds=3600)
    print(canonical_status)
    if canonical_status['status']!='complete':
        raise RuntimeError('Preprocessing checkpoint saved. Resume this preparation before starting GPU training.')
if not (ASSETS/'references.parquet').exists():
    LOCAL_ASSETS=WORK/'prepared_assets'
    print(build_assets(TRAIN,LOCAL_ASSETS,max_references=None if RUN_LONG_TRAINING else 2048))
    ASSETS=LOCAL_ASSETS
model=make_lstm()
assert sum(p.numel() for p in model.parameters())==398848
probe=torch.zeros(2,128,3);probe[:,0]=torch.tensor([.15,1.,.05])
with torch.inference_mode():assert tuple(model(probe).shape)==(2,2048)
(WORK/'compatibility_cpu.json').write_text(json.dumps({'platform':'kaggle' if IS_KAGGLE else 'colab','bilstm_parameters':398848,'shape_check':True,'gpu_tested':False},indent=2))
from platform_tests import polars_gpu_check
print(polars_gpu_check(TRAIN,WORK/'platform_tests'))
if RUN_LONG_TRAINING:
    print(train_neural(TRAIN,ASSETS,OUT,max_structures=220000,epochs=10,budget_seconds=TRAIN_SECONDS,require_gpu=True))
else:
    print('Long training disabled on Kaggle. Colab GPU run remains a separate measured step.')
"""),
 md('## Ranker selection and optional AutoML\n\nThe candidate-pair table contains spectra-derived features with a truth key and molecule-grouped dev/holdout assignment. Create it with `make_validation.py` from the project bundle. OOF predictions select fusion weights; holdout results are reported afterwards. H2O is optional and exported as a MOJO. Spark/Synapse is a training-side scaling option; neither Spark nor Azure is required by offline inference.'),
 code("""PAIRS=ASSETS/'candidate_pairs.parquet'
if PAIRS.exists():
    # Isolate native LightGBM from the PyTorch OpenMP runtime.
    rank_script=PROJECT/'run_ranker.py'
    rank_script.write_text('from training import select_ranker\\nprint(select_ranker('+repr(str(PAIRS))+','+repr(str(OUT))+'))\\n')
    subprocess.run([sys.executable,str(rank_script)],check=True,env={**os.environ,'OMP_NUM_THREADS':'2'})
    if RUN_H2O:
        from training import h2o_automl
        print(h2o_automl(PAIRS,OUT/'h2o',seconds=600))
    if RUN_SYNAPSE:
        from training import synapse_ranker
        # Use an explicitly configured existing Spark session. No paid resources
        # are created. Spark/Synapse versions and JVM must be verified first.
        synapse_model=synapse_ranker(spark,PAIRS,OUT/'synapse')
else:
    print('No validated candidate-pair table attached yet; ranker selection not claimed.')
"""),
 md('## Export contract\n\nExport model files, selection weights, feature order, source SHA-256 hashes, validation identities, package versions, and platform reports into a new private dataset version. Promote the same artifact hashes only after Colab and Kaggle parity checks pass. The official 9-hour Kaggle limit applies even when general platform documentation gives a longer allowance.')]
inference=[md('# CASMI26 — Fast offline inference\n\nNo training, CV or parameter search occurs here. The notebook discovers hidden test molecule IDs at run time, searches an attached query-independent catalog, deduplicates by the official tautomer/stereo metric and writes `submission.csv`. Internet must be disabled. GPU is optional and remains disabled for the first CPU compatibility run.'),code(bootstrap),code(source_cell),code(data_cell),
 code("""import pandas as pd
from pipeline import predict
assert IS_KAGGLE or TEST.exists(),'Set TEST to your local/Colab test.parquet for parity checks'
if not (ASSETS/'reference_spectra.npz').exists():
    raise RuntimeError('Attach the full version of CASMI26 Ensemble Assets with sparse references')
selection_path=ASSETS/'selection.json'
selection=json.loads(selection_path.read_text()) if selection_path.exists() else {'weights':[1.,0.]}
weights=selection['weights'];ranker=None
if weights[1]:
    import lightgbm as lgb
    ranker=lgb.Booster(model_file=str(ASSETS/'lightgbm_ranker.txt'))
test=pd.read_parquet(TEST)
submission,_=predict(test,ASSETS,WORK,ranker=ranker,weights=weights,budget_seconds=8*3600)
assert submission.molecule_id.is_unique and len(submission)==test.molecule_id.nunique()
assert submission.smiles.notna().all() and submission.smiles.str.split(';').map(len).between(1,25).all()
print({'molecules':len(submission),'submission':str(WORK/'submission.csv'),'weights':weights})
display(submission.head())
if (ASSETS/'parity_fixture.parquet').exists():
    from platform_parity import run as parity_run
    parity_report=parity_run(ASSETS,WORK/'parity')
    print({'fixture_parity_platform_report':str(WORK/'parity/platform_report.json')})
"""),
 md('## Platform verification\n\nCompare environment.json, dataset/model hashes and predictions against the same fixed Colab fixture. Exact metric keys and ranking should agree for deterministic CPU retrieval. For GPU neural inference record numerical tolerances and top-25 rank changes; do not mark parity passed on an unexecuted platform.')]
for slug,title,cells in [('casmi26-colab-training-and-selection','CASMI26 Colab training and selection',training),('casmi26-offline-ensemble-inference','CASMI26 offline ensemble inference',inference)]:
 folder=ROOT/'kaggle'/slug;folder.mkdir(parents=True,exist_ok=True)
 path=folder/'notebook.ipynb';path.write_text(json.dumps(notebook(cells),indent=1))
 (ROOT/'notebooks'/f'{slug}.ipynb').write_text(path.read_text())
 metadata={'id':'develuse/'+slug,'title':title,'code_file':'notebook.ipynb','language':'python','kernel_type':'notebook',
 'is_private':True,'enable_gpu':False,'enable_tpu':False,'enable_internet':False,
 'dataset_sources':['develuse/casmi26-ensemble-assets'],'competition_sources':['enveda-CASMI26-molecule-id-mass-spectra'],'kernel_sources':[]}
 (folder/'kernel-metadata.json').write_text(json.dumps(metadata,indent=2))
print('Two self-contained notebooks created; no credentials included.')
