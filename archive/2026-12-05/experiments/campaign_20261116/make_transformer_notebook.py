"""Generate the bounded Kaggle/Colab transformer experiment; never run locally."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).parent;PROJECT=ROOT.parents[1]
def cell(kind,text):
    c={'cell_type':kind,'metadata':{},'source':text.splitlines(True),'id':hashlib.sha256(text.encode()).hexdigest()[:12]}
    if kind=='code':c.update(execution_count=None,outputs=[])
    return c
setup="from pathlib import Path\nimport subprocess,sys,os,json,importlib.metadata\nWORK=Path('/kaggle/working') if Path('/kaggle/working').exists() else Path('/content/casmi26_transformer')\nWORK.mkdir(exist_ok=True)\nPROJECT=WORK/'project';PROJECT.mkdir(exist_ok=True)\n"
for name,path in [('dreams_adapter.py',PROJECT/'src/dreams_adapter.py'),('spectrum_transformer.py',ROOT/'spectrum_transformer.py'),('train_spectrum_transformer.py',ROOT/'train_spectrum_transformer.py')]:
    setup+=f"(PROJECT/{name!r}).write_text({path.read_text()!r})\n"
setup+='''INPUT=Path(os.environ.get('CASMI_INPUT_ROOT','/kaggle/input'))
assert INPUT.exists(),'On Colab download/mount the documented private Kaggle inputs and set CASMI_INPUT_ROOT.'
pin=Path('/tmp/casmi_transformer_metric');pin.mkdir(exist_ok=True)
try:version=importlib.metadata.version('rdkit')
except importlib.metadata.PackageNotFoundError:version='0'
if tuple(map(int,version.split('.')))!=(2026,3,3):
    wheel_dirs=sorted({str(p.parent) for p in INPUT.rglob('rdkit-2026.3.3-*.whl')})
    subprocess.run([sys.executable,'-m','pip','install','--no-index',*[x for d in wheel_dirs for x in ['--find-links',d]],'rdkit==2026.3.3','--no-deps','--target',str(pin)],check=True)
env={**os.environ,'PYTHONPATH':str(pin)+os.pathsep+str(PROJECT),'OMP_NUM_THREADS':'2','OPENBLAS_NUM_THREADS':'2'}
TRAIN=next(INPUT.rglob('train.parquet'))
ASSETS=next(p.parent for p in INPUT.rglob('training_candidate_catalog.parquet') if (p.parent/'coconut_catalog.parquet').exists())
ABLATION=next(p.parent for p in INPUT.rglob('pairs.parquet') if (p.parent/'experimental_ranker.txt').exists())
CHECKPOINT=next(INPUT.rglob('DreaMS_embedding_model_torchscript.pt'))
print('Remote data and pinned model found. The notebook controller imports no Torch and owns no CUDA context.')
'''
run='''OUT=WORK/'transformer';OUT.mkdir(exist_ok=True)
with (OUT/'worker.log').open('w') as log:
    completed=subprocess.run([sys.executable,str(PROJECT/'train_spectrum_transformer.py'),'--train',str(TRAIN),'--assets',str(ASSETS),'--ablation',str(ABLATION),'--checkpoint',str(CHECKPOINT),'--out',str(OUT)],env=env,stdout=log,stderr=subprocess.STDOUT,timeout=3300)
if completed.returncode:
    with (OUT/'worker.log').open('rb') as log:
        log.seek(max(0,(OUT/'worker.log').stat().st_size-5000));print(log.read().decode(errors='replace'))
assert completed.returncode==0,'Experiment failed; inspect the retained worker log. No model is promoted.'
'''
show='''from IPython.display import display,HTML
import html
report=json.loads((OUT/'transformer_report.json').read_text())
display(HTML('<pre style="background:#eef6f7;padding:20px;border-radius:14px;white-space:pre-wrap">'+html.escape(json.dumps(report,indent=2))+'</pre>'))
del report
'''
nb={'nbformat':4,'nbformat_minor':5,'metadata':{'kernelspec':{'display_name':'Python 3','language':'python','name':'python3'},'accelerator':'GPU'},'cells':[
cell('markdown','''# CASMI26 · Spectrum transformer with preregistered controls

Build a small, permutation-invariant transformer over real fragment m/z and
intensity, with Fourier mass and neutral-loss features. Compare raw-transformer,
frozen-DreaMS fingerprint head and their hybrid. No positional peak embeddings.

Train at most 8,192 identities; use separate development and confirmation
identities. Exclude the earlier ranker's 276 identities and all canonical aliases.
This is a conditional-catalogue retrieval experiment; DreaMS pretraining exposure
is not established. No leaderboard-based selection, automatic promotion or submission.
'''),cell('markdown','## 1 · Stage remote sources and pin the official metric\n\nPolars/Arrow handle frames. Model checkpoints and spectra remain on the provider. The parent creates no CUDA context.'),cell('code',setup),
cell('markdown','''## 2 · Train the three fixed ablations

Write the plan and identity split first. Select epoch and architecture only on
development MRR@25; freeze the selection before confirmation scoring. Log loss
is a fingerprint-training objective, not a replacement for molecule MRR.
'''),cell('code',run),cell('markdown','''## 3 · Read accuracy, robustness and resource evidence

Report paired confirmation intervals against the DreaMS-head control, top-k and
candidate recall. Fixed stresses: 5 ppm fragment jitter, lognormal intensity
noise and dropping the weakest 25% of peaks. Permutation/padding checks test
mathematical consistency. Perturbations are paired cases, not extra molecules.
'''),cell('code',show)]}
folder=ROOT/'kaggle/casmi26-physics-spectrum-transformer';folder.mkdir(parents=True,exist_ok=True)
(folder/'notebook.ipynb').write_text(json.dumps(nb,indent=1));(PROJECT/'notebooks/casmi26_physics_spectrum_transformer.ipynb').write_text(json.dumps(nb,indent=1))
(folder/'kernel-metadata.json').write_text(json.dumps({'id':'develuse/casmi26-physics-spectrum-transformer','title':'CASMI26 physics spectrum transformer','code_file':'notebook.ipynb','language':'python','kernel_type':'notebook','is_private':True,'enable_gpu':True,'enable_tpu':False,'enable_internet':False,'dataset_sources':['develuse/casmi26-ensemble-assets'],'kernel_sources':['develuse/casmi26-fragment-ablation-and-audit','develuse/casmi26-approved-model-preparation'],'competition_sources':['enveda-CASMI26-molecule-id-mass-spectra']},indent=2))
print(folder)
