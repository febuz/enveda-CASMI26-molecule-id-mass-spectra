"""Package a small CPU replay over mass-filtered catalogue files, no rescanning source."""
from pathlib import Path
import ast
import hashlib
import json

BASE = Path(__file__).parent
ROOT = BASE.parents[1]
folder = BASE/'kaggle/casmi26-catalogue-mass-window-study'
folder.mkdir(parents=True, exist_ok=True)
source = "from pathlib import Path\nimport importlib.metadata,subprocess,sys,os,json,hashlib,shutil\nWORK=Path('/kaggle/working');PROJECT=Path('/tmp/casmi26_window_source');PROJECT.mkdir(exist_ok=True)\n"
files = ['candidate_coverage_audit.py', 'catalogue_window_study.py', 'isolated_catalog_runtime.py']
for name in files:
    ast.parse((BASE/name).read_text())
    source += f"(PROJECT/{name!r}).write_text({(BASE/name).read_text()!r})\n"
source += '''PINNED=WORK/'pinned'
try:version=importlib.metadata.version('rdkit')
except importlib.metadata.PackageNotFoundError:version='0'
if tuple(map(int,version.split('.')))!=(2026,3,3):
    dirs=sorted({str(p.parent) for p in Path('/kaggle/input').rglob('rdkit-2026.3.3-*.whl')})
    assert dirs
    subprocess.run([sys.executable,'-m','pip','install','--no-index',*[x for d in dirs for x in ['--find-links',d]],'rdkit==2026.3.3','--no-deps','--target',str(PINNED)],check=True)
COVERAGE=next(Path('/kaggle/input').rglob('candidate_coverage_report.json')).parent
BENCHMARK=next(Path('/kaggle/input').rglob('external_measured_queries.parquet')).parent
OUT=WORK/'window_study';OUT.mkdir(exist_ok=True)
arguments=['--coverage',str(COVERAGE),'--benchmark',str(BENCHMARK),'--out',str(OUT)]
subprocess.run([sys.executable,str(PROJECT/'isolated_catalog_runtime.py'),'--worker',str(PROJECT/'catalogue_window_study.py'),'--pinned',str(PINNED),'--args-json',json.dumps(arguments)],check=True,timeout=1200)
shutil.copyfile(PROJECT/'runtime_manifest.json',OUT/'runtime_manifest.json')
manifest={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in PROJECT.glob('*.py')}
(OUT/'source_manifest.json').write_text(json.dumps(manifest,indent=2))
print((OUT/'window_study_report.json').read_text())
'''
ast.parse(source)
notebook = {'nbformat': 4, 'nbformat_minor': 5,
            'metadata': {'kernelspec': {'display_name': 'Python 3', 'language': 'python', 'name': 'python3'}},
            'cells': [{'cell_type': 'markdown', 'metadata': {}, 'source': [
                '# Candidate mass-window and formula-ambiguity study\n',
                'Fixed5/10/20/30ppm diagnostic on the reused external panel. No tolerance selection, training, MRR claim or hidden test. No pandas.\n']},
                {'cell_type': 'code', 'metadata': {}, 'execution_count': None, 'outputs': [], 'source': source.splitlines(True)}]}
(folder/'notebook.ipynb').write_text(json.dumps(notebook, indent=1))
metadata = {'id': 'develuse/casmi26-catalogue-mass-window-study', 'title': 'CASMI26 catalogue mass window study',
            'code_file': 'notebook.ipynb', 'language': 'python', 'kernel_type': 'notebook', 'is_private': True,
            'enable_gpu': False, 'enable_tpu': False, 'enable_internet': False,
            'dataset_sources': ['develuse/casmi26-ensemble-assets'],
            'kernel_sources': ['develuse/casmi26-candidate-coverage-dilution-audit', 'develuse/casmi26-independent-full-spectra-library'],
            'competition_sources': []}
(folder/'kernel-metadata.json').write_text(json.dumps(metadata, indent=2))
print(json.dumps({'folder': str(folder)}))
