"""Bounded Colab GPU fixture for exact V28b ep8; no training or selection."""
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

started = time.monotonic()
subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', '--upgrade', 'kaggle==2.2.5', 'six', 'rdkit==2026.3.3'], check=True)
from kaggle.api.kaggle_api_extended import KaggleApi

api = KaggleApi()
api.authenticate()
root = Path('/content/cas9_ep8_fixture')
root.mkdir(exist_ok=True)
for dataset, names in [
    ('develuse/casmi26-cas9-30m-ep8-20261201', ('cas9.pt', 'cas9_overlay.py', 'cas9_asset_manifest.json')),
    ('develuse/casmi26-v28b-parity-review-20261201', ('parity_inputs.jsonl', 'parity_inputs_manifest.json')),
]:
    for name in names:
        api.dataset_download_file(dataset, name, str(root), force=True, quiet=True, unzip=True)
manifest = json.loads((root/'cas9_asset_manifest.json').read_text())
for name, entry in manifest['files'].items():
    assert hashlib.file_digest((root/name).open('rb'), 'sha256').hexdigest() == entry['sha256']
checkpoint_sha = hashlib.file_digest((root/'cas9.pt').open('rb'), 'sha256').hexdigest()
assert checkpoint_sha == '7687da0f51c2cd626eb05359fda1892eb70d3ca6f3884ab793505ce92a7ceddb'
inputs_manifest = json.loads((root/'parity_inputs_manifest.json').read_text())
assert hashlib.sha256((root/'parity_inputs.jsonl').read_bytes()).hexdigest() == inputs_manifest['payload_sha256']
import numpy as np
import rdkit
import torch

assert torch.cuda.is_available() and rdkit.__version__ == '2026.03.3'
sys.path.insert(0, str(root))
import cas9_overlay as overlay

device = torch.device('cuda')
model = overlay.load(root/'cas9.pt', device)
records = [json.loads(line) for line in (root/'parity_inputs.jsonl').read_text().splitlines() if line.strip()]
fixture = []
for record in records:
    score = overlay.scores(model, record['spectra'], record['smiles'], device)
    assert np.isfinite(score).all()
    fixture.append({'qid': record['qid'], 'scores': score.tolist(),
                    'smiles_sha256': hashlib.sha256(json.dumps(record['smiles'], separators=(',', ':')).encode()).hexdigest()})
    print(json.dumps({'qid': record['qid'], 'scores': len(score)}), flush=True)
report = {'purpose': 'exact ep8 GPU numerical fixture, not model-quality evaluation',
          'checkpoint_sha256': checkpoint_sha,
          'overlay_sha256': hashlib.sha256((root/'cas9_overlay.py').read_bytes()).hexdigest(),
          'payload_sha256': inputs_manifest['payload_sha256'],
          'torch': torch.__version__, 'numpy': np.__version__, 'rdkit': rdkit.__version__,
          'gpu': torch.cuda.get_device_name(), 'mha_fastpath': torch.backends.mha.get_fastpath_enabled(),
          'queries': len(fixture), 'rows': sum(len(r['scores']) for r in fixture),
          'seconds': round(time.monotonic()-started, 2), 'fixture': fixture}
destination = Path('/content/cas9_ep8_gpu_reference.json')
destination.write_text(json.dumps(report, allow_nan=False))
print(json.dumps({key: value for key, value in report.items() if key != 'fixture'}), flush=True)
print('fixture_sha256', hashlib.sha256(destination.read_bytes()).hexdigest(), flush=True)
