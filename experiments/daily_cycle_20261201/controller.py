"""Daily research/release/paper worker. No submission is inferred from agent prose."""
from __future__ import annotations
import argparse
import datetime as dt
import fcntl
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time
from zoneinfo import ZoneInfo

PHASES = [('research', 7, 2), ('release', 16, 8), ('paper', 21, 3)]


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix+'.tmp')
    temp.write_text(json.dumps(value, indent=2)+'\n')
    temp.replace(path)


def due_phase(state, now):
    for name, hour, limit in PHASES:
        previous = state.get(name, {})
        if now.hour >= hour and previous.get('outcome') != 'done' and previous.get('attempts', 0) < limit:
            last = previous.get('finished_utc')
            if not last or (now.astimezone(dt.timezone.utc)-dt.datetime.fromisoformat(last)).total_seconds() >= 1800:
                return name
    return None


def command(config, result_path):
    cmd = [config['codex_binary'], '-c', 'sandbox_workspace_write.network_access=true',
           'exec', '--sandbox', 'workspace-write', '--color', 'never', '--json',
           '--output-schema', str(Path(__file__).with_name('result_schema.json')),
           '--output-last-message', str(result_path), '-C', config['checkout']]
    for path in config.get('writable_dirs', []):
        cmd += ['--add-dir', path]
    # Never use the server wrapper: it unconditionally bypasses the sandbox.
    assert not any('dangerously' in arg or arg == 'danger-full-access' for arg in cmd)
    return cmd+['-']


def checked_artifacts(paths, roots, since=None):
    result = []
    for value in paths:
        path = Path(value).expanduser().resolve()
        assert any(path.is_relative_to(Path(r).resolve()) for r in roots), 'Artifact outside authorized project'
        assert path.is_file() and path.stat().st_size > 0, 'Missing or empty artifact: '+str(path)
        assert since is None or path.stat().st_mtime >= since-2, 'Artifact predates this phase'
        result.append(str(path))
    return result


def verify_submission_refs(references):
    if not references:
        return []
    from kaggle.api.kaggle_api_extended import KaggleApi
    api = KaggleApi()
    api.authenticate()
    rows = {str(r.ref): r for r in api.competition_submissions('enveda-CASMI26-molecule-id-mass-spectra')}
    receipts = []
    for ref in references:
        row = rows.get(str(ref))
        assert row is not None, 'No authenticated Kaggle receipt for '+str(ref)
        assert str(row.description).startswith('DAILY-CODEX-'), 'Not a daily-worker receipt'
        stamp = row.date if isinstance(row.date, dt.datetime) else dt.datetime.fromisoformat(str(row.date))
        stamp = stamp.replace(tzinfo=dt.timezone.utc) if stamp.tzinfo is None else stamp
        assert stamp.astimezone(dt.timezone.utc).date() == dt.datetime.now(dt.timezone.utc).date(), 'Receipt is from an earlier UTC day'
        receipts.append({'ref':str(row.ref), 'status':str(row.status), 'public_score':row.public_score,
                         'date':stamp.isoformat(), 'description':row.description})
    return receipts


def existing_daily_refs():
    from kaggle.api.kaggle_api_extended import KaggleApi
    api = KaggleApi()
    api.authenticate()
    today = dt.datetime.now(dt.timezone.utc).date()
    result = []
    for row in api.competition_submissions('enveda-CASMI26-molecule-id-mass-spectra'):
        stamp = row.date if isinstance(row.date, dt.datetime) else dt.datetime.fromisoformat(str(row.date))
        stamp = stamp.replace(tzinfo=dt.timezone.utc) if stamp.tzinfo is None else stamp
        if stamp.astimezone(dt.timezone.utc).date() == today and str(row.description).startswith('DAILY-CODEX-'):
            result.append(str(row.ref))
    return result


def stop_worker(_signum, _frame):
    raise SystemExit(0)


