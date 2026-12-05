"""Bounded exact-version metadata/report collector. Never submits to competition."""
import argparse
import ast
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import time
from kaggle.api.kaggle_api_extended import KaggleApi

parser = argparse.ArgumentParser()
parser.add_argument('--max-minutes',type=int,default=15)
args = parser.parse_args()
root = Path(__file__).resolve().parents[2]
out = root/'reports/fragment_gpu_proof_20261203'
out.mkdir(parents=True,exist_ok=True)
kernel = 'develuse/casmi26-fragment-proof-gpu-20261203/1'
api = KaggleApi(); api.authenticate()
pull = out/'gpu_source'; pull.mkdir(exist_ok=True)
api.kernels_pull(kernel,str(pull),metadata=True,quiet=True)
nb = next(pull.glob('*.ipynb'))
notebook = json.loads(nb.read_text())
embedded = []
for cell in notebook['cells']:
    src = cell.get('source','')
    src = ''.join(src) if isinstance(src,list) else src
    if cell['cell_type'] != 'code': continue
    for node in ast.walk(ast.parse(src)):
        if isinstance(node,ast.Call) and isinstance(node.func,ast.Attribute) and node.func.attr=='write_text' and node.args and isinstance(node.args[0],ast.Constant) and isinstance(node.args[0].value,str):
            embedded.append(node.args[0].value)
worker = root/'experiments/fragment_gpu_proof_20261203/worker.py'
assert embedded == [worker.read_text()]
(out/'gpu_source_validation.json').write_text(json.dumps({
    'kernel':kernel,'embedded_worker_exact_match':True,
    'worker_sha256':hashlib.sha256(worker.read_bytes()).hexdigest(),
    'downloaded_notebook_sha256':hashlib.sha256(nb.read_bytes()).hexdigest()},indent=2))
start = time.monotonic()
while True:
    response = api.kernels_status(kernel)
    status = json.loads(str(response))
    receipt = {'kernel':kernel,'checked_utc':datetime.now(timezone.utc).isoformat(),
               'status':status,'elapsed_monitor_seconds':time.monotonic()-start}
    (out/'gpu_status.json').write_text(json.dumps(receipt,indent=2))
    print(json.dumps(receipt),flush=True)
    state = status['status']
    if state in ('COMPLETE','ERROR','CANCEL_ACKNOWLEDGED','CANCELED','CANCELLED'):
        api.kernels_output(kernel,str(out/'gpu'),file_pattern='result.json',force=True,quiet=True,page_size=100)
        break
    if time.monotonic()-start >= args.max_minutes*60:
        break
    time.sleep(30)
