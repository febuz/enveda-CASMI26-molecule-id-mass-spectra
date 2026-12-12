"""Continue the frozen production build through size and independent data gates.

Run inside cap95 on node2; can reconnect/restart without overwriting committed
shards. Dataset publication is a separate explicit step after READY exists.
"""
import argparse
import fcntl
import json
import subprocess
import sys
import time
from pathlib import Path

from production import production_json, production_digest


def pipeline_run(args):
    root = Path(args.root)
    here = Path(__file__).resolve().parent
    lock = (root / 'pipeline.lock').open('a')
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    frozen = {name: production_digest(here / name) for name in (
        'production.py', 'finalize.py', 'validate_release.py', 'run_pipeline.py')}
    started = time.monotonic()
    for source in ('coconut', 'pubchem'):
        attempts = 0
        while not (root / ('DONE_' + source + '.json')).exists():
            if source == 'pubchem' and not (root / 'sources/pubchem_restore_targets.json').exists():
                if time.monotonic() - started > 4 * 3600:
                    raise TimeoutError('Legacy target selection has not completed')
                production_json(root / 'pipeline_status.json', dict(stage='waiting_for_same_CID_targets'))
                time.sleep(30)
                continue
            probe = (root / 'writer.lock').open('a')
            try:
                fcntl.flock(probe, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                probe.close()
                production_json(root / 'pipeline_status.json', dict(stage='waiting_for_active_writer', source=source))
                time.sleep(30)
                continue
            probe.close()
            if frozen != {name: production_digest(here / name) for name in frozen}:
                raise RuntimeError('Pipeline code changed during production')
            if attempts >= 2:
                raise RuntimeError('Repeated source producer failure: inspect ' + source + '.log')
            attempts += 1
            command = [sys.executable, '-u', str(here / 'production.py'), '--root', str(root),
                       '--source', source, '--workers', str(args.workers)]
            production_json(root / 'pipeline_status.json', dict(stage='building', source=source, attempt=attempts))
            with (root / (source + '.log')).open('a') as log:
                child = subprocess.run(command, stdout=log, stderr=subprocess.STDOUT)
            if child.returncode:
                time.sleep(10)
    release = root / 'release_v1'
    for name, command in [
        ('finalizing', [sys.executable, '-u', str(here / 'finalize.py'), '--root', str(root), '--code-commit', args.code_commit]),
        ('validating', [sys.executable, '-u', str(here / 'validate_release.py'), '--root', str(release)])]:
        if (release / 'READY.json').exists():
            break
        if name == 'finalizing' and (release / 'BUILT.json').exists():
            continue
        production_json(root / 'pipeline_status.json', dict(stage=name))
        with (root / (name + '.log')).open('a') as log:
            subprocess.run(command, check=True, stdout=log, stderr=subprocess.STDOUT)
    if not (release / 'READY.json').exists():
        raise RuntimeError('Independent validation did not produce READY')
    production_json(root / 'pipeline_status.json', dict(stage='validated_pending_Kaggle_publication',
        ready_sha256=production_digest(release / 'READY.json')))


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--root', required=True)
    p.add_argument('--workers', type=int, default=4)
    p.add_argument('--code-commit', required=True)
    args = p.parse_args()
    try:
        pipeline_run(args)
    except BaseException as exc:
        production_json(Path(args.root) / 'pipeline_status.json', dict(stage='failed', reason=str(exc)))
        raise
