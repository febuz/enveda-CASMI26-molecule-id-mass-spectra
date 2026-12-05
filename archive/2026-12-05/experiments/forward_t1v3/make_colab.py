"""Colab GPU notebook for the full T1-v3 run (owner 24-11: "je kan de colab gpu gebruiken"). Same worker and isolated no-pandas runtime as
the Kaggle jobs. Kaggle credentials come only from Colab Secrets (KAGGLE_API_TOKEN / KAGGLE_KEY), never from code or outputs; the
pattern follows the existing CASMI26_Colab notebooks. Inputs are verified by SHA-256 against the pinned v5 manifest. Outputs go to
Drive (CASMI26_Colab/results/t1v3_<utc>) and to a private Kaggle dataset develuse/casmi26-t1v3-colab for the stage-2 integration.
Usage: python make_colab.py score=raw|cc [out=<path to .ipynb>]. Attribution: Claude (Opus 5.5), 24-11."""
from pathlib import Path
import ast, hashlib, json, sys

BASE = Path(__file__).resolve().parent; ROOT = BASE.parents[1]
arg = dict(x.split('=', 1) for x in sys.argv[1:] if '=' in x)
SCORE = arg['score']; assert SCORE in ('raw', 'cc')
OUTNB = Path(arg.get('out', str(Path.home()/'Library/CloudStorage/GoogleDrive-ehhauwert@gmail.com/My Drive/CASMI26_Colab/casmi26_colab_t1v3_forward_model.ipynb')))
SRC = {'train_t1v3.py': BASE/'train_t1v3.py', 't1v3_model.py': BASE/'t1v3_model.py', 't1_fragments.py': ROOT/'experiments/forward_t1/t1_fragments.py',
       't1_model.py': ROOT/'experiments/forward_t1/t1_model.py', 'train_t1_v2.py': ROOT/'experiments/breakthrough_20261123/train_t1_v2.py',
       'fpnet_train.py': ROOT/'experiments/fpnet_20261119/fpnet_train.py', 'isolated_catalog_runtime.py': ROOT/'experiments/campaign_20261117/isolated_catalog_runtime.py'}
PIN = json.loads((ROOT/'experiments/checkpoint_guard_20261124/foldsafe_v5_manifest.json').read_text())['files']
TORCH = ["scipy", "lightgbm", "torch", "sympy", "mpmath", "networkx", "jinja2", "markupsafe", "filelock", "fsspec", "nvidia", "triton", "functorch", "torchgen"]


def cell(kind, text):
    c = {'cell_type': kind, 'metadata': {}, 'source': text.splitlines(True), 'id': hashlib.sha256(text.encode()).hexdigest()[:12]}
    if kind == 'code':
        c.update(execution_count=None, outputs=[])
    return c


md = f"""# CASMI26 · T1-v3 voorwaarts fragmentatiemodel (Colab GPU, zero-trust, foldveilig)

Hoofdstuk 115 en de AUDIT-vastlegging van 24-11. **Starten:** Runtime → Change runtime type → GPU (A100 of L4) → Run all.
Vereist het Colab-geheim `KAGGLE_API_TOKEN` (of `KAGGLE_KEY`), dat de andere CASMI26-notebooks ook gebruiken. Het geheim
komt nooit in code of uitvoer.

- Training: [M+H]+-spectra buiten de 3.110 v5-uitsluitingen (DEV-1000 + CONFIRM-200 + v4-harnas); twee folds op het generieke Murcko-skelet.
- Evaluatie: alleen het DEV-cohort; CONFIRM-sleutels worden bij het laden weggefilterd en nooit gescoord.
- Beslisscore vooraf vastgelegd: **{SCORE}** (uit de T1-cc-toets).
- Uitvoer: Drive `CASMI26_Colab/results/t1v3_<utc>/` en de privé Kaggle-dataset `develuse/casmi26-t1v3-colab`.
"""
c1 = """import os, sys, json, subprocess, hashlib, time
from pathlib import Path
import torch
assert torch.cuda.is_available(), 'Kies een GPU-runtime (A100 of L4)'
print(torch.cuda.get_device_name(0))
from google.colab import userdata
os.makedirs('/root/.kaggle', exist_ok=True); tok = None
for name in ('KAGGLE_API_TOKEN', 'KAGGLE_KEY'):
    try:
        tok = userdata.get(name)
        if tok: break
    except Exception:
        pass
assert tok, 'Voeg KAGGLE_API_TOKEN of KAGGLE_KEY toe aan Colab Secrets'
if tok.strip().startswith('{'):
    Path('/root/.kaggle/kaggle.json').write_text(tok.strip())
else:
    Path('/root/.kaggle/kaggle.json').write_text(json.dumps({'username': 'develuse', 'key': tok.strip()}))
    Path('/root/.kaggle/access_token').write_text(tok.strip()); os.chmod('/root/.kaggle/access_token', 0o600)   # newer CLI reads this file
os.chmod('/root/.kaggle/kaggle.json', 0o600); del tok
subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'polars', 'pyarrow', 'kaggle'], check=True)
PROJECT = Path('/content/t1v3'); PINNED = PROJECT/'pinned'; DATA = PROJECT/'data'; OUT = PROJECT/'out'
for d in (PROJECT, DATA, OUT): d.mkdir(parents=True, exist_ok=True)
subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', '--no-deps', '--target', str(PINNED), 'rdkit==2026.3.3'], check=True)
"""
c2 = f"""subprocess.run(['kaggle', 'competitions', 'download', '-c', 'enveda-CASMI26-molecule-id-mass-spectra', '-f', 'train.parquet', '-p', str(DATA)], check=True)
import zipfile
z = DATA/'train.parquet.zip'
if z.exists():
    with zipfile.ZipFile(z) as zf: zf.extractall(DATA)
    z.unlink()
subprocess.run(['kaggle', 'kernels', 'output', 'develuse/casmi26-fpnet-foldsafe-v5', '-p', str(DATA/'v5')], check=True)
subprocess.run(['kaggle', 'kernels', 'output', 'develuse/casmi26-fresh-np-manifest', '-p', str(DATA/'fresh')], check=True)
TRAIN = next(DATA.rglob('train.parquet'))
V5 = [p.parent for p in (DATA/'v5').rglob('fpnet_config.json')]; assert len(V5) == 1, V5; V5 = V5[0]
PIN = {PIN!r}
got = {{n: hashlib.sha256((V5/n).read_bytes()).hexdigest() for n in PIN}}
assert got == PIN, ('v5 bundle differs from the pinned manifest', got)
assert sorted(p.name for p in V5.glob('fpnet_*.pt')) == ['fpnet_mlp.pt']
FRESH = [p.parent for p in (DATA/'fresh').rglob('fresh_np_manifest.parquet')]; assert len(FRESH) == 1; FRESH = FRESH[0]
print('inputs verified', TRAIN, V5, FRESH)
"""
c3 = "".join(f"(PROJECT/{n!r}).write_text({p.read_text()!r})\n" for n, p in SRC.items())
for p in SRC.values():
    ast.parse(p.read_text())
