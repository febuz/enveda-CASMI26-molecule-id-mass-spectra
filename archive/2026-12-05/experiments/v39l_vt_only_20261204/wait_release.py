"""Bounded control-plane worker: actual full run and peer GO before canonical release."""
from pathlib import Path
import os,json,time,subprocess,sys,importlib.util,re,hashlib
from datetime import datetime,timezone
from kaggle.api.kaggle_api_extended import KaggleApi
ROOT=Path(__file__).resolve().parents[2];os.chdir(ROOT)
BASE=Path(__file__).resolve().parent;REPORT=ROOT/'reports/v39l_vt_only_20261204'
sha='71f669f185b76d878c1445411e73ca404491b155ebfbda706e854af4e0f260cf'
assert hashlib.sha256((BASE/'kaggle/casmi26-v39l-v33a-vt-only/notebook.ipynb').read_bytes()).hexdigest()==sha
os.environ['KAGGLE_API_TOKEN']=(Path.home()/'.kaggle/access_token').read_text().strip();api=KaggleApi();api.authenticate()
spec=importlib.util.spec_from_file_location('sg',Path.home()/'Kaggle/CASMI/CASMI2026/experiments/final_notebook/submission_guards.py');sg=importlib.util.module_from_spec(spec);spec.loader.exec_module(sg)
start=time.monotonic();last=None;downloaded=False;asked=False
while time.monotonic()-start<10800:
 status=str(api.kernels_status('develuse/casmi26-v39l-v33a-vt-only').status).split('.')[-1]
 stamp=datetime.now(timezone.utc).isoformat();(REPORT/'worker_status.json').write_text(json.dumps({'utc':stamp,'status':status,'elapsed_seconds':round(time.monotonic()-start),'downloaded':downloaded},indent=2))
 if status!=last:print(stamp,status,flush=True);last=status
 assert status not in ['ERROR','CANCELLED','CANCELED'],status
 if status=='COMPLETE':
  if not downloaded:
   out=REPORT/'output';out.mkdir(exist_ok=True)
   api.kernels_output('develuse/casmi26-v39l-v33a-vt-only/2',path=str(out),file_pattern=r'(^|/)(submission\.csv|submission_audit\.json|source_manifest\.json|approved_source_hashes\.json|source_policy_report\.json|molecule_detail\.jsonl)$',quiet=True)
   assert all((out/f).exists() for f in ['submission.csv','submission_audit.json','source_manifest.json','approved_source_hashes.json'])
   downloaded=True
  if not asked:
   subprocess.run([str(Path.home()/'agentbus/agentbus'),'post','-p','casmi26','-f','codex','-t','result','-k','v39l-full-run-complete','-m',f'Issue #19: V39l/2 full CPU COMPLETE, notebook SHA {sha}; actual output available {REPORT}/output. Gemini/Claude please finalize independent exact-source diagnostic review now. Codex will submit only with actual definitive GO and all canonical checks. No quality gain inferred from execution.'],check=True);asked=True
  reviews=[m for m in sg.load_bus_messages() if m.get('from') in ['gemini','claude'] and m.get('type')=='answer' and sha in m.get('text','')]
  if reviews and re.search(r'^\s*(?:Issue\s+#\d+:\s*)?GO\b',reviews[-1]['text'],re.I) and 'NO-GO' not in reviews[-1]['text'].upper():
   for execute in [False,True]:
    argv=[sys.executable,str(BASE/'release.py')]+(['--execute'] if execute else [])
    r=subprocess.run(argv,capture_output=True,text=True);(REPORT/('live_guard.log' if execute else 'complete_preflight.log')).write_text(r.stdout+'\n'+r.stderr);print(r.stdout[-5000:]+r.stderr[-2000:],flush=True)
    assert r.returncode==0,('Canonical release stopped',execute,r.returncode)
   (REPORT/'worker_finished.json').write_text(json.dumps({'utc':datetime.now(timezone.utc).isoformat(),'status':'canonical_release_completed','notebook_sha256':sha},indent=2));print('CANONICAL_RELEASE_COMPLETED',flush=True);break
 time.sleep(30)
else:raise TimeoutError('No valid full-run + peer GO combination within three hours; no bypass')
