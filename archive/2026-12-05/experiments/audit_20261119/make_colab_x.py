"""Generate the Colab notebook for the pre-registered X2/X4/X5 experiments and write it to the owner's Drive (ehhauwert).
Attribution: Claude (Opus 5.5), 22-11. Token only via Colab Secrets (KAGGLE_API_TOKEN); results back to Drive."""
from pathlib import Path
import ast, hashlib, json
BASE = Path(__file__).parent
DRIVE = Path.home()/'Library/CloudStorage/GoogleDrive-ehhauwert@gmail.com/My Drive/CASMI26_Colab'


def cell(kind, text):
    c = {'cell_type': kind, 'metadata': {}, 'source': text.splitlines(True), 'id': hashlib.sha256(text.encode()).hexdigest()[:12]}
    if kind == 'code':
        c.update(execution_count=None, outputs=[])
    return c


files = {n: (BASE/n).read_text() for n in ('x_experiments.py', 'analyze_v3.py', 'analyze_v4.py', 'selection_guard.py')}
for s in files.values():
    ast.parse(s)
md = ('# CASMI26: pre-registered experiments X2, X4, X5 (Colab)\n\n'
      '**Attribution:** script and notebook by Claude (Opus 5.5), 22-11-2026. Pre-registration: `docs/AUDIT_2026-11-19.rst` '
      '("Experiments X1–X6" and "Amendment X5"); theory: monograph chapter 80.\n\n'
      '1. Runtime: CPU with High-RAM is enough (no GPU needed).\n'
      '2. Secrets (key icon): `KAGGLE_API_TOKEN` with notebook access. Never paste the token into a cell.\n'
      '3. Run all. The result goes to `MyDrive/CASMI26_Colab/results/x_experiments.json`, where Claude reads it via the Drive mount.\n')
setup = ("import os, subprocess, sys\nfrom google.colab import drive, userdata\ndrive.mount('/content/drive')\n"
         "os.environ['KAGGLE_API_TOKEN'] = userdata.get('KAGGLE_API_TOKEN')   # Colab Secret; never printed or stored\n"
         "subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'kaggle==2.2.5', 'polars', 'lightgbm', 'scipy'], check=True)\n")
write = "from pathlib import Path\nW = Path('/content/x'); W.mkdir(exist_ok=True)\n" + ''.join(f"(W/{n!r}).write_text({s!r})\n" for n, s in files.items())
fetch = ("from kaggle.api.kaggle_api_extended import KaggleApi\napi = KaggleApi(); api.authenticate()\n"
         "for slug in ['casmi26-audit-v4-np-eval', 'casmi26-audit-v4-fpscore', 'casmi26-audit-v4-analysis', 'casmi26-own-prior-fast']:\n"
         "    d = W/'in'/slug; d.mkdir(parents=True, exist_ok=True)\n"
         "    if not any(d.iterdir()):\n"
         "        api.kernels_output('develuse/'+slug, path=str(d), quiet=True); print('downloaded', slug)\n")
run = ("out = Path('/content/drive/MyDrive/CASMI26_Colab/results'); out.mkdir(parents=True, exist_ok=True)\n"
       "pop = next((W/'in'/'casmi26-own-prior-fast').rglob('own_pool_popularity.csv'))\n"
       "r = subprocess.run([sys.executable, str(W/'x_experiments.py'), '--panels', str(W/'in'/'casmi26-audit-v4-np-eval'), '--fp', str(W/'in'/'casmi26-audit-v4-fpscore'),\n"
       "                    '--rankers', str(W/'in'/'casmi26-audit-v4-analysis'), '--pop', str(pop), '--out', str(out)], cwd=str(W), capture_output=True, text=True)\n"
       "print(r.stdout[-4000:]); print(r.stderr[-4000:])\n")
for s in (setup, write, fetch, run):
    ast.parse(s)
nb = {'nbformat': 4, 'nbformat_minor': 5, 'metadata': {'kernelspec': {'name': 'python3', 'display_name': 'Python 3'}, 'colab': {'provenance': []}},
      'cells': [cell('markdown', md), cell('code', setup), cell('code', write), cell('code', fetch), cell('code', run)]}
DRIVE.mkdir(parents=True, exist_ok=True); (DRIVE/'results').mkdir(exist_ok=True)
(DRIVE/'casmi26_x_experiments.ipynb').write_text(json.dumps(nb, indent=1)); print(DRIVE/'casmi26_x_experiments.ipynb')