c4 = f"""args = ['--train', str(TRAIN), '--fpnet', str(V5), '--fresh', str(FRESH), '--out', str(OUT), '--score', {SCORE!r},
        '--max-structures', '120000', '--epochs', '6', '--workers', str(min(8, os.cpu_count() or 4)), '--budget', '21600']
t0 = time.time()
with open(OUT/'worker.log', 'w') as log:
    p = subprocess.run([sys.executable, str(PROJECT/'isolated_catalog_runtime.py'), '--worker', str(PROJECT/'train_t1v3.py'), '--pinned', str(PINNED),
                        '--extra-packages-json', json.dumps({TORCH!r}), '--timeout-seconds', '23000', '--gpu', '--args-json', json.dumps(args)],
                       stdout=log, stderr=subprocess.STDOUT)
print(open(OUT/'worker.log').read()[-8000:]); print('seconds', round(time.time()-t0), 'returncode', p.returncode)
(OUT/'source_manifest.json').write_text(json.dumps({{q.name: hashlib.sha256(q.read_bytes()).hexdigest() for q in PROJECT.glob('*.py')}}, indent=2))
assert p.returncode == 0, 'worker failed'
"""
c5 = """import shutil
stamp = time.strftime('%Y%m%dT%H%MZ', time.gmtime())
pub = PROJECT/'publish'; shutil.copytree(OUT, pub, dirs_exist_ok=True)
(pub/'dataset-metadata.json').write_text(json.dumps({'title': 'casmi26-t1v3-colab', 'id': 'develuse/casmi26-t1v3-colab', 'licenses': [{'name': 'CC-BY-4.0'}]}))
r = subprocess.run(['kaggle', 'datasets', 'create', '-p', str(pub), '-r', 'zip'], capture_output=True, text=True)
if r.returncode != 0 or 'already' in (r.stdout + r.stderr).lower():
    r = subprocess.run(['kaggle', 'datasets', 'version', '-p', str(pub), '-m', f't1v3 {stamp}', '-r', 'zip'], capture_output=True, text=True)
print(r.stdout[-1500:], r.stderr[-1500:]); print(open(OUT/'t1v3_report.json').read()[:3000])
"""
c6 = """# Optional: copy to Drive (asks for Drive permission once)
from google.colab import drive
drive.mount('/content/drive')
dest = Path('/content/drive/MyDrive/CASMI26_Colab/results')/f't1v3_{stamp}'; shutil.copytree(OUT, dest); print('Drive:', dest)
"""
for s in (c1, c2, c3, c4, c5, c6):
    ast.parse(s)
nb = {'nbformat': 4, 'nbformat_minor': 5, 'metadata': {'kernelspec': {'name': 'python3', 'display_name': 'Python 3'}, 'accelerator': 'GPU',
      'colab': {'provenance': [], 'gpuType': 'A100'}},
      'cells': [cell('markdown', md), cell('code', c1), cell('code', c2), cell('code', c3), cell('code', c4), cell('code', c5), cell('code', c6)]}
OUTNB.write_text(json.dumps(nb, indent=1))
print(OUTNB, hashlib.sha256(OUTNB.read_bytes()).hexdigest())
