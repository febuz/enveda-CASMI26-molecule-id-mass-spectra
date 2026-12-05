from pathlib import Path
import ast,hashlib,json
BASE=Path(__file__).parent;ROOT=BASE.parents[1];folder=BASE/'kaggle/casmi26-noise-transformer-pilot';folder.mkdir(parents=True,exist_ok=True)
s="from pathlib import Path\nimport os,sys,subprocess,json,hashlib,shutil,importlib.metadata\nPROJECT=Path('/tmp/casmi26_noise_training');PROJECT.mkdir(exist_ok=True)\n"
for name,path in {'train_noise_transformer_pilot.py':BASE/'train_noise_transformer_pilot.py','isolated_catalog_runtime.py':ROOT/'experiments/campaign_20261117/isolated_catalog_runtime.py'}.items():
    text=path.read_text();ast.parse(text);s+=f"(PROJECT/{name!r}).write_text({text!r})\n"
s+='''INPUT=Path('/kaggle/input');PINNED=PROJECT/'pinned'
try:version=importlib.metadata.version('rdkit')
except importlib.metadata.PackageNotFoundError:version='0'
if tuple(map(int,version.split('.')))!=(2026,3,3):
    dirs=sorted({str(p.parent) for p in INPUT.rglob('rdkit-2026.3.3-*.whl')});assert dirs
    subprocess.run([sys.executable,'-m','pip','install','--no-index',*[x for d in dirs for x in ['--find-links',d]],'rdkit==2026.3.3','--no-deps','--target',str(PINNED)],check=True)
DATA=next(INPUT.rglob('augmentation_pilot_report.json')).parent
report=json.loads((DATA/'augmentation_pilot_report.json').read_text());assert report['parent_identity_overlap']==0 and report['scaffold_group_overlap']==0
for role in ['train','development']:
    item=report['roles'][role]
    assert hashlib.file_digest((DATA/item['file']).open('rb'),'sha256').hexdigest()==item['sha256']
OUT=Path('/kaggle/working/noise_transformer');OUT.mkdir(exist_ok=True)
arguments=['--data',str(DATA),'--out',str(OUT)]
packages=['torch','torchgen','functorch','nvidia','triton','sympy','mpmath','networkx','jinja2','markupsafe','filelock','fsspec','yaml','einops']
subprocess.run([sys.executable,str(PROJECT/'isolated_catalog_runtime.py'),'--worker',str(PROJECT/'train_noise_transformer_pilot.py'),'--pinned',str(PINNED),
    '--extra-packages-json',json.dumps(packages),'--gpu','--timeout-seconds','720','--args-json',json.dumps(arguments)],check=True,timeout=750)
shutil.copyfile(PROJECT/'runtime_manifest.json',OUT/'runtime_manifest.json')
(OUT/'source_manifest.json').write_text(json.dumps({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in PROJECT.glob('*.py')},indent=2))
''';ast.parse(s)
nb={'nbformat':4,'nbformat_minor':5,'metadata':{'kernelspec':{'name':'python3','display_name':'Python 3','language':'python'},'accelerator':'GPU'},'cells':[
    {'cell_type':'markdown','metadata':{},'source':['# Paired controlled augmentation experiment on T4\n',
        'Train the same small transformer from scratch with real spectra or real+noise, three paired seeds, equal256 gradient steps and identical parent sampling.\n',
        'Report auxiliary molecular-fingerprint RMSE/BCE on128 real development identities. This is not CASMI identification accuracy or MRR. The new locked test file is never opened.\n',
        'Forward-model synthetic fragmentation and digitized manual figures are not part of this noise-only pilot. No pandas and no foundation checkpoint.\n']},
    {'cell_type':'code','metadata':{},'execution_count':None,'outputs':[],'source':s.splitlines(True)}]}
for c in nb['cells']:c['id']=hashlib.sha256(''.join(c['source']).encode()).hexdigest()[:12]
(folder/'notebook.ipynb').write_text(json.dumps(nb,indent=1));(folder/'kernel-metadata.json').write_text(json.dumps({'id':'develuse/casmi26-noise-transformer-pilot','title':'CASMI26 noise transformer pilot','code_file':'notebook.ipynb','language':'python','kernel_type':'notebook','is_private':True,
    'enable_gpu':True,'enable_tpu':False,'enable_internet':False,'dataset_sources':['develuse/casmi26-ensemble-assets'],
    'kernel_sources':['develuse/casmi26-augmentation-pilot-data'],'competition_sources':[]},indent=2));print(folder)
