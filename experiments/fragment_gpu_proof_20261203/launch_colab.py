"""Run on our allocated Colab VM, with bounded duration and persistent receipt."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

expected = {'v35_base.parquet':'fee11bf77d0d49057bf9df1f252faae8687884220c179061f052d131361e9fba',
            'queries.parquet':'009826fb870751aa9cea58c865849af59af5893a071f79d6ca35665d8a89908e',
            'groups.json':'15048d8e262e1948ad553ac944fb175ac50bbb499912fe74d24e33ee34f762c2'}
root = Path('/content/fragment_proof_inputs')
for name, sha in expected.items():
    p = next(root.rglob(name))
    assert hashlib.sha256(p.read_bytes()).hexdigest() == sha, name
assert hashlib.sha256(Path('/content/fragment_worker.py').read_bytes()).hexdigest() == '9d77888c50f48dac0e9f8dc34cf7150d006355c122a24bbae4621f0bdab525ff'
os.chmod('/root/.kaggle/access_token', 0o600)
supervisor = Path('/content/fragment_supervisor.py')
supervisor.write_text('''import json, os, subprocess, time
from pathlib import Path
t=time.monotonic()
try:
    r=subprocess.run(['python3','/content/fragment_worker.py','--inputs','/content/fragment_proof_inputs','--out','/content/fragment_proof_result'],timeout=3300,env={**os.environ,'CASMI_PLATFORM':'Colab_GPU','PYTHONUNBUFFERED':'1'})
    result={'exit_code':r.returncode,'seconds':time.monotonic()-t}
except subprocess.TimeoutExpired:
    result={'exit_code':124,'seconds':time.monotonic()-t,'timeout':True}
Path('/content/fragment_exit.json').write_text(json.dumps(result))
''')
pidfile = Path('/content/fragment_supervisor.pid')
if pidfile.exists():
    try:
        os.kill(int(pidfile.read_text()), 0)
        print('EXISTING_JOB_ALIVE')
        raise SystemExit(0)
    except ProcessLookupError:
        pass
assert not Path('/content/fragment_exit.json').exists(), 'Do not silently rerun a completed trial'
with open('/content/fragment_run.log','w') as log:
    process = subprocess.Popen([sys.executable,str(supervisor)],stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
pidfile.write_text(str(process.pid))
print(json.dumps({'started':True,'pid':process.pid,'budget_s':3300,'source_sha256':'9d77888c50f48dac0e9f8dc34cf7150d006355c122a24bbae4621f0bdab525ff'}))
