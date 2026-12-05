"""Generate a CPU-only preparation notebook; full spectra stay on Kaggle."""
from pathlib import Path
import ast,hashlib,json
BASE=Path(__file__).parent;ROOT=BASE.parents[1];folder=BASE/'kaggle/casmi26-augmentation-pilot-data';folder.mkdir(parents=True,exist_ok=True)
s="from pathlib import Path\nimport sys,subprocess,json,hashlib,shutil,importlib.metadata\nPROJECT=Path('/tmp/casmi26_augmentation_pilot');PROJECT.mkdir(exist_ok=True)\n"
for name,path in {'build_augmentation_pilot.py':BASE/'build_augmentation_pilot.py','isolated_catalog_runtime.py':ROOT/'experiments/campaign_20261117/isolated_catalog_runtime.py'}.items():
    text=path.read_text();ast.parse(text);s+=f"(PROJECT/{name!r}).write_text({text!r})\n"
s+='''INPUT=Path('/kaggle/input');PINNED=PROJECT/'pinned'
try:version=importlib.metadata.version('rdkit')
except importlib.metadata.PackageNotFoundError:version='0'
if tuple(map(int,version.split('.')))!=(2026,3,3):
    dirs=sorted({str(p.parent) for p in INPUT.rglob('rdkit-2026.3.3-*.whl')});assert dirs
    subprocess.run([sys.executable,'-m','pip','install','--no-index',*[x for d in dirs for x in ['--find-links',d]],'rdkit==2026.3.3','--no-deps','--target',str(PINNED)],check=True)
TRAIN=next(INPUT.rglob('train.parquet'));PRIOR=next(INPUT.rglob('external_labels.parquet')).parent
CONSUMED=next(INPUT.rglob('sealed_fresh_labels.parquet')).parent
OUT=Path('/kaggle/working/augmentation_pilot');OUT.mkdir(exist_ok=True)
arguments=[x for name,value in [('train',TRAIN),('prior',PRIOR),('consumed',CONSUMED),('out',OUT)] for x in ['--'+name,str(value)]]
subprocess.run([sys.executable,str(PROJECT/'isolated_catalog_runtime.py'),'--worker',str(PROJECT/'build_augmentation_pilot.py'),'--pinned',str(PINNED),
    '--timeout-seconds','1800','--args-json',json.dumps(arguments)],check=True,timeout=1850)
shutil.copyfile(PROJECT/'runtime_manifest.json',OUT/'runtime_manifest.json')
(OUT/'source_manifest.json').write_text(json.dumps({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in PROJECT.glob('*.py')},indent=2))
''';ast.parse(s)
nb={'nbformat':4,'nbformat_minor':5,'metadata':{'kernelspec':{'name':'python3','display_name':'Python 3','language':'python'}},'cells':[
    {'cell_type':'markdown','metadata':{},'source':['# Measured spectra and controlled augmentations\n',
        'Prepare512 training identities,128 development and128 newly locked test identities. Exclude previously observed332+128 evaluation identities. No fitting and no accuracy claim.\n',
        'Seven noise transformations are labelled as augmentations of measurements, never as new real experiments or new molecular diversity. Generate numerical stick-plot SVGs for training examples only.\n',
        'Locked test spectra and labels remain remote and must not be read while choosing methods. Foundation pretraining overlap remains unknown; scaffold separation is not MCES>=10.\n']},
    {'cell_type':'code','metadata':{},'execution_count':None,'outputs':[],'source':s.splitlines(True)}]}
for c in nb['cells']:c['id']=hashlib.sha256(''.join(c['source']).encode()).hexdigest()[:12]
(folder/'notebook.ipynb').write_text(json.dumps(nb,indent=1));(folder/'kernel-metadata.json').write_text(json.dumps({'id':'develuse/casmi26-augmentation-pilot-data','title':'CASMI26 augmentation pilot data','code_file':'notebook.ipynb','language':'python','kernel_type':'notebook','is_private':True,
    'enable_gpu':False,'enable_tpu':False,'enable_internet':False,'dataset_sources':['develuse/casmi26-ensemble-assets'],
    'kernel_sources':['develuse/casmi26-independent-spectra-benchmark','develuse/casmi26-fresh-catalogue-confirmation'],
    'competition_sources':['enveda-CASMI26-molecule-id-mass-spectra']},indent=2));print(folder)
