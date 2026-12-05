"""Generate the Kaggle CPU notebook for the pre-registered consensus-gate audit."""
from pathlib import Path
import ast, csv, hashlib, json
BASE = Path(__file__).parent; ROOT = BASE.parents[1]; OLD = ROOT/'experiments/campaign_20261117'
SLUG = 'casmi26-margin-consensus-audit'


def cell(kind, text):
    c = {'cell_type': kind, 'metadata': {}, 'source': text.splitlines(True), 'id': hashlib.sha256(text.encode()).hexdigest()[:12]}
    if kind == 'code':
        c.update(execution_count=None, outputs=[])
    return c


audit = [r['molecule_id'].split('_')[-1] for r in csv.DictReader((ROOT/'reports/kaggle_ablation_v1/fragment_ablation/audit_per_molecule.csv').open())]
assert len(audit) == 120 and all(len(k) == 14 for k in audit)
setup = "from pathlib import Path\nimport sys,subprocess,json,hashlib,gc\nPROJECT=Path('/tmp/audit_harness');PROJECT.mkdir(exist_ok=True)\n"
files = {n: OLD/n for n in ['numeric_contract.py', 'fragment_contract.py', 'polars_catalogue_inference.py', 'isolated_catalog_runtime.py']}
files['harness.py'] = BASE/'margin_harness.py'
for n, p in files.items():
    text = p.read_text(); ast.parse(text); setup += f"(PROJECT/{n!r}).write_text({text!r})\n"
setup += f'''INPUT=Path('/kaggle/input');PINNED=PROJECT/'pinned'
dirs=sorted({{str(p.parent) for p in INPUT.rglob('rdkit-2026.3.3-*.whl')}});assert dirs
subprocess.run([sys.executable,'-m','pip','install','--no-index','--no-deps',*[x for d in dirs for x in ['--find-links',d]],'--target',str(PINNED),'rdkit==2026.3.3'],check=True)
TRAIN=next(p for p in INPUT.rglob('train.parquet'));TEST=next(p for p in INPUT.rglob('test.parquet'))
ASSETS=next(INPUT.rglob('references.parquet')).parent;VAL=next(INPUT.rglob('validation_manifest.parquet'))
MODEL=next(p for p in INPUT.rglob('experimental_ranker.txt') if hashlib.file_digest(p.open('rb'),'sha256').hexdigest()=='e82e37753b61d1fc5a9ac1da665a25eac44fb7a97449e93ec30d9f0659a3c5ff')
CACHE=next(INPUT.rglob('structure_cache_manifest.json')).parent
OUT=Path('/kaggle/working/harness');OUT.mkdir(exist_ok=True)
args=['--train',str(TRAIN),'--test',str(TEST),'--assets',str(ASSETS),'--model',str(MODEL),'--cache',str(CACHE),'--out',str(OUT),
      '--validation-manifest',str(VAL),'--audit-keys-json',{json.dumps(json.dumps(audit))}]
'''
run = """subprocess.run([sys.executable,str(PROJECT/'isolated_catalog_runtime.py'),'--worker',str(PROJECT/'harness.py'),'--pinned',str(PINNED),
    '--extra-packages-json','["scipy","lightgbm"]','--timeout-seconds','41000','--args-json',json.dumps(args)],check=True,timeout=41500)
(OUT/'source_manifest.json').write_text(json.dumps({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in PROJECT.glob('*.py')},indent=2))
print(json.dumps(json.loads((OUT/'harness_summary.json').read_text())['lb_proxy'],indent=1))
"""
for s in [setup, run]:
    ast.parse(s)
cells = [cell('markdown', '# CASMI26 independent audit: consensus-gated library hits\n\nFresh hash-selected identities, excluding the frozen ranker development set and the 19-Nov audit. Compare production and V4 with one pre-registered rule: promote a library match only when similarity is at least 0.70 in two query spectra, or (for a single spectrum) the best hit is at least 0.90 and leads the runner-up by at least 0.10. No threshold tuning on this panel. Class 1/2/3, clean/perturbed, identity-level paired bootstrap; coverage-adjusted LB proxy disclosed as uncalibrated.\n'),
         cell('code', setup), cell('code', run)]
folder = BASE/'kaggle'/SLUG; folder.mkdir(parents=True, exist_ok=True)
(folder/'notebook.ipynb').write_text(json.dumps({'nbformat': 4, 'nbformat_minor': 5, 'metadata': {'kernelspec': {'name': 'python3', 'language': 'python', 'display_name': 'Python 3'}}, 'cells': cells}, indent=1))
(folder/'kernel-metadata.json').write_text(json.dumps({'id': 'develuse/'+SLUG, 'title': SLUG.replace('-', ' '), 'code_file': 'notebook.ipynb', 'language': 'python',
    'kernel_type': 'notebook', 'is_private': True, 'enable_gpu': False, 'enable_tpu': False, 'enable_internet': False,
    'dataset_sources': ['develuse/casmi26-ensemble-assets'], 'competition_sources': ['enveda-CASMI26-molecule-id-mass-spectra'],
    'kernel_sources': ['develuse/casmi26-fragment-ablation-and-audit', 'develuse/casmi26-canonical-structure-cache']}, indent=2))
print(folder)
