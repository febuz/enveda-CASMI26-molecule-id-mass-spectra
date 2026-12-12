"""Trains the Z4 rankers (PREREG_ZOO_Z4_U_20261212, A5) from exported training rows: two processes, one per T4. No scores are computed here."""
import hashlib, json, os, subprocess, sys, time
from pathlib import Path
t0 = time.time()
subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'xgboost==3.0.0'], check=True)
src = next(p.parent for p in Path('/kaggle/input').rglob('spec.json'))
code = next(Path('/kaggle/input').rglob('z4_gpu_train.py'))
out = Path('/kaggle/working')
gpus = subprocess.run(['nvidia-smi', '-L'], capture_output=True, text=True).stdout.strip().splitlines()
print(json.dumps({'gpus': gpus, 'src': str(src), 'code_sha256': hashlib.sha256(code.read_bytes()).hexdigest(), 'install_s': round(time.time() - t0, 1)}), flush=True)
split = [['Z4c', 'Z4e', 'Z4j', 'Z4L', 'Z4u'], ['Z4b', 'Z4be', 'Z4N', 'Z4Ne']]
if len(gpus) < 2:
    split = [split[0] + split[1]]
ps = [subprocess.Popen([sys.executable, '-u', str(code), str(src), str(out / f'gpu{i}'), ','.join(a), 'cuda', '500', '2'], env={**os.environ, 'CUDA_VISIBLE_DEVICES': str(i)}, stdout=open(out / f'gpu{i}.log', 'w'), stderr=subprocess.STDOUT) for i, a in enumerate(split)]
seen = [0] * len(ps)
while any(p.poll() is None for p in ps):
    time.sleep(20)
    for i in range(len(ps)):
        L = (out / f'gpu{i}.log').read_text().splitlines()
        for x in L[seen[i]:]:
            print(f'[gpu{i}]', x[:260], flush=True)
        seen[i] = len(L)
codes = [p.wait() for p in ps]
for i in range(len(ps)):
    print(f'--- gpu{i} einde', codes[i], (out / f'gpu{i}.log').read_text()[-600:], flush=True)
rec = {'models': []}
for i in range(len(ps)):
    r = json.loads((out / f'gpu{i}' / 'train_receipt.json').read_text())
    rec = {**r, 'models': rec['models'] + r['models']}
    for f in (out / f'gpu{i}').glob('Z4*.json'):
        f.rename(out / f.name)
rec.update(gpus=gpus, exit_codes=codes, seconds=round(time.time() - t0, 1))
(out / 'train_receipt.json').write_text(json.dumps(rec, indent=1) + '\n')
print(json.dumps({'stage': 'done', 'models': len(rec['models']), 'exit_codes': codes, 'seconds': rec['seconds']}), flush=True)
sys.exit(max(codes))
