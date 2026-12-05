"""Generate a pandas-free numerical contract and remote full-ranking notebooks."""
from pathlib import Path
import argparse
import ast
import hashlib
import json

BASE = Path(__file__).parent
ROOT = BASE.parents[1]
pipeline = (ROOT/'src/pipeline.py').read_text()
tree = ast.parse(pipeline)
names = {'identity', 'fp', 'formula_mass', 'heavy_formula', 'adduct', 'neutral_mass',
         'clean_peaks', 'spectral_matrix', 'descriptors', 'pair_features', 'rrf'}
header = '''from functools import lru_cache
import re
import numpy as np
from scipy import sparse
import rdkit
from rdkit import Chem,DataStructs,RDLogger
from rdkit.Chem import rdFingerprintGenerator,Descriptors,rdMolDescriptors
from rdkit.Chem.MolStandardize import rdMolStandardize
assert rdkit.__version__=='2026.03.3'
RDLogger.DisableLog('rdApp.*')
TAUT=rdMolStandardize.TautomerEnumerator();GEN=rdFingerprintGenerator.GetMorganGenerator(radius=2,fpSize=2048,includeChirality=False)
PT=Chem.GetPeriodicTable();ELECTRON=.000548579909065
KNOWN_IDENTITIES={}
FEATURES=['analog','library','coconut','mass_error_ppm','log_candidate_count','mass','logp','tpsa','hbd','hba','rings','rotatable','sp3','heavy','fp_density']
'''
lines = pipeline.splitlines(True)
for node in tree.body:
    if isinstance(node, ast.FunctionDef) and node.name in names:
        first = min([node.lineno]+[d.lineno for d in node.decorator_list])-1
        header += '\n'+''.join(lines[first:node.end_lineno])+'\n'
ast.parse(header)
(BASE/'numeric_contract.py').write_text(header)
fragment = (ROOT/'src/fragment_features.py').read_text().replace('from pipeline import', 'from numeric_contract import')
(BASE/'fragment_contract.py').write_text(fragment)


