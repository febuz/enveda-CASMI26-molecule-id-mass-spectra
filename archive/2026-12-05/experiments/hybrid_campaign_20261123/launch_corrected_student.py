"""Bounded launcher: wait for THIS student+HX00, then run one corrected DEV evaluation.
Never submits to the competition. Does not read CONFIRM. No retraining or duplicate push.
Run via uv run --no-project --with kaggle --with six python <this file> --watch.
"""
from pathlib import Path
import argparse,json,hashlib,datetime,subprocess,time,fcntl,sys
from kaggle.api.kaggle_api_extended import KaggleApi
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent;OUT=ROOT/'reports/hx01_corrected_launcher';OUT.mkdir(parents=True,exist_ok=True)
SLUG='casmi26-hx01-corrected-dev';SOURCES=['develuse/casmi26-neural-distillation','develuse/casmi26-h2a'];api=KaggleApi();api.authenticate()
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def build():
 base=json.loads((ROOT/'experiments/neural_distillation_20261123/kaggle/notebook.ipynb').read_text());import ast
 source=''.join(base['cells'][1]['source']);tree=ast.parse(source);chunks=[]
 for node in tree.body:
  if isinstance(node,ast.Expr) and isinstance(node.value,ast.Call) and isinstance(node.value.func,ast.Attribute) and node.value.func.attr=='write_text':chunks.append(ast.get_source_segment(source,node))
 setup="from pathlib import Path\nimport sys,subprocess,json,hashlib\nPROJECT=Path('/tmp/casmi_hx01_corrected');PROJECT.mkdir(exist_ok=True)\n"+'\n'.join(chunks)+'\n'
 # Add exact local HX00 implementation and dependencies; SHA checked against producer's manifest by worker.
 for name,path in [('corrected_panels.py',HERE/'corrected_panels.py'),('analyze_h2a.py',ROOT/'experiments/audit_20261119/analyze_h2a.py'),('analyze_t9.py',ROOT/'experiments/audit_20261119/analyze_t9.py'),('evaluate_student_corrected.py',HERE/'evaluate_student_corrected.py')]:setup+=f"(PROJECT/{name!r}).write_text({path.read_text()!r})\n"
 setup+="""INPUT=Path('/kaggle/input');PINNED=PROJECT/'pinned'
dirs=sorted({str(p.parent) for p in INPUT.rglob('rdkit-2026.3.3-*.whl')});assert dirs
subprocess.run([sys.executable,'-m','pip','install','--no-index','--no-deps',*[x for d in dirs for x in ['--find-links',d]],'--target',str(PINNED),'rdkit==2026.3.3'],check=True)
CONTRACT=next(INPUT.rglob('hx00_manifest.json')).parent
STUDENT=next(INPUT.rglob('student_report.json')).parent
OUT=Path('/kaggle/working/out');OUT.mkdir(exist_ok=True)
args=['--contract-dir',str(CONTRACT),'--student-dir',str(STUDENT),'--out',str(OUT),'--device','cpu']
"""
 run=''.join(base['cells'][2]['source']).replace("str(PROJECT/'student.py')","str(PROJECT/'evaluate_student_corrected.py')").replace("'--gpu',",'')
 n={'nbformat':4,'nbformat_minor':5,'metadata':{'kernelspec':{'name':'python3','display_name':'Python 3','language':'python'}},'cells':[{'cell_type':'markdown','metadata':{},'source':['# HX01/02 corrected DEV\nOne fixed student-only and .8/.2 ensemble evaluation under pinned HX00. No training/CONFIRM, no official submission, CPU-only scorer checks.']},*[{'cell_type':'code','metadata':{},'source':s.splitlines(True),'execution_count':None,'outputs':[]} for s in [setup,run]]]}
 folder=HERE/'kaggle'/SLUG;folder.mkdir(parents=True,exist_ok=True);(folder/'notebook.ipynb').write_text(json.dumps(n,indent=1));meta={'id':'develuse/'+SLUG,'title':SLUG.replace('-',' '),'code_file':'notebook.ipynb','language':'python','kernel_type':'notebook','is_private':True,'enable_gpu':False,'enable_internet':False,'dataset_sources':['develuse/casmi26-ensemble-assets'],'competition_sources':[],'kernel_sources':SOURCES};(folder/'kernel-metadata.json').write_text(json.dumps(meta,indent=2))
 for s in [setup,run]:ast.parse(s)
 return folder
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--watch',action='store_true');ap.add_argument('--prepare-only',action='store_true');a=ap.parse_args();folder=build()
 if a.prepare_only:print(folder);raise SystemExit
 with (OUT/'launcher.lock').open('a+') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);deadline=time.monotonic()+6*3600
  while True:
   statuses={k:str(api.kernels_status(k).status).split('.')[-1] for k in SOURCES};record={'utc':now(),'dependencies':statuses,'official_submit':False,'kernel':'develuse/'+SLUG};(OUT/'latest.json').write_text(json.dumps(record,indent=2));print(json.dumps(record),flush=True)
   if (OUT/'pushed.json').exists():break
   if any(v in ['ERROR','CANCELLED'] for v in statuses.values()):break
   if all(v=='COMPLETE' for v in statuses.values()):
    # Reconcile any earlier ambiguous launch before mutating remote state.
    try:
     existing=api.kernels_status('develuse/'+SLUG)
    except Exception as exc:
     if 'not found' not in str(exc).lower() and '404' not in str(exc):raise
    else:
     record['state']='existing_kernel_no_duplicate';(OUT/'pushed.json').write_text(json.dumps(record,indent=2));break
    record['notebook_sha256']=hashlib.sha256((folder/'notebook.ipynb').read_bytes()).hexdigest();(OUT/'requesting.json').write_text(json.dumps(record,indent=2))
    subprocess.run([sys.executable,'-m','kaggle','kernels','push','-p',str(folder)],check=True);record['state']='pushed';(OUT/'pushed.json').write_text(json.dumps(record,indent=2));break
   if not a.watch or time.monotonic()>=deadline:break
   time.sleep(60)
