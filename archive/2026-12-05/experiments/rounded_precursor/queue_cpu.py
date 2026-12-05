"""Dispatch two named CPU experiments when Kaggle releases a batch slot."""
from datetime import datetime, timezone
import fcntl
import json
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'reports' / 'rounded_precursor' / 'dispatch'
JOBS = [ROOT / 'experiments/rounded_precursor/kaggle/casmi26-rounded-precursor',
        ROOT / 'experiments/fresh_np_manifest/kaggle/casmi26-fresh-np-dev-shard-3']


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    deadline = time.monotonic() + 6 * 3600
    with (OUT / 'queue.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        for job in JOBS:
            receipt = OUT / (job.name + '.json')
            if receipt.exists():
                existing = json.loads(receipt.read_text())
                if existing['state'] == 'accepted':
                    continue
                raise RuntimeError(f'Check remote submission state before resuming {job.name}')
            while time.monotonic() < deadline:
                receipt.write_text(json.dumps({'state': 'requesting', 'job': job.name}))
                p = subprocess.run([sys.executable, '-m', 'kaggle', 'kernels', 'push',
                                    '-p', str(job)], capture_output=True, text=True, timeout=120)
                answer = p.stdout + p.stderr
                if not p.returncode and 'successfully pushed' in answer:
                    receipt.write_text(json.dumps({'state': 'accepted', 'job': job.name,
                        'utc': datetime.now(timezone.utc).isoformat(), 'reply': answer.strip()}, indent=2))
                    print(answer.strip(), flush=True)
                    break
                if 'Maximum batch CPU session count' not in answer:
                    raise RuntimeError(answer.strip())
                receipt.unlink()  # Kaggle explicitly rejected the request for lack of capacity.
                time.sleep(90)
            else:
                raise TimeoutError(f'Kaggle CPU queue still full for {job.name}')


if __name__ == '__main__':
    main()
