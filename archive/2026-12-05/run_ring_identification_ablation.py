"""Follow the frozen ring classifier with development identification tests."""
from pathlib import Path
import datetime,fcntl,hashlib,json,subprocess,sys,time
import requests
from kaggle.api.kaggle_api_extended import KaggleApi
from tracking import record
ROOT=Path(__file__).parent;BASE=ROOT/'experiments/generalization_20261118';OUT=ROOT/'reports/progress_20261118/generalization/ring_identification_control';OUT.mkdir(exist_ok=True)
lock=(ROOT/'.ring_identification.lock').open('a+');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
api=KaggleApi();api.authenticate()
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def save(p,v):p.write_text(json.dumps(v,indent=2,allow_nan=False))
def read(fn,*args,**kwargs):
    while True:
        try:return fn(*args,**kwargs)
        except (requests.exceptions.ConnectionError,requests.exceptions.Timeout,requests.exceptions.HTTPError) as e:
            code=getattr(getattr(e,'response',None),'status_code',None)
            if isinstance(e,requests.exceptions.HTTPError) and code not in [408,429,500,502,503,504]:raise
            save(OUT/'transient_read_error.json',{'utc':now(),'operation':fn.__name__,'http_status':code});time.sleep(45)
def status(ref):
    r=read(api.kernels_status,ref);state=getattr(r.status,'name',str(r.status)).upper()
    if state in ['ERROR','CANCELLED','CANCELED']:
        raw=read(api.kernels_logs,ref)
        try:raw=''.join(v.get('data','') for v in json.loads(raw))
        except Exception:raw=str(raw)
        (OUT/'remote_failure.log').write_text(raw[-250000:]);raise RuntimeError('Remote dependency failed: '+ref)
    return state
try:
    active=json.loads((BASE/'ring_router_active.json').read_text())
    model='develuse/casmi26-ring-family-synapse-router/'+str(active['training_version']);slug='casmi26-ring-family-routing-ablation'
    while True:
        state=status(model);save(OUT/'status.json',{'utc':now(),'stage':'await_frozen_classifier','status':state})
        if state=='COMPLETE':break
        time.sleep(45)
    receipt=OUT/'push.json';intent=OUT/'push_intent.json';plan=json.loads((BASE/'ring_routing_ablation_plan.json').read_text())
    assert hashlib.sha256((BASE/'ring_routing_ablation.py').read_bytes()).hexdigest()==plan['worker_sha256']
    if not receipt.exists():
        assert not intent.exists(),'Ambiguous mutation; inspect before retry'
        save(intent,{'utc':now(),'plan':plan});response=api.kernels_push(str(BASE/'kaggle'/slug),timeout=2000);value=json.loads(str(response));save(receipt,{'utc':now(),'result':value});assert not value.get('error')
    value=json.loads(receipt.read_text())['result'];ref='develuse/'+slug+'/'+str(value['versionNumber'])
    while True:
        state=status(ref);save(OUT/'status.json',{'utc':now(),'stage':'identification_development_test','status':state})
        if state=='COMPLETE':break
        time.sleep(45)
    folder=OUT/'receipts';folder.mkdir(exist_ok=True)
    read(api.kernels_output,ref,path=str(folder),file_pattern=r'(^|/)(ring_routing_report.json|ring_routing_per_identity.csv|source_manifest.json)$',quiet=True)
    r=json.loads(next(folder.rglob('ring_routing_report.json')).read_text());save(OUT/'final_outcome.json',r)
    record({'version':'2026-11-18.ring_router.identification_ablation.v1','status':r['status'],'code_sha256':plan['worker_sha256'],
        'kernel_version':value['versionNumber'],'kaggle_tested':True,'local_tested':False,'colab_tested':False,'kaggle_runtime_seconds':r['seconds'],
        'ring_routing_development':r['cohorts'],'notes':'8 fixed variants plus8 shuffled-probability controls on460 consumed identities. No new strict256 use or independent gain claim.'})
    with (ROOT/'docs/RING_FAMILY_SPECIALISTS_2026-11-18.rst').open('a') as stream:stream.write('\nIdentification development outcome\n-----------------------------------\n\n'+json.dumps(r,indent=2)+'\n')
    p=subprocess.run([sys.executable,'publish_github.py'],cwd=ROOT,capture_output=True,text=True);save(OUT/'github_publication.json',{'utc':now(),'returncode':p.returncode,'stdout':p.stdout,'stderr':p.stderr})
    print(json.dumps({'status':r['status'],'chosen':r['chosen'],'production_promoted':False}),flush=True)
except Exception as e:
    save(OUT/'controller_failure.json',{'utc':now(),'error_type':type(e).__name__,'error':str(e)[:500],'mutation_retried':False});raise
