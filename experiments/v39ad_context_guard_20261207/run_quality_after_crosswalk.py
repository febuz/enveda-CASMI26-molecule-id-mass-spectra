"""Durable CPU continuation; refuses changed source or failed prerequisites."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import time
import os
import sys


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--canonical-pid', type=int, required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    assert not str(root).startswith('/Users/')
    os.chdir(root)
    started = time.monotonic()
    def digest(path):
        with path.open('rb') as stream:
            return hashlib.file_digest(stream, 'sha256').hexdigest()
    pinned = {p: digest(root / p) for p in ['quality_screen.py','quality_contract.py',
              'canonical_crosswalk.py','context_guard.py','run_quality_after_crosswalk.py']}
    def state(status, **fields):
        record = {'status':status,'pid':os.getpid(),'canonical_pid':args.canonical_pid,
                  'source_sha256':pinned,'seconds':time.monotonic()-started,'gpu_used':False,**fields}
        temp = root / 'quality_pipeline_status.tmp'
        temp.write_text(json.dumps(record,indent=2)+'\n')
        temp.replace(root / 'quality_pipeline_status.json')
        print(json.dumps(record),flush=True)
    try:
        report = json.loads((root/'quality_contract_report.json').read_text())
        assert report['status'] == 'PASS'
        assert all(pinned[name] == value for name,value in report['source_sha256'].items())
        process = Path(f'/proc/{args.canonical_pid}')
        # Bind to this exact process lifetime; never follow a recycled PID.
        start_ticks = (process/'stat').read_text().split()[21]
        state('WAITING_FOR_CROSSWALK')
        while not (root/'canonical_crosswalk/receipt.json').exists():
            assert all(digest(root/name) == value for name,value in pinned.items()), 'source changed'
            assert (process/'stat').read_text().split()[21] == start_ticks, 'canonical worker exited/replaced'
            time.sleep(15)
        receipt = json.loads((root/'canonical_crosswalk/receipt.json').read_text())
        assert receipt['status'] == 'COMPLETE' and receipt['invalid'] == 0, 'canonical invalid chemistry'
        assert receipt['source_sha256'] == pinned['canonical_crosswalk.py']
        assert all(digest(root/name) == value for name,value in pinned.items()), 'source changed'
        state('QUALITY_RUNNING')
        result = subprocess.run([sys.executable,'-u','quality_screen.py',
                                 '--crosswalk','canonical_crosswalk','--out','quality'],check=False)
        assert result.returncode == 0, f'quality worker exit {result.returncode}'
        quality = json.loads((root/'quality/quality_report.json').read_text())
        assert quality['source_sha256'] == pinned['quality_screen.py']
        state('COMPLETE_EXPLORATORY_NOT_PRODUCTION',quality_report_sha256=digest(root/'quality/quality_report.json'))
    except Exception as error:
        state('STOPPED_PREREQUISITE_OR_EXECUTION_FAILURE',error=type(error).__name__+':'+str(error))
        raise


if __name__ == '__main__':
    main()
