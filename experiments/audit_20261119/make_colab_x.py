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