# ---- second notebook: X3 APRIOR (needs competition data + harness modules for exact DEV group reproduction)
import csv
ROOT = BASE.parents[1]; OLD = ROOT/'experiments/campaign_20261117'
f3 = {n: (BASE/n).read_text() for n in ('x3_aprior.py', 'x_experiments.py', 'analyze_v3.py', 'analyze_v4.py', 'selection_guard.py', 'harness_v4.py', 'harness_v3.py',
                                       'harness.py', 'entropy_similarity.py', 'fragment_contract_v2.py', 'fragment_contract_v3.py')}
f3.update({n: (OLD/n).read_text() for n in ('numeric_contract.py', 'fragment_contract.py', 'polars_catalogue_inference.py')})
for s in f3.values():
    ast.parse(s)
audit = [r['molecule_id'].split('_')[-1] for r in csv.DictReader((ROOT/'reports/kaggle_ablation_v1/fragment_ablation/audit_per_molecule.csv').open())]
md3 = md.replace('X2, X4, X5', 'X3 (APRIOR)').replace('x_experiments.json', 'x3_aprior.json')
setup3 = setup.replace("'scipy']", "'scipy', 'rdkit==2026.3.3', 'pyarrow']")
write3 = "from pathlib import Path\nW = Path('/content/x3'); W.mkdir(exist_ok=True)\n" + ''.join(f"(W/{n!r}).write_text({s!r})\n" for n, s in f3.items())
fetch3 = ("from kaggle.api.kaggle_api_extended import KaggleApi\napi = KaggleApi(); api.authenticate()\n"
          "for slug in ['casmi26-audit-v4-np-eval', 'casmi26-audit-v4-fpscore', 'casmi26-audit-v4-analysis', 'casmi26-own-prior-fast']:\n"
          "    d = W/'in'/slug; d.mkdir(parents=True, exist_ok=True)\n"
          "    if not any(d.iterdir()):\n        api.kernels_output('develuse/'+slug, path=str(d), quiet=True); print('downloaded', slug)\n"
          "c = W/'in'/'comp'; c.mkdir(parents=True, exist_ok=True)\n"
          "for fn in ('train.parquet', 'test.parquet'):\n"
          "    if not (c/fn).exists():\n        api.competition_download_file('enveda-CASMI26-molecule-id-mass-spectra', fn, path=str(c), quiet=True)\n"
          "import zipfile\nfor z in c.glob('*.zip'):\n    zipfile.ZipFile(z).extractall(c); z.unlink()\n"
          "a = W/'in'/'assets'; a.mkdir(parents=True, exist_ok=True)\n"
          "for fn in ('coconut_catalog.parquet', 'validation_manifest.parquet'):\n"
          "    if not (a/fn).exists():\n        api.dataset_download_file('develuse/casmi26-ensemble-assets', fn, path=str(a), quiet=True)\n"
          "for z in a.glob('*.zip'):\n    zipfile.ZipFile(z).extractall(a); z.unlink()\n")
run3 = ("out = Path('/content/drive/MyDrive/CASMI26_Colab/results'); out.mkdir(parents=True, exist_ok=True)\n"
        "pf = W/'in'/'casmi26-own-prior-fast'\n"
        f"r = subprocess.run([sys.executable, str(W/'x3_aprior.py'), '--train', str(W/'in'/'comp'/'train.parquet'), '--test', str(W/'in'/'comp'/'test.parquet'),\n"
        "                    '--assets', str(W/'in'/'assets'), '--validation-manifest', str(W/'in'/'assets'/'validation_manifest.parquet'),\n"
        "                    '--panels', str(W/'in'/'casmi26-audit-v4-np-eval'), '--fp', str(W/'in'/'casmi26-audit-v4-fpscore'), '--rankers', str(W/'in'/'casmi26-audit-v4-analysis'),\n"
        "                    '--pop', str(next(pf.rglob('own_pool_popularity.csv'))), '--popfull', str(next(pf.rglob('own_pool_popularity.parquet'))),\n"
        f"                    '--audit-keys-json', {json.dumps(json.dumps(audit))}, '--out', str(out)], cwd=str(W), capture_output=True, text=True)\n"
        "print(r.stdout[-4000:]); print(r.stderr[-4000:])\n")
for s in (setup3, write3, fetch3, run3):
    ast.parse(s)
nb3 = {'nbformat': 4, 'nbformat_minor': 5, 'metadata': nb['metadata'],
       'cells': [cell('markdown', md3), cell('code', setup3), cell('code', write3), cell('code', fetch3), cell('code', run3)]}
(DRIVE/'casmi26_x3_aprior.ipynb').write_text(json.dumps(nb3, indent=1)); print(DRIVE/'casmi26_x3_aprior.ipynb')
