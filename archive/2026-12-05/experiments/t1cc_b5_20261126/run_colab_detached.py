"""Run worker_t1cc.py detached on a Colab CPU VM and poll it (Claude, 26-11). The long job survives websocket drops: one short exec starts it with
nohup, later short execs only read its log. The Kaggle token is copied to the VM (owner exception 26-11, AUDIT), mode 0600, never printed.
Usage: python run_colab_detached.py SPLIT [CAP]"""
import json, subprocess, sys, time, tempfile
from pathlib import Path

import os
SPLIT = sys.argv[1]; CAP = sys.argv[2] if len(sys.argv) > 2 else '300'
WORKER = os.environ.get('WORKER', 'worker_t1cc.py'); EXTRA_UP = [x for x in os.environ.get('UPLOAD', '').split(',') if x]
DOWNS = [x for x in os.environ.get('DOWNLOADS', '').split(',') if x]
C = [str(Path.home()/'.local/bin/colab'), '--auth=oauth2']
R = Path.home()/'Kaggle/CASMI/CASMI2026'; OUT = R/f"reports/t1cc_b5_20261126/colab_{os.environ.get('TAG', SPLIT)}_cap{CAP}"; OUT.mkdir(parents=True, exist_ok=True)
CFG = OUT/'colab_session_state.json'; SESS = f"claude-t1cc-{SPLIT.lower()}-{time.strftime('%H%M%S', time.gmtime())}"


def colab(*args, timeout=600):
    try:
        r = subprocess.run(C + ['--config', str(CFG), *args], capture_output=True, text=True, timeout=timeout)
        return r.returncode, (r.stdout or '') + (r.stderr or '')
    except subprocess.TimeoutExpired:
        return 124, 'timeout'


def run_py(code, timeout=180):
    with tempfile.NamedTemporaryFile('w', suffix='.py', delete=False) as f:
        f.write(code); p = f.name
    return colab('exec', '-s', SESS, '-f', p, '--timeout', '60', timeout=timeout)


def log(**k):
    print(json.dumps({'t': time.strftime('%H:%M:%SZ', time.gmtime()), **k}), flush=True)


started = False
try:
    rc, out = colab('new', '-s', SESS, '--high-mem', timeout=900)
    if rc != 0:
        rc, out = colab('new', '-s', SESS, timeout=900)
    log(stage='new', rc=rc, msg=out[-200:]); assert rc == 0, 'no VM'
    rc, out = colab('upload', '-s', SESS, str(Path.home()/'.kaggle/access_token'), '/content/kaggle_access_token', timeout=300)
    log(stage='token', rc=rc, msg='' if rc == 0 else out[-200:]); assert rc == 0, 'token upload failed'
    rc, out = colab('upload', '-s', SESS, str(R/'experiments/t1cc_b5_20261126'/WORKER), '/content/worker_t1cc.py', timeout=600)
    log(stage='upload', rc=rc); assert rc == 0, 'worker upload failed'
    for up in EXTRA_UP:
        rc, out = colab('upload', '-s', SESS, up, '/content/'+Path(up).name, timeout=1800); log(stage='upload_extra', file=Path(up).name, rc=rc); assert rc == 0
    launch = ("import os, subprocess, shutil\nos.makedirs('/root/.kaggle', exist_ok=True)\nif os.path.exists('/content/kaggle_access_token'): shutil.move('/content/kaggle_access_token', '/root/.kaggle/access_token')\nos.chmod('/root/.kaggle/access_token', 0o600)\n"
              f"env = {{**os.environ, 'SPLIT': {SPLIT!r}, 'CAP': {CAP!r}, 'PYTHONUNBUFFERED': '1'}}\n"
              "subprocess.Popen(['python3', '/content/worker_t1cc.py'], stdout=open('/content/t1cc_run.log', 'w'), stderr=subprocess.STDOUT, env=env, start_new_session=True)\n"
              "print('launched')\n")
    for i in range(3):
        rc, out = run_py(launch)
        if 'launched' in out:
            break
        time.sleep(20)
    log(stage='launch', rc=rc, ok='launched' in out); assert 'launched' in out, out[-300:]
    started = True
    poll = ("import subprocess\nt = open('/content/t1cc_run.log').read() if __import__('os').path.exists('/content/t1cc_run.log') else ''\n"
            "alive = subprocess.run(['pgrep', '-f', 'worker_t1cc.py'], capture_output=True).returncode == 0\n"
            "lines = [l for l in t.splitlines() if l.startswith('{')]\nprint('ALIVE' if alive else 'DEAD'); print('\\n'.join(lines[-3:])[-1500:]); print(t[-600:] if not alive else '')\n")
    t0 = time.time(); last = ''
    while time.time()-t0 < 5*3600:
        time.sleep(240)
        rc, out = run_py(poll)
        if rc != 0:
            log(stage='poll_error', msg=out[-200:]); continue
        tail = out.strip().splitlines()
        if out != last:
            log(stage='poll', out=out[-900:]); last = out
        if 'DEAD' in out:
            break
    for f in DOWNS or (f'/content/t1cc/out/rows_{SPLIT}.parquet', '/content/t1cc/out/score/t1cc_scores.parquet', '/content/t1cc/out/score/timing.json', '/content/t1cc_run.log',
              f'/content/t1cc/out/harness_{SPLIT}_p0.log', f'/content/t1cc/out/t1cc_score_{SPLIT}.log', f'/content/t1cc/out/panels_{SPLIT}.tar.gz'):
        rc, out = colab('download', '-s', SESS, f, str(OUT/Path(f).name), timeout=1800)
        log(stage='download', file=Path(f).name, rc=rc)
finally:
    rc, out = colab('stop', '-s', SESS, timeout=300); log(stage='stopped', rc=rc, started=started)