def main():
    parser = argparse.ArgumentParser();parser.add_argument('--mode', choices=['parity', 'external', 'confirm'], required=True);a = parser.parse_args()
    slug = {'parity':'casmi26-polars-frozen-parity','external':'casmi26-expanded-catalogue-ranking','confirm':'casmi26-fresh-catalogue-confirmation'}[a.mode]
    folder = BASE/'kaggle'/slug;folder.mkdir(parents=True, exist_ok=True)
    source = "from pathlib import Path\nimport sys,os,json,subprocess,importlib.metadata,hashlib,shutil\nWORK=Path('/kaggle/working');PROJECT=Path('/tmp/casmi26_ranking');PROJECT.mkdir(exist_ok=True)\n"
    modules = ['numeric_contract.py', 'fragment_contract.py', 'polars_catalogue_inference.py', 'ranking_quality_runner.py', 'isolated_catalog_runtime.py']
    if a.mode=='confirm':modules.append('fresh_confirmation_runner.py')
    for name in modules:
        text = (BASE/name).read_text();ast.parse(text)
        source += f"(PROJECT/{name!r}).write_text({text!r})\n"
    if a.mode=='confirm':
        source += f"(PROJECT/'reserved_public_identity_hashes.json').write_text({(BASE/'reserved_public_identity_hashes.json').read_text()!r})\n"
    source += '''PINNED=PROJECT/'pinned'
try:rdkit_version=importlib.metadata.version('rdkit')
except importlib.metadata.PackageNotFoundError:rdkit_version='0'
if tuple(map(int,rdkit_version.split('.')))!=(2026,3,3):
    dirs=sorted({str(p.parent) for p in Path('/kaggle/input').rglob('rdkit-2026.3.3-*.whl')})
    assert dirs
    subprocess.run([sys.executable,'-m','pip','install','--no-index',*[x for d in dirs for x in ['--find-links',d]],'rdkit==2026.3.3','--no-deps','--target',str(PINNED)],check=True)
ASSETS=next(Path('/kaggle/input').rglob('training_candidate_catalog.parquet')).parent
MODEL=next(p for p in Path('/kaggle/input').rglob('experimental_ranker.txt') if hashlib.file_digest(p.open('rb'),'sha256').hexdigest()=='e82e37753b61d1fc5a9ac1da665a25eac44fb7a97449e93ec30d9f0659a3c5ff')
OUT=WORK/'ranking_results';OUT.mkdir(exist_ok=True)
'''
    source += f"arguments=['--mode',{a.mode!r},'--assets',str(ASSETS),'--model',str(MODEL),'--out',str(OUT)]\n"
    kernels = ['develuse/casmi26-fragment-ablation-and-audit']
    datasets = ['develuse/casmi26-ensemble-assets']
    if a.mode == 'parity':
        kernels += ['develuse/casmi26-fragment-ensemble-submission']
        source += "TEST=next(Path('/kaggle/input').rglob('test.parquet'))\nREFERENCE=next(p.parent/'submission.csv' for p in Path('/kaggle/input').rglob('submission_audit.json') if json.loads(p.read_text()).get('output_format_version')==2)\narguments+=['--test',str(TEST),'--reference',str(REFERENCE)]\n"
    elif a.mode=='external':
        kernels += ['develuse/casmi26-independent-spectra-benchmark']
        datasets += ['rishavae/casmi-2026-candidate-database']
        source += "BENCHMARK=next(Path('/kaggle/input').rglob('external_measured_queries.parquet')).parent\nCATALOG=next(Path('/kaggle/input').rglob('pubchem_pure_shard_01.parquet')).parent.parent\narguments+=['--benchmark',str(BENCHMARK),'--catalog',str(CATALOG)]\n"
    else:
        datasets += ['rishavae/casmi-2026-candidate-database']
        source += "TRAIN=next(Path('/kaggle/input').rglob('train.parquet'))\nPRIOR=MODEL.parent/'manifest.parquet'\nassert PRIOR.exists()\nCATALOG=next(Path('/kaggle/input').rglob('pubchem_pure_shard_01.parquet')).parent.parent\narguments+=['--train',str(TRAIN),'--prior',str(PRIOR),'--catalog',str(CATALOG)]\n"
    source += 'worker_name='+repr('fresh_confirmation_runner.py' if a.mode=='confirm' else 'ranking_quality_runner.py')+'\n'
    source += '''subprocess.run([sys.executable,str(PROJECT/'isolated_catalog_runtime.py'),'--worker',str(PROJECT/worker_name),'--pinned',str(PINNED),'--extra-packages-json','["scipy","lightgbm"]','--timeout-seconds','28000','--args-json',json.dumps(arguments)],check=True,timeout=29000)
shutil.copyfile(PROJECT/'runtime_manifest.json',OUT/'runtime_manifest.json')
(OUT/'source_manifest.json').write_text(json.dumps({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in PROJECT.glob('*.py')},indent=2))
'''
    ast.parse(source)
    notebook = {'nbformat': 4, 'nbformat_minor': 5, 'metadata': {'kernelspec': {'display_name': 'Python 3', 'name': 'python3', 'language': 'python'}},
        'cells': [{'cell_type': 'markdown', 'metadata': {}, 'source': ['# Full ranking: frozen-model '+a.mode+'\n','Polars/Arrow, unchanged numerical contract, no pandas. Fixed30ppm, original.25/.75 fusion. No test labels or model fitting.\n']},
                  {'cell_type': 'code', 'metadata': {}, 'execution_count': None, 'outputs': [], 'source': source.splitlines(True)}]}
    (folder/'notebook.ipynb').write_text(json.dumps(notebook, indent=1))
    metadata = {'id': 'develuse/'+slug, 'title': 'CASMI26 '+{'parity':'Polars frozen parity','external':'expanded catalogue ranking','confirm':'fresh catalogue confirmation'}[a.mode],
        'code_file': 'notebook.ipynb', 'language': 'python', 'kernel_type': 'notebook', 'is_private': True,
        'enable_gpu': False, 'enable_tpu': False, 'enable_internet': False, 'dataset_sources': datasets,
        'kernel_sources': kernels, 'competition_sources': ['enveda-CASMI26-molecule-id-mass-spectra'] if a.mode in ('parity','confirm') else []}
    (folder/'kernel-metadata.json').write_text(json.dumps(metadata, indent=2))
    print(json.dumps({'folder': str(folder), 'mode': a.mode}))


if __name__ == '__main__':
    main()
