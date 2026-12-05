"""Regenerate the V35 FRESHDEV eval kernel notebook from the current msp_score.py (Claude, 01-12; issue #15)."""
import json
from pathlib import Path
HERE = Path(__file__).resolve().parent
score = (HERE/'msp_score.py').read_text()
cell = '''# CASMI26 V35 offline read: ICEBERG + GLACIER on FRESHDEV same-formula groups (Claude, 01-12; issue #15). Own code; env from develuse/casmi26-msp-env.
import hashlib, json, shutil, subprocess, sys, tarfile, time
from pathlib import Path
I, W, T = Path('/kaggle/input'), Path('/kaggle/working'), Path('/kaggle/tmp'); T.mkdir(exist_ok=True)
ITEMS_SHA = {'items_ice.jsonl': '9dd048284c7c8dc7', 'items_gl.jsonl': 'c615f1c88131dec5'}
man_p = next(I.rglob('msp_env_manifest.json')); man = json.loads(man_p.read_text()); tar = man_p.parent/'msp_env.tar'
assert hashlib.file_digest(tar.open('rb'), 'sha256').hexdigest() == man['tar_sha256'], 'env tar hash mismatch'
with tarfile.open(tar) as tf:
    tf.extractall(T, filter='data')
shutil.copy(man_p, T/'msp_env_manifest.json')
D = next(I.rglob('items_ice.jsonl')).parent
for n, h in ITEMS_SHA.items():
    assert hashlib.file_digest((D/n).open('rb'), 'sha256').hexdigest().startswith(h), n
(T/'msp_score.py').write_text(''' + repr(score) + ''')
rep = {'env_tar_sha256': man['tar_sha256']}
for m in ('ice', 'gl'):
    t = time.time()
    r = subprocess.run([man['python'], str(T/'msp_score.py'), '--model', m, '--items', str(D/f'items_{m}.jsonl'), '--out', str(W/f'scores_{m}.jsonl'),
                        '--env', str(T/'msp'), '--work', str(T/f'work_{m}'), '--gpu', '--batch', '64'], capture_output=True, text=True)
    rep[m] = {'rc': r.returncode, 'seconds': round(time.time()-t), 'stdout': r.stdout[-3000:], 'stderr': '\\n'.join(l for l in r.stderr.replace('\\r', '\\n').splitlines() if '%|' not in l)[-6000:]}
    print(json.dumps(rep[m])[:6000], flush=True)
(W/'v35_eval_report.json').write_text(json.dumps(rep, indent=1))
'''
compile(cell, 'cell', 'exec')
nb = {'cells': [{'cell_type': 'code', 'execution_count': None, 'metadata': {}, 'outputs': [], 'source': cell.splitlines(True)}],
      'metadata': {'kernelspec': {'display_name': 'Python 3', 'language': 'python', 'name': 'python3'}, 'language_info': {'name': 'python'}}, 'nbformat': 4, 'nbformat_minor': 4}
(HERE/'kaggle/casmi26-v35-msp-eval/notebook.ipynb').write_text(json.dumps(nb, indent=1) + '\n'); print('eval notebook regenerated')
