"""Colab worker for H2h (Claude, 26-11; AUDIT 'Pre-registration: H2h'). Expects /content/panels_TRAIN.tar.gz, panels_DEV.tar.gz and
panels_HOLDOUT.tar.gz (uploaded from the T1-cc runs). Usage: python build_colab_h2h.py (writes worker_h2h.py)"""
from __future__ import annotations
import ast, hashlib, json, re
from pathlib import Path

BASE = Path(__file__).resolve().parent; ROOT = BASE.parents[1]; EXP = ROOT/'experiments'
nb = json.loads((EXP/'taxonomy_strategy_20261124/kaggle/casmi26-h2g-blend-eval/notebook.ipynb').read_text())
src = ''.join(''.join(c['source']) for c in nb['cells']); FILES = {}
for line in src.splitlines():
    m = re.match(r"\(W / '([^']+)'\)\.write_text\((.*)\)$", line)
    if m and m.group(1) != 'h2g_blend_eval.py':
        FILES[m.group(1)] = ast.literal_eval(m.group(2))
FILES['score_v24_holdout.py'] = (EXP/'v24_holdout_proof/score_v24_holdout.py').read_text()
FILES['h2h_retrain.py'] = (BASE/'h2h_retrain.py').read_text()
for t in FILES.values():
    ast.parse(t)
worker = f'''"""H2h Colab worker (generated; Claude 26-11)."""
import os, sys, json, hashlib, subprocess, time, tarfile
from pathlib import Path
T0 = time.time(); BASE = Path('/content/h2h'); DATA = BASE/'data'; OUT = BASE/'out'; W = BASE/'src'; PAN = BASE/'panels'
for d in (DATA, OUT, W, PAN):
    d.mkdir(parents=True, exist_ok=True)
def log(**k):
    print(json.dumps({{'t': round(time.time()-T0), **k}}), flush=True)
FILES = {FILES!r}
for n, t in FILES.items():
    (W/n).write_text(t)
for s in ('TRAIN', 'DEV', 'HOLDOUT'):
    with tarfile.open(f'/content/panels_{{s}}.tar.gz') as tf:
        tf.extractall(PAN/s)
subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'kaggle==2.2.5', 'kagglesdk==0.1.38', 'polars', 'pyarrow', 'lightgbm'], check=True)
from kaggle.api.kaggle_api_extended import KaggleApi
API = KaggleApi(); API.authenticate()
def polite(fn, *a, **k):
    for i in range(8):
        try:
            return fn(*a, **k)
        except Exception as e:
            if '429' not in str(e) or i == 7:
                raise
            log(stage='rate_limited', wait=30*2**i); time.sleep(30*2**i)
def get_kernel(slug, pattern=None):
    (DATA/slug).mkdir(parents=True, exist_ok=True); tok = None
    while True:
        files, tok = polite(API.kernels_output, 'develuse/'+slug, str(DATA/slug), file_pattern=pattern, force=True, quiet=True, page_token=tok, page_size=100); time.sleep(1)
        if not tok:
            break
for k in ('casmi26-audit-v4-analysis', 'casmi26-h2e-rkfix', 'casmi26-own-prior-fast', 'casmi26-quantized-np-library'):
    get_kernel(k)
get_kernel('casmi26-fragment-ablation-and-audit', 'experimental_ranker.txt')
ENG = next(p for p in DATA.rglob('experimental_ranker.txt') if hashlib.file_digest(p.open('rb'), 'sha256').hexdigest() == 'e82e37753b61d1fc5a9ac1da665a25eac44fb7a97449e93ec30d9f0659a3c5ff')
RK = next(p.parent for p in (DATA/'casmi26-audit-v4-analysis').rglob('final_config.json'))
H2E = next(p.parents[1] for p in (DATA/'casmi26-h2e-rkfix').rglob('E_spec/features.json'))
POP = next(DATA.rglob('own_pool_popularity.csv')); POPF = next(DATA.rglob('own_pool_popularity.parquet')); QNP = next(p.parent for p in DATA.rglob('kingdom_mask.npy'))
dirs = {{s: sorted({{str(p.parents[1]) for p in (PAN/s).rglob('panels/*.parquet')}}) for s in ('TRAIN', 'DEV', 'HOLDOUT')}}
log(stage='staged', panel_dirs={{k: len(v) for k, v in dirs.items()}})
cmd = [sys.executable, str(W/'h2h_retrain.py'), '--rankers', str(RK), '--h2e', str(H2E), '--engine', str(ENG), '--pop', str(POP), '--popfull', str(POPF),
       '--qnp', str(QNP), '--out', str(OUT)]
for s, flag in (('TRAIN', '--train'), ('DEV', '--dev'), ('HOLDOUT', '--holdout')):
    cmd += [x for d in dirs[s] for x in (flag, d)]
r = subprocess.run(cmd, env={{**os.environ, 'PYTHONPATH': str(W), 'PYTHONUNBUFFERED': '1'}}, capture_output=True, text=True); print(r.stdout[-8000:]); print(r.stderr[-4000:])
with tarfile.open(OUT/'h2h_rankers.tar.gz', 'w:gz') as tf:
    if (OUT/'rankers').exists():
        tf.add(str(OUT/'rankers'), arcname='rankers')
log(stage='done', rc=r.returncode)
'''
ast.parse(worker)
(BASE/'worker_h2h.py').write_text(worker); print(BASE/'worker_h2h.py', hashlib.sha256(worker.encode()).hexdigest()[:16])
