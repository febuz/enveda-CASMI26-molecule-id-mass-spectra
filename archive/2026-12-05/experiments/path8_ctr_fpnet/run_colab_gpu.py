"""Run worker_path8.py detached on a Colab GPU VM (Claude, 26-11; credential flow 27-11).
Never reads or uploads the local ~/.kaggle token (credential containment, bus #595-#597/#604). On the VM the launch cell reads the
Colab User Secret KAGGLE_API_TOKEN (a ROTATED token set by the owner), fails closed if absent/empty, passes it only in the worker's
environment and never writes it to disk (same flow as Codex #618). Polls every 5 min, downloads only small logs/manifests
(checkpoints go to the private Kaggle dataset from the VM) and always stops the VM.
Usage: python run_colab_gpu.py [GPU=L4] [hours=7]"""
import json, subprocess, sys, tempfile, time
from pathlib import Path

GPU = sys.argv[1] if len(sys.argv) > 1 else 'L4'; HOURS = float(sys.argv[2]) if len(sys.argv) > 2 else 7.0
R = Path.home()/'Kaggle/CASMI/CASMI2026'; OUT = R/'reports/path8_20261126'; OUT.mkdir(parents=True, exist_ok=True)
C = [str(Path.home()/'.local/bin/colab'), '--auth=oauth2', '--config', str(OUT/'colab_session_state.json')]
SESS = f"claude-path8-{time.strftime('%H%M%S', time.gmtime())}"; WORKER = R/'experiments/path8_ctr_fpnet/worker_path8.py'


def colab(*a, timeout=600):
    try:
        r = subprocess.run(C + list(a), capture_output=True, text=True, timeout=timeout); return r.returncode, (r.stdout or '') + (r.stderr or '')
    except subprocess.TimeoutExpired:
        return 124, 'timeout'


def run_py(code):
    with tempfile.NamedTemporaryFile('w', suffix='.py', delete=False) as f:
        f.write(code); p = f.name
    return colab('exec', '-s', SESS, '-f', p, '--timeout', '60', timeout=180)


def log(**k):
    print(json.dumps({'t': time.strftime('%H:%M:%SZ', time.gmtime()), **k}), flush=True)


started = False
try:
    rc, out = colab('new', '-s', SESS, '--gpu', GPU, *([] if GPU == 'L4' else ['--high-mem']), timeout=900); log(stage='new', gpu=GPU, rc=rc, msg=out[-200:]); assert rc == 0, 'no VM'
    rc, _ = colab('upload', '-s', SESS, str(WORKER), '/content/worker_path8.py', timeout=300); log(stage='upload', rc=rc); assert rc == 0
    launch = ("import os, subprocess\nfrom google.colab import userdata\ntry:\n    token = userdata.get('KAGGLE_API_TOKEN')\n"
              "except Exception as exc:\n    raise RuntimeError('Colab Secret KAGGLE_API_TOKEN unavailable; configure a rotated token first') from exc\n"
              "if not isinstance(token, str) or not token.strip():\n    raise RuntimeError('Colab Secret KAGGLE_API_TOKEN empty; configure a rotated token first')\n"
              "env = {**os.environ, 'KAGGLE_API_TOKEN': token.strip(), 'PYTHONUNBUFFERED': '1', 'P8_BUDGET_MIN': '" + str(int(HOURS * 60 - 30)) + "'}\n"
              "subprocess.Popen(['python3', '/content/worker_path8.py'], stdout=open('/content/p8_run.log', 'w'), stderr=subprocess.STDOUT, env=env, start_new_session=True)\n"
              "env.pop('KAGGLE_API_TOKEN', None)\ndel env, token\nprint('launched')\n")
    rc, out = run_py(launch); log(stage='launch', ok='launched' in out); assert 'launched' in out, out[-300:]; started = True
    poll = ("import subprocess, os\nt = open('/content/p8_run.log').read() if os.path.exists('/content/p8_run.log') else ''\n"
            "alive = subprocess.run(['pgrep', '-f', 'worker_path8.py'], capture_output=True).returncode == 0\n"
            "logs = sorted(os.listdir('/content/p8/out')) if os.path.isdir('/content/p8/out') else []\n"
            "tails = ''.join(open('/content/p8/out/'+f).read()[-300:] for f in logs if f.endswith('.log'))\n"
            "print('ALIVE' if alive else 'DEAD'); print(t[-900:]); print(tails[-700:])\n")
    t0 = time.time(); last = ''
    while time.time() - t0 < HOURS * 3600:
        time.sleep(300); rc, out = run_py(poll)
        if rc != 0:
            log(stage='poll_error', msg=out[-200:]); continue
        if out != last:
            log(stage='poll', out=out[-1500:]); last = out
        if out.lstrip().startswith('DEAD'):
            break
    for f in ('/content/p8_run.log', '/content/p8/out/prep_manifest.json', '/content/p8/out/path8_manifest.json', '/content/p8/out/ctr_m1.log', '/content/p8/out/ctr_s2.log'):
        rc, _ = colab('download', '-s', SESS, f, str(OUT/Path(f).name), timeout=600); log(stage='download', file=Path(f).name, rc=rc)
finally:
    rc, _ = colab('stop', '-s', SESS, timeout=300); log(stage='stopped', rc=rc, started=started)
