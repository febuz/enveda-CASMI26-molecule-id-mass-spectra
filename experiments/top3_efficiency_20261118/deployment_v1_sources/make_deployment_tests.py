"""Package two independent, offline, label-free deployment benchmark notebooks."""
from pathlib import Path
import ast,hashlib,json
BASE=Path(__file__).parent;ROOT=BASE.parents[1];SHARED=ROOT/'experiments/campaign_20261117'

def package(slug,worker,gpu):
    folder=BASE/'kaggle'/slug;folder.mkdir(parents=True,exist_ok=True)
    s="from pathlib import Path\nimport os,sys,subprocess,json,hashlib,shutil,zipfile,importlib.metadata\nPROJECT=Path('/tmp/"+slug+"');PROJECT.mkdir(exist_ok=True)\n"
    for name,path in {worker:BASE/worker,'isolated_catalog_runtime.py':SHARED/'isolated_catalog_runtime.py'}.items():
        text=path.read_text();ast.parse(text);s+=f"(PROJECT/{name!r}).write_text({text!r})\n"
    s+="INPUT=Path('/kaggle/input');OUT=Path('/kaggle/working/deployment_efficiency');OUT.mkdir(exist_ok=True)\n"
    if gpu:
        s+='''ARTIFACT=next(INPUT.rglob('mist_artifact_manifest.json')).parent
manifest=json.loads((ARTIFACT/'mist_artifact_manifest.json').read_text())
for name in ['mist_source.zip','mist_msg_noaug.ckpt']:
    item=next(i for i in manifest['files'] if i['name']==name)
    assert hashlib.file_digest((ARTIFACT/name).open('rb'),'sha256').hexdigest()==item['sha256']
SOURCE=PROJECT/'publisher';SOURCE.mkdir(exist_ok=True)
with zipfile.ZipFile(ARTIFACT/'mist_source.zip') as archive:
    for name in archive.namelist():assert (SOURCE/name).resolve().is_relative_to(SOURCE.resolve())
    archive.extractall(SOURCE)
MIST=next(SOURCE.iterdir())/'src'
PINNED=PROJECT/'pinned'
try:rdversion=importlib.metadata.version('rdkit')
except importlib.metadata.PackageNotFoundError:rdversion='0'
if tuple(map(int,rdversion.split('.')))!=(2026,3,3):
    dirs=sorted({str(p.parent) for p in INPUT.rglob('rdkit-2026.3.3-*.whl')});assert dirs,'Missing pinned RDKit wheel asset'
    subprocess.run([sys.executable,'-m','pip','install','--no-index',*[x for d in dirs for x in ['--find-links',d]],'rdkit==2026.3.3','--no-deps','--target',str(PINNED)],check=True)
DEVELOPMENT=next(p.parent for p in INPUT.rglob('features.npz') if p.parent.name=='development')
arguments=['--development',str(DEVELOPMENT),'--checkpoint',str(ARTIFACT/'mist_msg_noaug.ckpt'),'--out',str(OUT)]
packages=['mist','torch','torchgen','functorch','nvidia','triton','sympy','mpmath','networkx','jinja2','markupsafe','filelock','fsspec','yaml','einops']
subprocess.run([sys.executable,str(PROJECT/'isolated_catalog_runtime.py'),'--worker',str(PROJECT/'gpu_batch_efficiency.py'),'--pinned',str(PROJECT/'pinned'),
    '--extra-packages-json',json.dumps(packages),'--gpu','--timeout-seconds','480','--args-json',json.dumps(arguments)],check=True,timeout=510,env={**os.environ,'PYTHONPATH':str(MIST)})
'''
        inputs=['develuse/casmi26-msg-model-artifact-preparation','develuse/casmi26-mist-development-inputs']
    else:
        s+='''SIDECACHE=next(INPUT.rglob('structure_fingerprints_packed.parquet'))
manifest=json.loads((SIDECACHE.parent/'sidefile_manifest.json').read_text())
assert hashlib.file_digest(SIDECACHE.open('rb'),'sha256').hexdigest()==manifest['sha256']
assert manifest['bitorder']=='little' and manifest['fp_bits']==4096
arguments=['--input',str(SIDECACHE),'--out',str(OUT)]
subprocess.run([sys.executable,str(PROJECT/'isolated_catalog_runtime.py'),'--worker',str(PROJECT/'cpu_batch_efficiency.py'),'--pinned',str(PROJECT/'pinned'),
    '--timeout-seconds','300','--args-json',json.dumps(arguments)],check=True,timeout=330)
'''
        inputs=['develuse/casmi26-structure-cache-compression']
    s+="shutil.copyfile(PROJECT/'runtime_manifest.json',OUT/'runtime_manifest.json')\n(OUT/'source_manifest.json').write_text(json.dumps({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in PROJECT.glob('*.py')},indent=2))\n"
    ast.parse(s)
    nb={'nbformat':4,'nbformat_minor':5,'metadata':{'kernelspec':{'name':'python3','display_name':'Python 3','language':'python'},**({'accelerator':'GPU'} if gpu else {})},'cells':[
        {'cell_type':'markdown','metadata':{},'source':['# '+slug.replace('-',' ')+'\n',
            'Predeclared deployment comparisons inspired by exact historical top3 notebooks. All execution is remote; no pandas, labels, fitting or fresh-confirmation inputs.\n',
            'Report runtime and memory separately from numerical/rank parity. These tests cannot establish an identification-accuracy gain.\n']},
        {'cell_type':'code','metadata':{},'execution_count':None,'outputs':[],'source':s.splitlines(True)}]}
    for c in nb['cells']:c['id']=hashlib.sha256(''.join(c['source']).encode()).hexdigest()[:12]
    (folder/'notebook.ipynb').write_text(json.dumps(nb,indent=1))
    (folder/'kernel-metadata.json').write_text(json.dumps({'id':'develuse/'+slug,'title':slug.replace('-',' '),'code_file':'notebook.ipynb','language':'python','kernel_type':'notebook',
        'is_private':True,'enable_gpu':gpu,'enable_tpu':False,'enable_internet':False,'dataset_sources':['develuse/casmi26-ensemble-assets'] if gpu else [],'kernel_sources':inputs,'competition_sources':[]},indent=2))
    print(folder)

package('casmi26-top3-cpu-deployment-tests','cpu_batch_efficiency.py',False)
package('casmi26-top3-t4-deployment-tests','gpu_batch_efficiency.py',True)
