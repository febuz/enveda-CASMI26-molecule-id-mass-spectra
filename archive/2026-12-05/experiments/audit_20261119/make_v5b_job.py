"""Generate the V4 candidate notebook (execution check on the visible test; no submission)."""
from pathlib import Path
import ast, hashlib, json
BASE = Path(__file__).parent; ROOT = BASE.parents[1]; OLD = ROOT/'experiments/campaign_20261117'; GEN = ROOT/'experiments/generalization_20261118'
SLUG = 'casmi26-v5b-prior-bundle'
def cell(kind, text):
    c = {'cell_type': kind, 'metadata': {}, 'source': text.splitlines(True), 'id': hashlib.sha256(text.encode()).hexdigest()[:12]}
    if kind == 'code': c.update(execution_count=None, outputs=[])
    return c
setup = "from pathlib import Path\nimport sys,subprocess,json,hashlib,gc\nPROJECT=Path('/tmp/v4');PROJECT.mkdir(exist_ok=True)\n"
files = {n: OLD/n for n in ['numeric_contract.py', 'fragment_contract.py', 'polars_catalogue_inference.py', 'isolated_catalog_runtime.py']}
files.update({'competition_safe_inference.py': GEN/'competition_safe_inference.py', 'v5b_inference.py': BASE/'v5b_inference.py'})
for n, p in files.items():
    t = p.read_text(); ast.parse(t); setup += f"(PROJECT/{n!r}).write_text({t!r})\n"
setup += '''INPUT=Path('/kaggle/input');PINNED=PROJECT/'pinned'
dirs=sorted({str(p.parent) for p in INPUT.rglob('rdkit-2026.3.3-*.whl')});assert dirs
subprocess.run([sys.executable,'-m','pip','install','--no-index','--no-deps',*[x for d in dirs for x in ['--find-links',d]],'--target',str(PINNED),'rdkit==2026.3.3'],check=True)
tests=list(INPUT.rglob('test.parquet'));assert len(tests)==1;TEST=tests[0];TRAIN=next(INPUT.rglob('train.parquet'))
ASSETS=next(INPUT.rglob('references.parquet')).parent
MODEL=next(p for p in INPUT.rglob('experimental_ranker.txt') if hashlib.file_digest(p.open('rb'),'sha256').hexdigest()=='e82e37753b61d1fc5a9ac1da665a25eac44fb7a97449e93ec30d9f0659a3c5ff')
CACHE=next(INPUT.rglob('structure_cache_manifest.json')).parent;OUT=Path('/kaggle/working')
POPF=next(INPUT.rglob('pool_popularity.csv'))
args=['--train',str(TRAIN),'--test',str(TEST),'--assets',str(ASSETS),'--model',str(MODEL),'--cache',str(CACHE),'--out',str(OUT),'--parity','8','--budget','28000','--pop',str(POPF)]
'''
run = """subprocess.run([sys.executable,str(PROJECT/'isolated_catalog_runtime.py'),'--worker',str(PROJECT/'v5b_inference.py'),'--pinned',str(PINNED),
    '--extra-packages-json','["scipy","lightgbm"]','--timeout-seconds','31000','--args-json',json.dumps(args)],check=True,timeout=31500)
(OUT/'source_manifest.json').write_text(json.dumps({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in PROJECT.glob('*.py')},indent=2))
print({k:v for k,v in json.loads((OUT/'submission_audit.json').read_text()).items() if k!='input_repairs'})
"""
for s in [setup, run]: ast.parse(s)
cells = [cell('markdown', '# CASMI26 V5b: V4 + public prior bundle (0.15 pop + 0.12 spectral-library depositor + 0.12 natural product)\\n\\nPre-registered from the class harness (docs/AUDIT_2026-11-19.rst). Frozen production ranker; library of up to 3 spectra per identity/polarity built from train.parquet at runtime; override at tau 0.7. Parity of the new neighbour path is checked on 8 molecules first. Predicted public LB window 0.22-0.31.\\n'),
         cell('code', setup), cell('code', run)]
folder = BASE/'kaggle'/SLUG; folder.mkdir(parents=True, exist_ok=True)
(folder/'notebook.ipynb').write_text(json.dumps({'nbformat': 4, 'nbformat_minor': 5, 'metadata': {'kernelspec': {'name': 'python3', 'language': 'python', 'display_name': 'Python 3'}}, 'cells': cells}, indent=1))
(folder/'kernel-metadata.json').write_text(json.dumps({'id': 'develuse/'+SLUG, 'title': SLUG.replace('-', ' '), 'code_file': 'notebook.ipynb', 'language': 'python', 'kernel_type': 'notebook',
    'is_private': True, 'enable_gpu': False, 'enable_tpu': False, 'enable_internet': False, 'dataset_sources': ['develuse/casmi26-ensemble-assets', 'dmitriigluzdov/casmi26-pubchem-popularity-prior'],
    'competition_sources': ['enveda-CASMI26-molecule-id-mass-spectra'], 'kernel_sources': ['develuse/casmi26-fragment-ablation-and-audit', 'develuse/casmi26-canonical-structure-cache']}, indent=2))
print(folder)
