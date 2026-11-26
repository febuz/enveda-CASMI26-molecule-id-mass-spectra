"""Run one self-contained Python script on a Colab CPU VM (Claude, 26-11). No Kaggle token is uploaded. The job is started detached
(nohup), polled with short execs, its output folder is tarred, downloaded and the VM is always stopped.
Usage: python run_colab_job.py SCRIPT LOCAL_OUT_DIR [pip packages, default: rdkit]"""
import json, subprocess, sys, tempfile, time
from pathlib import Path

SCRIPT = Path(sys.argv[1]).resolve(); OUT = Path(sys.argv[2]).resolve(); OUT.mkdir(parents=True, exist_ok=True)
PIP = sys.argv[3] if len(sys.argv) > 3 else 'rdkit'
C = [str(Path.home()/'.local/bin/colab'), '--auth=oauth2']; CFG = OUT/'colab_session_state.json'
SESS = f"claude-job-{time.strftime('%H%M%S', time.gmtime())}"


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
    rc, out = colab('new', '-s', SESS, timeout=900); log(stage='new', rc=rc, msg=out[-160:]); assert rc == 0, 'no VM'
    rc, out = colab('upload', '-s', SESS, str(SCRIPT), '/content/job.py', timeout=300); log(stage='upload', rc=rc); assert rc == 0
    sh = f"pip install -q {PIP} && python3 /content/job.py /content/out; echo EXIT=$? ; tar czf /content/out.tar.gz -C /content out; touch /content/DONE"
    launch = ("import subprocess\nsubprocess.Popen(['bash', '-c', " + repr(sh) + "], stdout=open('/content/job.log', 'w'), stderr=subprocess.STDOUT, start_new_session=True)\nprint('launched')\n")
    rc, out = run_py(launch); log(stage='launch', ok='launched' in out); assert 'launched' in out, out[-300:]; started = True
    poll = "import os\nprint('DONE' if os.path.exists('/content/DONE') else 'RUNNING')\nprint(open('/content/job.log').read()[-1500:] if os.path.exists('/content/job.log') else '')\n"
    t0 = time.time()
    while time.time() - t0 < 1800:
        time.sleep(30)
        rc, out = run_py(poll)
        if rc == 0 and 'DONE' in out.splitlines()[0:3].__str__():
            log(stage='done', tail=out[-1200:]); break
    for f in ('/content/out.tar.gz', '/content/job.log'):
        rc, out = colab('download', '-s', SESS, f, str(OUT/Path(f).name), timeout=600); log(stage='download', file=Path(f).name, rc=rc)
finally:
    rc, out = colab('stop', '-s', SESS, timeout=300); log(stage='stopped', rc=rc, started=started)
