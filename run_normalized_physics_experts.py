"""API-only controller for the preregistered loss-scale correction."""
from pathlib import Path
import datetime
import fcntl
import hashlib
import json
import subprocess
import sys
import time
import requests
from kaggle.api.kaggle_api_extended import KaggleApi
from tracking import record

ROOT = Path(__file__).parent
BASE = ROOT / 'experiments/physics_router_20261118'
OUT = ROOT / 'reports/progress_20261118/physics_router/normalized_control'
OUT.mkdir(parents=True, exist_ok=True)
lock = (ROOT / '.normalized_physics_experts.lock').open('a+')
fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
SLUG = 'casmi26-quantum-normalized-experts'
api = KaggleApi()
api.authenticate()

def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()

def save(name, value):
    (OUT / name).write_text(json.dumps(value, indent=2, allow_nan=False))

def read(fn, *args, **kwargs):
    while True:
        try:
            return fn(*args, **kwargs)
        except (requests.exceptions.ConnectionError, requests.exceptions.Timeout, requests.exceptions.HTTPError) as error:
            code = getattr(getattr(error, 'response', None), 'status_code', None)
            if isinstance(error, requests.exceptions.HTTPError) and code not in [408, 429, 500, 502, 503, 504]:
                raise
            save('transient_read_error.json', {'utc': now(), 'operation': fn.__name__, 'http_status': code})
            time.sleep(45)

try:
    folder = BASE / 'kaggle' / SLUG
    plan = json.loads((BASE / 'normalized_experts_plan.json').read_text())
    assert hashlib.sha256((BASE / 'train_normalized_experts.py').read_bytes()).hexdigest() == plan['worker_sha256']
    assert hashlib.sha256((folder / 'notebook.ipynb').read_bytes()).hexdigest() == plan['notebook_sha256']
    if not (OUT / 'push.json').exists():
        assert not (OUT / 'push_intent.json').exists(), 'Inspect unresolved mutation before retry'
        save('frozen_plan.json', {'utc': now(), **plan})
        save('push_intent.json', {'utc': now(), 'ref': 'develuse/' + SLUG, 'notebook_sha256': plan['notebook_sha256']})
        result = json.loads(str(api.kernels_push(str(folder), timeout=1800)))
        save('push.json', {'utc': now(), 'result': result})
        assert not result.get('error')
    while True:
        state = read(api.kernels_status, 'develuse/' + SLUG)
        status = getattr(state.status, 'name', str(state.status)).upper()
        save('status.json', {'utc': now(), 'state': status})
        if status == 'COMPLETE':
            break
        if status in ['ERROR', 'CANCELLED', 'CANCELED']:
            raw = read(api.kernels_logs, 'develuse/' + SLUG)
            try:
                raw = ''.join(row.get('data', '') for row in json.loads(raw))
            except Exception:
                raw = str(raw)
            (OUT / 'failure.log').write_text(raw[-300000:])
            raise RuntimeError('Remote normalized experts failed; no retry or promotion')
        time.sleep(45)
    receipts = OUT / 'receipts'
    receipts.mkdir(exist_ok=True)
    read(api.kernels_output, 'develuse/' + SLUG + '/1', path=str(receipts), file_pattern=r'(^|/)(physics_experts_report.json|frozen_experts_selection.json|source_manifest.json)$', quiet=True)
    report = json.loads(next(receipts.rglob('physics_experts_report.json')).read_text())
    assert report['query_weight_scale_preserved'] and not report['production_promoted']
    assert all(fit['uniform_gate_matches_global'] for fit in report['fits'])
    save('final_outcome.json', report)
    record({'version': '2026-11-18.physics.ranking_experts.normalized.v1', 'status': report['status'],
        'code_sha256': plan['worker_sha256'], 'kernel_version': 1, 'kaggle_tested': True,
        'local_tested': False, 'colab_tested': False, 'kaggle_runtime_seconds': report['seconds'],
        'physics_expert_selection': report['chosen'], 'query_weight_scale_preserved': True,
        'notes': 'Fold-specific query loss normalization controls regularization scale; grouped/source-transfer consumed development; no fresh confirmation or production promotion.'})
    save('promotion_gate.json', {'utc': now(), 'development_candidate_available': report['chosen'] is not None,
        'fresh_identification_confirmation_done': False, 'production_promoted': False,
        'official_submission_requested': False, 'gold_probability': None})
    result = subprocess.run([sys.executable, 'publish_github.py'], cwd=ROOT, capture_output=True, text=True)
    save('github_publication.json', {'utc': now(), 'returncode': result.returncode, 'stdout': result.stdout, 'stderr': result.stderr})
    print(json.dumps({'status': report['status'], 'chosen': report['chosen'], 'production_promoted': False}), flush=True)
except Exception as error:
    save('controller_failure.json', {'utc': now(), 'error_type': type(error).__name__, 'error': str(error)[:600], 'mutation_retried': False})
    raise
