"""Remote CPU feature-contract preparation. No model or dataset runs locally."""
from pathlib import Path
import ast
import json

BASE = Path(__file__).parent;ROOT = BASE.parents[1]
folder = BASE/'kaggle/casmi26-mist-raw-spectrum-features';folder.mkdir(parents=True, exist_ok=True)
source = "from pathlib import Path\nimport os,sys,subprocess,json,zipfile,hashlib,importlib.metadata,shutil\nWORK=Path('/kaggle/working');PROJECT=Path('/tmp/casmi26_mist_raw');PROJECT.mkdir(exist_ok=True)\n"
for name in ['numeric_contract.py', 'fragment_contract.py', 'polars_catalogue_inference.py', 'isolated_catalog_runtime.py', 'mist_raw_feature_probe.py']:
    text = (BASE/name).read_text();ast.parse(text);source += f"(PROJECT/{name!r}).write_text({text!r})\n"
source += '''INPUT=next(Path('/kaggle/input').rglob('mist_artifact_manifest.json')).parent
manifest=json.loads((INPUT/'mist_artifact_manifest.json').read_text())
item=next(x for x in manifest['files'] if x['name']=='mist_source.zip')
assert hashlib.file_digest((INPUT/'mist_source.zip').open('rb'),'sha256').hexdigest()==item['sha256']
SOURCE=Path('/tmp/casmi26_mist_publisher');SOURCE.mkdir(exist_ok=True)
with zipfile.ZipFile(INPUT/'mist_source.zip') as archive:
    for name in archive.namelist():assert (SOURCE/name).resolve().is_relative_to(SOURCE.resolve())
    archive.extractall(SOURCE)
MIST=next(SOURCE.iterdir())/'src'
PINNED=PROJECT/'pinned'
try:version=importlib.metadata.version('rdkit')
except importlib.metadata.PackageNotFoundError:version='0'
if tuple(map(int,version.split('.')))!=(2026,3,3):
    dirs=sorted({str(p.parent) for p in Path('/kaggle/input').rglob('rdkit-2026.3.3-*.whl')})
    assert dirs
    subprocess.run([sys.executable,'-m','pip','install','--no-index',*[x for d in dirs for x in ['--find-links',d]],'rdkit==2026.3.3','--no-deps','--target',str(PINNED)],check=True)
QUERIES=next(Path('/kaggle/input').rglob('external_measured_queries.parquet'))
ASSETS=next(Path('/kaggle/input').rglob('training_candidate_catalog.parquet')).parent
OUT=WORK/'mist_raw_features';OUT.mkdir(exist_ok=True)
arguments=['--queries',str(QUERIES),'--assets',str(ASSETS),'--out',str(OUT)]
subprocess.run([sys.executable,str(PROJECT/'isolated_catalog_runtime.py'),'--worker',str(PROJECT/'mist_raw_feature_probe.py'),'--pinned',str(PINNED),'--extra-packages-json','["scipy","h5py","mist"]','--args-json',json.dumps(arguments)],check=True,timeout=1500,env={**os.environ,'PYTHONPATH':str(MIST)})
shutil.copyfile(PROJECT/'runtime_manifest.json',OUT/'runtime_manifest.json')
(OUT/'source_manifest.json').write_text(json.dumps({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in PROJECT.glob('*.py')},indent=2))
print((OUT/'raw_feature_report.json').read_text())
'''
ast.parse(source)
nb = {'nbformat': 4, 'nbformat_minor': 5, 'metadata': {'kernelspec': {'display_name': 'Python 3', 'name': 'python3', 'language': 'python'}},
    'cells': [{'cell_type': 'markdown', 'metadata': {}, 'source': ['# Raw spectra to non-oracle MIST inputs\n','Candidate-derived formula hypotheses, publisher subformula assignment, pure Polars/Arrow. No label formula or fingerprint target opened.\n']},
              {'cell_type': 'code', 'metadata': {}, 'execution_count': None, 'outputs': [], 'source': source.splitlines(True)}]}
(folder/'notebook.ipynb').write_text(json.dumps(nb, indent=1))
(folder/'kernel-metadata.json').write_text(json.dumps({'id': 'develuse/casmi26-mist-raw-spectrum-features', 'title': 'CASMI26 MIST raw spectrum features',
    'code_file': 'notebook.ipynb', 'language': 'python', 'kernel_type': 'notebook', 'is_private': True,
    'enable_gpu': False, 'enable_tpu': False, 'enable_internet': False, 'dataset_sources': ['develuse/casmi26-ensemble-assets'],
    'kernel_sources': ['develuse/casmi26-msg-model-artifact-preparation', 'develuse/casmi26-independent-spectra-benchmark'], 'competition_sources': []}, indent=2))
print(json.dumps({'folder': str(folder)}))
