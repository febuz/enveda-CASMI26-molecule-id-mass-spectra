"""Generate the bounded T4 check after successful raw-spectrum CPU preparation."""
from pathlib import Path
import ast
import json

BASE = Path(__file__).parent
folder = BASE/'kaggle/casmi26-mist-raw-spectrum-t4';folder.mkdir(parents=True, exist_ok=True)
source = "from pathlib import Path\nimport os,sys,json,subprocess,hashlib,zipfile,importlib.metadata,shutil\nWORK=Path('/kaggle/working');PROJECT=Path('/tmp/casmi26_mist_gpu');PROJECT.mkdir(exist_ok=True)\n"
for name in ['mist_raw_gpu_probe.py', 'isolated_catalog_runtime.py']:
    text = (BASE/name).read_text();ast.parse(text);source += f"(PROJECT/{name!r}).write_text({text!r})\n"
source += '''INPUT=next(Path('/kaggle/input').rglob('mist_artifact_manifest.json')).parent
manifest=json.loads((INPUT/'mist_artifact_manifest.json').read_text())
for name in ['mist_source.zip','mist_msg_noaug.ckpt']:
    item=next(i for i in manifest['files'] if i['name']==name)
    assert hashlib.file_digest((INPUT/name).open('rb'),'sha256').hexdigest()==item['sha256']
SOURCE=Path('/tmp/casmi26_mist_gpu_source');SOURCE.mkdir(exist_ok=True)
with zipfile.ZipFile(INPUT/'mist_source.zip') as archive:
    for name in archive.namelist():assert (SOURCE/name).resolve().is_relative_to(SOURCE.resolve())
    archive.extractall(SOURCE)
MIST=next(SOURCE.iterdir())/'src'
FEATURES=next(Path('/kaggle/input').rglob('mist_raw_features.npz'))
feature_report=json.loads((FEATURES.parent/'raw_feature_report.json').read_text());assert feature_report['status']=='passed_raw_feature_contract'
PINNED=PROJECT/'pinned'
try:version=importlib.metadata.version('rdkit')
except importlib.metadata.PackageNotFoundError:version='0'
if tuple(map(int,version.split('.')))!=(2026,3,3):
    dirs=sorted({str(p.parent) for p in Path('/kaggle/input').rglob('rdkit-2026.3.3-*.whl')})
    assert dirs
    subprocess.run([sys.executable,'-m','pip','install','--no-index',*[x for d in dirs for x in ['--find-links',d]],'rdkit==2026.3.3','--no-deps','--target',str(PINNED)],check=True)
OUT=WORK/'mist_raw_gpu';OUT.mkdir(exist_ok=True)
arguments=['--features',str(FEATURES),'--checkpoint',str(INPUT/'mist_msg_noaug.ckpt'),'--out',str(OUT)]
packages=['mist','torch','torchgen','functorch','nvidia','triton','sympy','mpmath','networkx','jinja2','markupsafe','filelock','fsspec','yaml','einops']
subprocess.run([sys.executable,str(PROJECT/'isolated_catalog_runtime.py'),'--worker',str(PROJECT/'mist_raw_gpu_probe.py'),'--pinned',str(PINNED),'--extra-packages-json',json.dumps(packages),'--gpu','--timeout-seconds','360','--args-json',json.dumps(arguments)],check=True,timeout=420,env={**os.environ,'PYTHONPATH':str(MIST)})
shutil.copyfile(PROJECT/'runtime_manifest.json',OUT/'runtime_manifest.json')
(OUT/'source_manifest.json').write_text(json.dumps({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in PROJECT.glob('*.py')},indent=2))
print((OUT/'mist_raw_gpu_report.json').read_text())
'''
ast.parse(source)
nb = {'nbformat': 4, 'nbformat_minor': 5, 'metadata': {'kernelspec': {'display_name': 'Python 3', 'name': 'python3', 'language': 'python'}, 'accelerator': 'GPU'},
    'cells': [{'cell_type': 'markdown', 'metadata': {}, 'source': ['# Pinned MIST on raw non-oracle inputs: T4 FP32\n','Strict weights, CPU/GPU parity and finite4096-bit probabilities. This is not an identification-accuracy score.\n']},
              {'cell_type': 'code', 'metadata': {}, 'execution_count': None, 'outputs': [], 'source': source.splitlines(True)}]}
(folder/'notebook.ipynb').write_text(json.dumps(nb, indent=1))
(folder/'kernel-metadata.json').write_text(json.dumps({'id': 'develuse/casmi26-mist-raw-spectrum-t4', 'title': 'CASMI26 MIST raw spectrum T4',
    'code_file': 'notebook.ipynb', 'language': 'python', 'kernel_type': 'notebook', 'is_private': True,
    'enable_gpu': True, 'enable_tpu': False, 'enable_internet': False, 'dataset_sources': ['develuse/casmi26-ensemble-assets'],
    'kernel_sources': ['develuse/casmi26-msg-model-artifact-preparation', 'develuse/casmi26-mist-raw-spectrum-features'], 'competition_sources': []}, indent=2))
print(json.dumps({'folder': str(folder)}))
