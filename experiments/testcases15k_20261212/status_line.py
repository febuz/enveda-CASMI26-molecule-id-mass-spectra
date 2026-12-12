#!/usr/bin/env python3
"""One status line for the monitor (Claude 0440f7, 12-12-2026): LB scores of the five submissions of 12-12, shards of set U and set V, failures, heat pauses."""
import csv, json, pathlib, re, subprocess, sys
N = pathlib.Path('/media/knight2/claude-data/knight1/testcases15k_20261212')
R = pathlib.Path('/dev/shm/testcases15k/runs/V39cp_v2_U')
out = []


def json_ok(p):
    try:
        return json.loads(p.read_text()).get('status') == 'ok'
    except Exception:
        return False


try:
    r = subprocess.run(['kaggle', 'competitions', 'submissions', 'enveda-CASMI26-molecule-id-mass-spectra', '-v'], capture_output=True, text=True, timeout=90)
    rows = list(csv.DictReader(r.stdout.splitlines()))
    want = {'59738706': 'R1', '59738772': 'R2', '59738807': 'R3', '59748109': 'V39cq', '59748769': 'V39cp'}
    for x in rows:
        if x.get('ref') in want:
            out.append(f"{want[x['ref']]}={x.get('publicScore') or x.get('status', '?').split('.')[-1]}")
    if not rows:
        out.append('LB=?')
except Exception as e:
    out.append('LB=fout')
for name, total in (('U', 45), ('V', 14)):
    ok = bad = 0
    for p in R.with_name(f'V39cp_v2_{name}').glob('shard_*/work/runner_receipt.json'):
        try:
            st = json.loads(p.read_text()).get('status')
        except Exception:
            continue
        ok += st == 'ok'; bad += st != 'ok'
    first = sum(json_ok(R / f'shard_{i:02d}/work/runner_receipt.json') for i in range(35)) if name == 'U' else None
    step = ok if ok in (0, 1, total) or first == 35 else ok // 5 * 5
    out.append(f'{name}-klaar>={step}/{total}' + (' (0-34 compleet)' if first == 35 else '') + (f' {name}-FOUT={bad}' if bad else ''))
tree = sum((N / f'logs/queue_V39cp_v2_{x}.log').read_text().count('TREE-FAULT') for x in 'UV' if (N / f'logs/queue_V39cp_v2_{x}.log').exists())
if tree:
    out.append(f'boomfout={tree}')
out.append(f"pauzes={(N / 'logs/guard.log').read_text().count('PAUSE')}")
out.append(f"guard={'ja' if subprocess.run(['pgrep', '-f', 'guard_cases.sh'], capture_output=True).returncode == 0 else 'NEE'}")
print(' '.join(out))


def geheugenstorm():
    """Huge-page compaction stalls per second over 3 s; a high rate means the fast memory is full and everything slows down."""
    import time
    r = lambda: int(next(x.split()[1] for x in open('/proc/vmstat') if x.startswith('compact_stall ')))
    a = r()
    time.sleep(3)
    return (r() - a) / 3.0 > 10


print('geheugenstorm=' + ('JA' if geheugenstorm() else 'nee'))