def tick(config, plan=False):
    now = dt.datetime.now(dt.timezone.utc)
    if now > dt.datetime.fromisoformat(config['deadline_utc']):
        return {'status':'competition_closed'}
    local = now.astimezone(ZoneInfo(config['timezone']))
    root = Path(config['state_dir'])
    root.mkdir(parents=True, exist_ok=True)
    with (root/'worker.lock').open('a+') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return {'status':'already_running'}
        state_path = root/(local.date().isoformat()+'.json')
        state = json.loads(state_path.read_text()) if state_path.exists() else {}
        phase = due_phase(state, local)
        if phase is None:
            return {'status':'idle', 'day':local.date().isoformat()}
        if plan:
            return {'status':'due', 'phase':phase, 'timezone':config['timezone'], 'day':local.date().isoformat()}
        attempt = state.get(phase, {}).get('attempts', 0)+1
        folder = root/local.date().isoformat()/f'{phase}-{attempt}'
        folder.mkdir(parents=True, exist_ok=True)
        prompt = Path(__file__).with_name('WORKER_PROMPT.txt').read_text()
        prompt += '\nRUN CONTEXT\n'+json.dumps({'phase':phase, 'local_day':str(local.date()),
            'utc_day':str(now.date()), 'checkout':config['checkout'], 'state_dir':str(root),
            'max_daily_submissions':config['max_daily_submissions'], 'deadline_utc':config['deadline_utc'],
            'issue':19, 'source_project':config['source_project']}, indent=2)
        write_json(folder/'started.json', {'utc':now.isoformat(), 'phase':phase, 'attempt':attempt})
        state[phase] = {'attempts':attempt, 'outcome':'running', 'started_utc':now.isoformat()}
        write_json(state_path, state)
        try:
            if phase == 'release':
                previous_refs = existing_daily_refs()
                if len(previous_refs) >= config['max_daily_submissions']:
                    state[phase].update(outcome='done', summary='Daily worker submission limit already reached',
                                        verified_receipts=verify_submission_refs(previous_refs),
                                        finished_utc=dt.datetime.now(dt.timezone.utc).isoformat())
                    write_json(state_path, state)
                    return {'status':'daily_limit_reached','phase':phase}
            with (folder/'agent.jsonl').open('w') as log:
                process = subprocess.Popen(command(config, folder/'result.json'), stdin=subprocess.PIPE,
                    stdout=log, stderr=subprocess.STDOUT, text=True, cwd=config['checkout'],
                    start_new_session=True, env={**os.environ, 'CASMI_DAILY_RUN':str(folder)})
                try:
                    remaining = (dt.datetime.fromisoformat(config['deadline_utc'])-dt.datetime.now(dt.timezone.utc)).total_seconds()
                    process.communicate(prompt, timeout=max(1, min(config['timeout_seconds'], remaining)))
                except BaseException as error:
                    if process.poll() is None:
                        os.killpg(process.pid, signal.SIGTERM)
                        try:
                            process.wait(timeout=10)
                        except subprocess.TimeoutExpired:
                            os.killpg(process.pid, signal.SIGKILL)
                    if isinstance(error, subprocess.TimeoutExpired):
                        raise RuntimeError('Daily phase exceeded its time budget') from error
                    raise
            assert process.returncode == 0, 'Codex exited '+str(process.returncode)
            result = json.loads((folder/'result.json').read_text())
            assert result['outcome'] in ('done', 'waiting', 'blocked')
            roots = [config['checkout'], config['source_project'], config['state_dir']]
            result['artifacts'] = checked_artifacts(result['artifacts'], roots, since=now.timestamp())
            assert len(result['submission_refs']) <= config['max_daily_submissions'], 'Daily submission limit exceeded'
            result['verified_receipts'] = verify_submission_refs(result['submission_refs'])
            if phase == 'release' and result['outcome'] == 'done' and not result['verified_receipts']:
                result['outcome'] = 'waiting'
                result['summary'] += ' Controller: no independently verified new submission receipt.'
            if phase == 'research' and result['outcome'] == 'done':
                assert result['artifacts'], 'Research completion needs evidence artifacts'
            if phase == 'paper' and result['outcome'] == 'done':
                assert result['artifacts'], 'Paper completion needs a manuscript or evidence update receipt'
            state[phase].update(result)
        except Exception as error:
            state[phase].update(outcome='blocked', summary=f'{type(error).__name__}: {error}')
        state[phase]['finished_utc'] = dt.datetime.now(dt.timezone.utc).isoformat()
        write_json(state_path, state)
        write_json(root/'latest.json', {'day':str(local.date()), 'phase':phase, **state[phase]})
        return {'status':state[phase]['outcome'], 'phase':phase, 'attempt':attempt}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--config', type=Path, required=True)
    parser.add_argument('action', choices=['plan', 'tick', 'serve'])
    args = parser.parse_args()
    config = json.loads(args.config.read_text())
    os.umask(0o077)
    signal.signal(signal.SIGTERM, stop_worker)
    signal.signal(signal.SIGINT, stop_worker)
    wake = None
    if args.action == 'serve' and sys.platform == 'darwin':
        wake = subprocess.Popen(['/usr/bin/caffeinate', '-i', '-w', str(os.getpid())])
    try:
        while True:
            if dt.datetime.now(dt.timezone.utc) > dt.datetime.fromisoformat(config['deadline_utc']):
                print(json.dumps({'status':'competition_closed'}), flush=True)
                break
            print(json.dumps(tick(config, plan=args.action=='plan')), flush=True)
            if args.action != 'serve':
                break
            time.sleep(60)
    finally:
        if wake is not None:
            wake.terminate()


if __name__ == '__main__':
    main()
