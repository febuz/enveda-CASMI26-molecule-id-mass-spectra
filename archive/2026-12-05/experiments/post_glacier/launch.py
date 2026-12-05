"""Generate private Kaggle notebooks with exact source snapshots. Does not submit."""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).parent
OUT = HERE/'kaggle'
OUT.mkdir(exist_ok=True)
sources = {name:(HERE/name).read_text() for name in ('pilot.py','export_teacher.py','analyze_results.py')}
bootstrap = '''import hashlib, json, os, subprocess, sys, tarfile
import torch
from pathlib import Path
root = Path('/kaggle/working')
source = __SOURCES__
for name, text in source.items():
    (root/name).write_text(text)
asset = next(Path('/kaggle/input').rglob('queries.jsonl'))
manifest = json.loads((asset.parent/'manifest.json').read_text())
assert hashlib.sha256(asset.read_bytes()).hexdigest()==manifest['queries_sha256']
wheels = list(Path('/kaggle/input').rglob('rdkit-2026.3.3-*.whl'))
wheel = next(w for w in wheels if f'cp{sys.version_info.major}{sys.version_info.minor}-' in w.name)
subprocess.run([sys.executable,'-m','pip','install','--no-index','--no-deps','--target','/kaggle/working/pinned',str(wheel)],check=True)
env = {**os.environ,'PYTHONPATH':'/kaggle/working/pinned','PYTHONNOUSERSITE':'1'}
# First run all five small prototypes, preserving useful output if teacher setup fails.
subprocess.run([sys.executable,str(root/'pilot.py'),'--data',str(asset),'--output',str(root/'pilots'),'--epochs','60'],check=True,env=env)
subprocess.run([sys.executable,str(root/'analyze_results.py'),str(root)],check=True,env=env)
# Isolated upstream GLACIER environment uses its own dependencies.
try:
    archive = next(Path('/kaggle/input').rglob('msp_env.tar'))
    h = hashlib.sha256()
    with archive.open('rb') as stream:
        for block in iter(lambda:stream.read(8*1024*1024),b''):
            h.update(block)
    assert h.hexdigest()=='241bc3001bffafd9db296a1444e56a36b52aab3ef67aba99ae360eaeb0196a73'
    unpack = Path('/kaggle/tmp')
    unpack.mkdir(exist_ok=True)
    subprocess.run(['tar','-xf',str(archive),'-C',str(unpack)],check=True)
    teacher = root/'teacher.jsonl'
    upstream = {k:v for k,v in os.environ.items() if k!='PYTHONPATH'}
    subprocess.run(['/kaggle/tmp/msp/env/bin/python3.12',str(root/'export_teacher.py'),'--data',str(asset),'--output',str(teacher),'--environment','/kaggle/tmp/msp','--extra',str(asset.parent/'extra.jsonl')]+(['--gpu'] if torch.cuda.is_available() else []),check=True,env=upstream,timeout=2100)
    train_keys = {r['metric_key'] for r in map(json.loads,asset.read_text().splitlines()) if r['cohort']=='R3TRAIN'}
    same_teacher = root/'teacher_same.jsonl'
    same_teacher.write_text(''.join(line+chr(10) for line in teacher.read_text().splitlines() if json.loads(line)['metric_key'] in train_keys))
    subprocess.run([sys.executable,str(root/'pilot.py'),'--variant','V40','--data',str(asset),'--output',str(root/'with_teacher_same'),'--epochs','60','--teacher',str(same_teacher)],check=True,env=env)
    subprocess.run([sys.executable,str(root/'pilot.py'),'--variant','V40','--data',str(asset),'--output',str(root/'with_teacher'),'--epochs','60','--teacher',str(teacher),'--extra',str(asset.parent/'extra.jsonl')],check=True,env=env)
    subprocess.run([sys.executable,str(root/'analyze_results.py'),str(root)],check=True,env=env)
except Exception as error:
    (root/'teacher_failure.json').write_text(json.dumps({'status':'not_validated','error':str(error)},indent=2))
    raise
'''.replace('__SOURCES__',repr(sources))
notebook = {'nbformat':4,'nbformat_minor':5,'metadata':{'kernelspec':{'display_name':'Python 3','language':'python','name':'python3'}},'cells':[{'cell_type':'code','execution_count':None,'metadata':{},'outputs':[],'source':bootstrap.splitlines(True)}]}
(OUT/'pilot.ipynb').write_text(json.dumps(notebook))
(OUT/'kernel-metadata.json').write_text(json.dumps({
 'id':'develuse/casmi26-post-glacier-five-pilots','title':'CASMI26 Post Glacier Five Pilots',
 'code_file':'pilot.ipynb','language':'python','kernel_type':'notebook','is_private':True,
 'enable_gpu':True,'enable_internet':False,'machine_shape':'NvidiaTeslaT4',
 'dataset_sources':['develuse/casmi26-post-glacier-pilots','develuse/casmi26-ensemble-assets'],
 'kernel_sources':['develuse/casmi26-msp-env'],'competition_sources':[]},indent=2))
print(OUT)

# CPU compatibility execution has a distinct notebook identity and test status.
cpu = HERE/'kaggle_cpu'
cpu.mkdir(exist_ok=True)
(cpu/'pilot.ipynb').write_text(json.dumps(notebook))
metadata = json.loads((OUT/'kernel-metadata.json').read_text())
metadata.update(id='develuse/casmi26-post-glacier-five-pilots-cpu', title='CASMI26 Post Glacier Five Pilots CPU', enable_gpu=False)
metadata.pop('machine_shape',None)
(cpu/'kernel-metadata.json').write_text(json.dumps(metadata,indent=2))
