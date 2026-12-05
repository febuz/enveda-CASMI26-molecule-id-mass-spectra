"""Kaggle CPU numerical parity check for the exact V28b CAS9 asset; issue #15.

No fitting, ranking selection, labels or official submission in this notebook.
The original median-Spearman threshold is unchanged. Singleton groups have no
defined rank correlation and are counted separately, rather than called a pass.
"""
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

started = time.monotonic()
inputs = Path('/kaggle/input')
work = Path('/kaggle/working')
pinned = work/'pinned'
wheel_dirs = sorted({str(p.parent) for p in inputs.rglob('rdkit-2026.3.3-*.whl')})
assert wheel_dirs, 'pinned RDKit wheel unavailable'
subprocess.run([sys.executable, '-m', 'pip', 'install', '--no-index', '--no-deps',
                *[x for d in wheel_dirs for x in ('--find-links', d)],
                '--target', str(pinned), 'rdkit==2026.3.3'], check=True)
sys.path.insert(0, str(pinned))
import rdkit
import torch

assert rdkit.__version__ == '2026.03.3'
torch.set_num_threads(2)
asset = next(inputs.rglob('cas9_asset_manifest.json')).parent
asset_manifest = json.loads((asset/'cas9_asset_manifest.json').read_text())
for name, entry in asset_manifest['files'].items():
    assert hashlib.file_digest((asset/name).open('rb'), 'sha256').hexdigest() == entry['sha256'], name
checkpoint_sha = hashlib.file_digest((asset/'cas9.pt').open('rb'), 'sha256').hexdigest()
assert checkpoint_sha.startswith('7687da0f')
sys.path.insert(0, str(asset))
import cas9_overlay as overlay

assert not torch.backends.mha.get_fastpath_enabled()
device = torch.device('cpu')
model = overlay.load(asset/'cas9.pt', device)
payload = next(inputs.rglob('parity_inputs.jsonl'))
manifest = json.loads(payload.with_name('parity_inputs_manifest.json').read_text())
assert hashlib.sha256(payload.read_bytes()).hexdigest() == manifest['payload_sha256']
records = [json.loads(line) for line in payload.read_text().splitlines() if line.strip()]
assert len(records) == manifest['queries'] == 40
reference_path = next(inputs.rglob('cas9_ep8_gpu_reference.json'))
assert hashlib.sha256(reference_path.read_bytes()).hexdigest() == 'e8a06f42ef0294ab3b8cde3ccf853d5d53fb4096c9177dd9a38363701a74c1d8'
gpu_reference = json.loads(reference_path.read_text())
assert gpu_reference['checkpoint_sha256'] == checkpoint_sha
assert gpu_reference['overlay_sha256'] == hashlib.sha256((asset/'cas9_overlay.py').read_bytes()).hexdigest()
assert gpu_reference['payload_sha256'] == manifest['payload_sha256']
reference_by_id = {row['qid']: row for row in gpu_reference['fixture']}
assert len(reference_by_id) == len(records) and set(reference_by_id) == {row['qid'] for row in records}
details = []
all_actual, all_reference = [], []
for record in records:
    expected = reference_by_id[record['qid']]
    assert hashlib.sha256(json.dumps(record['smiles'], separators=(',', ':')).encode()).hexdigest() == expected['smiles_sha256']
    reference = np.asarray(expected['scores'], dtype=np.float64)
    actual = overlay.scores(model, record['spectra'], record['smiles'], device)
    assert len(actual) == len(reference) > 0
    finite = bool(np.isfinite(actual).all() and np.isfinite(reference).all())
    assert finite, record['qid']
    ranks = []
    for vector in (actual, reference):
        _, inverse, counts = np.unique(vector, return_inverse=True, return_counts=True)
        ends = np.cumsum(counts)
        ranks.append((ends - (counts-1)/2)[inverse])
    informative = bool(len(actual) >= 2 and np.ptp(ranks[0]) > 0 and np.ptp(ranks[1]) > 0)
    rho = float(np.corrcoef(*ranks)[0, 1]) if informative else None
    detail = {'qid': record['qid'], 'rows': len(actual), 'finite': finite,
              'informative': informative, 'spearman': rho,
              'max_abs_diff': float(np.max(np.abs(actual-reference))),
              'top1_equal': int(np.argmax(actual)) == int(np.argmax(reference))}
    details.append(detail)
    all_actual.extend(actual.tolist())
    all_reference.extend(reference.tolist())
    print(json.dumps(detail, allow_nan=False), flush=True)
valid_rhos = [d['spearman'] for d in details if d['informative']]
assert valid_rhos
median = float(np.median(valid_rhos))
report = {'status': 'passed' if median >= .99 else 'failed',
          'purpose': 'numerical execution parity; no official quality evidence',
          'queries': len(details), 'informative_queries': len(valid_rhos),
          'undefined_queries': [d for d in details if not d['informative']],
          'median_spearman': median, 'min_spearman': min(valid_rhos),
          'pearson_all': float(np.corrcoef(all_actual, all_reference)[0, 1]),
          'max_abs_diff': max(d['max_abs_diff'] for d in details),
          'checkpoint_sha256': checkpoint_sha,
          'overlay_sha256': hashlib.sha256((asset/'cas9_overlay.py').read_bytes()).hexdigest(),
          'reference_sha256': hashlib.sha256(reference_path.read_bytes()).hexdigest(),
          'reference_platform': {k: v for k, v in gpu_reference.items() if k != 'fixture'},
          'cpu_platform': {'python': sys.version, 'torch': torch.__version__, 'numpy': np.__version__},
          'input_manifest': manifest, 'rdkit': rdkit.__version__,
          'mha_fastpath': torch.backends.mha.get_fastpath_enabled(),
          'seconds': round(time.monotonic()-started, 2), 'details': details}
(work/'parity_review.json').write_text(json.dumps(report, indent=2, allow_nan=False))
print(json.dumps({k: v for k, v in report.items() if k != 'details'}, allow_nan=False), flush=True)
assert report['status'] == 'passed', 'original median-Spearman gate failed'
