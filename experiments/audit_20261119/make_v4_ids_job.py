"""Generate harness-v3 panel kernels (eval = DEV+CONFIRM, train = TRAIN) and the analysis kernel."""
from pathlib import Path
import ast, csv, hashlib, json
BASE = Path(__file__).parent; ROOT = BASE.parents[1]; OLD = ROOT/'experiments/campaign_20261117'


def cell(kind, text):
    c = {'cell_type': kind, 'metadata': {}, 'source': text.splitlines(True), 'id': hashlib.sha256(text.encode()).hexdigest()[:12]}
    if kind == 'code':
        c.update(execution_count=None, outputs=[])
    return c


def write(slug, worker, extra_files, args_code, inputs, timeout, title, packages='["scipy","lightgbm"]', file_paths=None):
    setup = f"from pathlib import Path\nimport sys,subprocess,json,hashlib,gc\nPROJECT=Path('/tmp/{slug}');PROJECT.mkdir(exist_ok=True)\n"
    files = {n: OLD/n for n in ['numeric_contract.py', 'fragment_contract.py', 'polars_catalogue_inference.py', 'isolated_catalog_runtime.py']}
    files.update({n: BASE/n for n in extra_files}); files.update(file_paths or {})
    for n, p in files.items():
        t = p.read_text(); ast.parse(t); setup += f"(PROJECT/{n!r}).write_text({t!r})\n"
    setup += '''INPUT=Path('/kaggle/input');PINNED=PROJECT/'pinned'
dirs=sorted({str(p.parent) for p in INPUT.rglob('rdkit-2026.3.3-*.whl')});assert dirs
subprocess.run([sys.executable,'-m','pip','install','--no-index','--no-deps',*[x for d in dirs for x in ['--find-links',d]],'--target',str(PINNED),'rdkit==2026.3.3'],check=True)
OUT=Path('/kaggle/working/out');OUT.mkdir(exist_ok=True)
''' + args_code
    run = (f"subprocess.run([sys.executable,str(PROJECT/'isolated_catalog_runtime.py'),'--worker',str(PROJECT/{worker!r}),'--pinned',str(PINNED),"
           f"'--extra-packages-json',{packages!r},'--timeout-seconds','{timeout}','--args-json',json.dumps(args)],check=True,timeout={timeout+300})\n"
           "(OUT/'source_manifest.json').write_text(json.dumps({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in PROJECT.glob('*.py')},indent=2))\n")
    for s in (setup, run):
        ast.parse(s)
    folder = BASE/'kaggle'/slug; folder.mkdir(parents=True, exist_ok=True)
    nb = {'nbformat': 4, 'nbformat_minor': 5, 'metadata': {'kernelspec': {'name': 'python3', 'language': 'python', 'display_name': 'Python 3'}},
          'cells': [cell('markdown', f'# {title}\n'), cell('code', setup), cell('code', run)]}
    (folder/'notebook.ipynb').write_text(json.dumps(nb, indent=1))
    (folder/'kernel-metadata.json').write_text(json.dumps({'id': 'develuse/'+slug, 'title': slug.replace('-', ' '), 'code_file': 'notebook.ipynb',
        'language': 'python', 'kernel_type': 'notebook', 'is_private': True, 'enable_gpu': False, 'enable_tpu': False, 'enable_internet': False,
        'dataset_sources': ['develuse/casmi26-ensemble-assets'], 'competition_sources': ['enveda-CASMI26-molecule-id-mass-spectra'],
        'kernel_sources': inputs}, indent=2))
    print(folder)


audit = [r['molecule_id'].split('_')[-1] for r in csv.DictReader((ROOT/'reports/kaggle_ablation_v1/fragment_ablation/audit_per_molecule.csv').open())]
assert len(audit) == 120
ids_args = f'''TRAIN=next(INPUT.rglob('train.parquet'));TEST=next(INPUT.rglob('test.parquet'))
ASSETS=next(INPUT.rglob('references.parquet')).parent;VAL=next(INPUT.rglob('validation_manifest.parquet'))
args=['--train',str(TRAIN),'--test',str(TEST),'--assets',str(ASSETS),'--validation-manifest',str(VAL),'--out',str(OUT),'--audit-keys-json',{json.dumps(json.dumps(audit))}]
'''
write('casmi26-v4-identity-list', 'v4_identity_list.py', ['harness.py', 'harness_v3.py', 'harness_v4.py', 'fragment_contract_v2.py', 'fragment_contract_v3.py', 'entropy_similarity.py', 'v4_identity_list.py'],
      ids_args, [], 3000, 'CASMI26 harness v4 identity list (eval + train) for fold-safe fingerprint training; metadata only')
