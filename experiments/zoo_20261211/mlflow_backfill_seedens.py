"""Backfill: seed-ensemble reads A-H (PREREG_SEEDENS_20261211.md) into MLflow experiment casmi26/seedens. Read-only on the inputs."""
import glob, hashlib, json
from pathlib import Path
import mlflow
D = Path('/media/knight2/claude-data/knight1/seedens_20261211')
mlflow.set_tracking_uri('http://127.0.0.1:5026'); mlflow.set_experiment('casmi26/seedens')
pre = hashlib.sha256((D / 'PREREG_SEEDENS_20261211.md').read_bytes()).hexdigest()[:16]
n = 0
for f in sorted(D.glob('seedens_read*.json')):
    r = json.loads(f.read_text()); tag = f.stem.replace('seedens_read', '') or '_a'
    with mlflow.start_run(run_name=f'seedens-read{tag}'):
        mlflow.set_tags({'prereg_sha16': pre, 'result_sha16': hashlib.sha256(f.read_bytes()).hexdigest()[:16], 'source': str(f),
                         'code_sha16': str(r.get('code_sha256', ''))[:16], 'verdict': str(r.get('verdict_D') or r.get('verdict_H') or r.get('verdict') or '')})
        for name, s in (r.get('strata') or {}).items():
            for k, v in s.items():
                if isinstance(v, (int, float)):
                    mlflow.log_metric(f'{name}.{k}', float(v))
                elif isinstance(v, list) and len(v) == 2 and all(isinstance(x, (int, float)) for x in v):
                    mlflow.log_metric(f'{name}.{k}_lo', float(v[0])); mlflow.log_metric(f'{name}.{k}_hi', float(v[1]))
        for k, v in r.items():
            if isinstance(v, (int, float)) and not isinstance(v, bool):
                mlflow.log_metric(k, float(v))
        mlflow.log_artifact(str(f))
    n += 1
print('runs gelogd:', n)
