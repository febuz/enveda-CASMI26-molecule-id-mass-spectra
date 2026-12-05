"""Package remote catalogue research, with label-blind retrieval and no GPU."""
from pathlib import Path
import ast
import hashlib
import json

BASE = Path(__file__).parent
ROOT = BASE.parents[1]
folder = BASE/'kaggle/casmi26-candidate-coverage-dilution-audit'
folder.mkdir(parents=True, exist_ok=True)
worker = BASE/'candidate_coverage_audit.py'
source = f'''from pathlib import Path
import importlib.metadata,json,os,subprocess,sys
WORK=Path('/kaggle/working')
PROJECT=WORK/'coverage_source';PROJECT.mkdir(exist_ok=True)
(PROJECT/'candidate_coverage_audit.py').write_text({worker.read_text()!r})
(PROJECT/'isolated_catalog_runtime.py').write_text({(BASE/'isolated_catalog_runtime.py').read_text()!r})
try:version=importlib.metadata.version('rdkit')
except importlib.metadata.PackageNotFoundError:version='0'
PINNED=WORK/'pinned'
if tuple(map(int,version.split('.')))!=(2026,3,3):
    dirs=sorted({{str(p.parent) for p in Path('/kaggle/input').rglob('rdkit-2026.3.3-*.whl')}})
    assert dirs,'Attach private assets with pinned RDKit wheel'
    subprocess.run([sys.executable,'-m','pip','install','--no-index',*[x for d in dirs for x in ['--find-links',d]],'rdkit==2026.3.3','--no-deps','--target',str(PINNED)],check=True)
BENCHMARK=next(Path('/kaggle/input').rglob('external_measured_queries.parquet')).parent
ASSETS=next(Path('/kaggle/input').rglob('training_candidate_catalog.parquet')).parent
SHARD=next(Path('/kaggle/input').rglob('pubchem_pure_shard_01.parquet'))
CATALOG=SHARD.parent.parent
OUT=WORK/'candidate_coverage'
arguments=['--benchmark',str(BENCHMARK),'--assets',str(ASSETS),'--catalog',str(CATALOG),'--out',str(OUT)]
subprocess.run([sys.executable,str(PROJECT/'isolated_catalog_runtime.py'),'--worker',str(PROJECT/'candidate_coverage_audit.py'),'--pinned',str(PINNED),'--args-json',json.dumps(arguments)],check=True,timeout=1900)
print((OUT/'candidate_coverage_report.json').read_text())
'''
ast.parse(source)
notebook = {'nbformat': 4, 'nbformat_minor': 5,
            'metadata': {'kernelspec': {'display_name': 'Python 3', 'language': 'python', 'name': 'python3'}},
            'cells': [{'cell_type': 'markdown', 'metadata': {}, 'source': [
                '# Catalogue coverage and candidate dilution\n',
                'Kaggle CPU; Polars/Arrow; pinned RDKit. Observed mass/adduct retrieval is frozen before label verification. No model fit, hidden-test access or MRR claim.\n']},
                {'cell_type': 'code', 'metadata': {}, 'execution_count': None, 'outputs': [], 'source': source.splitlines(True)}]}
(folder/'notebook.ipynb').write_text(json.dumps(notebook, indent=1))
metadata = {'id': 'develuse/casmi26-candidate-coverage-dilution-audit',
            'title': 'CASMI26 candidate coverage dilution audit', 'code_file': 'notebook.ipynb',
            'language': 'python', 'kernel_type': 'notebook', 'is_private': True,
            'enable_gpu': False, 'enable_tpu': False, 'enable_internet': False,
            'dataset_sources': ['develuse/casmi26-ensemble-assets', 'rishavae/casmi-2026-candidate-database'],
            'kernel_sources': ['develuse/casmi26-independent-full-spectra-library'], 'competition_sources': []}
(folder/'kernel-metadata.json').write_text(json.dumps(metadata, indent=2))
print(json.dumps({'folder': str(folder), 'worker_sha256': hashlib.sha256(worker.read_bytes()).hexdigest()}))
