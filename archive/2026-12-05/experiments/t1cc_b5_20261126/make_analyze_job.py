"""Kaggle CPU job: T1-cc B5 analysis (Claude, 26-11). Embeds the analysis modules of the h2g-blend-eval kernel unchanged, plus
score_v24_holdout.py (add_m1) and t1cc_analyze.py. Usage: python make_analyze_job.py"""
from pathlib import Path
import ast, hashlib, json, re

BASE = Path(__file__).resolve().parent; ROOT = BASE.parents[1]; EXP = ROOT/'experiments'
nb = json.loads((EXP/'taxonomy_strategy_20261124/kaggle/casmi26-h2g-blend-eval/notebook.ipynb').read_text())
src = ''.join(''.join(c['source']) for c in nb['cells'])
FILES = {}
for line in src.splitlines():
    m = re.match(r"\(W / '([^']+)'\)\.write_text\((.*)\)$", line)
    if m and m.group(1) != 'h2g_blend_eval.py':
        FILES[m.group(1)] = ast.literal_eval(m.group(2))
FILES['score_v24_holdout.py'] = (EXP/'v24_holdout_proof/score_v24_holdout.py').read_text()
FILES['t1cc_analyze.py'] = (BASE/'t1cc_analyze.py').read_text()
for t in FILES.values():
    ast.parse(t)
SLUG = 'casmi26-t1cc-analyze'


def cell(kind, text):
    c = {'cell_type': kind, 'metadata': {}, 'source': text.splitlines(True), 'id': hashlib.sha256(text.encode()).hexdigest()[:12]}
    if kind == 'code':
        c.update(execution_count=None, outputs=[])
    return c


setup = "import os, sys, json, hashlib, subprocess\nfrom pathlib import Path\nW = Path('/tmp/t1cc_analyze'); W.mkdir(exist_ok=True)\n"
setup += ''.join(f"(W / {n!r}).write_text({t!r})\n" for n, t in FILES.items())
setup += ("INPUT = Path('/kaggle/input'); OUT = Path('/kaggle/working/out'); OUT.mkdir(exist_ok=True)\n"
          "DEV = sorted({str(p.parents[1]) for p in INPUT.rglob('panels/*.parquet') if 't1cc-panels-dev' in str(p)}); assert len(DEV) == 2, DEV\n"
          "HOL = sorted({str(p.parents[1]) for p in INPUT.rglob('panels/*.parquet') if 't1cc-panels-holdout' in str(p)}); assert len(HOL) == 2, HOL\n"
          "SC = next(p.parent for p in INPUT.rglob('t1cc_scores.parquet'))\n"
          "RK = next(p.parent for p in INPUT.rglob('final_config.json') if 'v4-analysis' in str(p))\n"
          "H2E = next(p.parents[1] for p in INPUT.rglob('E_spec/features.json'))\n"
          "ENG = next(p for p in INPUT.rglob('experimental_ranker.txt') if hashlib.file_digest(p.open('rb'), 'sha256').hexdigest() == 'e82e37753b61d1fc5a9ac1da665a25eac44fb7a97449e93ec30d9f0659a3c5ff')\n"
          "POP = next(INPUT.rglob('own_pool_popularity.csv')); POPF = next(INPUT.rglob('own_pool_popularity.parquet'))\n"
          "QNP = next(p.parent for p in INPUT.rglob('kingdom_mask.npy'))\n"
          "cmd = ([sys.executable, str(W / 't1cc_analyze.py')] + [x for d in DEV for x in ('--dev', d)] + [x for d in HOL for x in ('--holdout', d)]\n"
          "       + ['--scores', str(SC), '--rankers', str(RK), '--h2e', str(H2E), '--engine', str(ENG), '--pop', str(POP), '--popfull', str(POPF), '--qnp', str(QNP), '--out', str(OUT)])\n")
run = ("env = {**os.environ, 'PYTHONPATH': str(W), 'PYTHONUNBUFFERED': '1'}\n"
       "p = subprocess.run(cmd, env=env, capture_output=True, text=True)\nprint(p.stdout[-20000:])\n"
       "if p.returncode != 0:\n    print('STDERR:', p.stderr[-8000:]); raise RuntimeError(f'worker exited {p.returncode}')\n"
       "(OUT/'source_manifest.json').write_text(json.dumps({q.name: hashlib.sha256(q.read_bytes()).hexdigest() for q in W.glob('*.py')}, indent=2))\n")
for s in (setup, run):
    ast.parse(s)
folder = BASE/'kaggle'/SLUG; folder.mkdir(parents=True, exist_ok=True)
(folder/'notebook.ipynb').write_text(json.dumps({'nbformat': 4, 'nbformat_minor': 5, 'metadata': {'kernelspec': {'name': 'python3', 'language': 'python', 'display_name': 'Python 3'}},
    'cells': [cell('markdown', '# CASMI26 T1-cc B5 analysis (CPU): V24x + w z(S_cc), cross-fit on DEV, decision on HOLDOUT\n'), cell('code', setup), cell('code', run)]}, indent=1))
(folder/'kernel-metadata.json').write_text(json.dumps({'id': f'develuse/{SLUG}', 'title': SLUG.replace('-', ' '), 'code_file': 'notebook.ipynb', 'language': 'python',
    'kernel_type': 'notebook', 'is_private': True, 'enable_gpu': False, 'enable_tpu': False, 'enable_internet': False, 'dataset_sources': [], 'competition_sources': [],
    'kernel_sources': ['develuse/casmi26-t1cc-score'] + [f'develuse/casmi26-t1cc-panels-{s}-p{p}' for s in ('dev', 'holdout') for p in (0, 1)]
                      + ['develuse/casmi26-audit-v4-analysis', 'develuse/casmi26-h2e-rkfix', 'develuse/casmi26-own-prior-fast', 'develuse/casmi26-fragment-ablation-and-audit',
                         'develuse/casmi26-quantized-np-library']}, indent=2))
print(folder, hashlib.sha256((folder/'notebook.ipynb').read_bytes()).hexdigest()[:16])
