"""Trains fold or final models of one Z4 arm (PREREG_ZOO_Z4_U_20261212) on Kaggle processors, from the exported training rows. No scores are computed here."""
import hashlib, json, os, subprocess, sys, time
from pathlib import Path
ARMS, WHAT = '@ARMS@', '@WHAT@'
t0 = time.time()
subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'xgboost==3.0.0'], check=True)
src = next(p.parent for p in Path('/kaggle/input').rglob('spec.json'))
code = next(Path('/kaggle/input').rglob('z4_gpu_train.py'))
print(json.dumps({'cpus': os.cpu_count(), 'arms': ARMS, 'what': WHAT, 'code_sha256': hashlib.sha256(code.read_bytes()).hexdigest(), 'install_s': round(time.time() - t0, 1)}), flush=True)
sys.exit(subprocess.run([sys.executable, '-u', str(code), str(src), '/kaggle/working', ARMS, 'cpu', '500', str(os.cpu_count()), WHAT]).returncode)
