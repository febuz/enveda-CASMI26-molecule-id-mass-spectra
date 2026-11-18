"""API-only regression -> full offline run -> one authorized repair submission.

Never promotes unconfirmed FIORA/relative models. No local training/data tests.
An intent without a response stops automatic retries after ambiguous mutations.
"""
from pathlib import Path
import datetime,fcntl,hashlib,json,subprocess,sys,time
import requests
from kaggle.api.kaggle_api_extended import KaggleApi
from tracking import record
ROOT=Path(__file__).parent;BASE=ROOT/'experiments/generalization_20261118';OUT=ROOT/'reports/progress_20261118/generalization/safe_submission_control';OUT.mkdir(parents=True,exist_ok=True)
LOCK=(ROOT/'.safe_submission_repair.lock').open('a+');fcntl.flock(LOCK,fcntl.LOCK_EX|fcntl.LOCK_NB)
COMP='enveda-CASMI26-molecule-id-mass-spectra';CONTRACT='develuse/casmi26-safe-fragment-contract';FULL='develuse/casmi26-safe-fragment-submission'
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
def state(ref):
    response=read(api.kernels_status,ref);s=getattr(response.status,'name',str(response.status)).upper()
    if s in ['ERROR','CANCELLED','CANCELED']:
        raw=read(api.kernels_logs,ref)
        try:raw=''.join(r.get('data','') for r in json.loads(raw))
        except Exception:raw=str(raw)
        (OUT/(ref.split('/')[-1]+'_failure.log')).write_text(raw[-250000:]);raise RuntimeError('Remote execution failed: '+ref)
    return s
def collect(ref,name):
    folder=OUT/'receipts'/ref.split('/')[1];folder.mkdir(parents=True,exist_ok=True)
    found=list(folder.rglob(name))
    if not found:
        read(api.kernels_output,ref,path=str(folder),file_pattern=r'(^|/)('+name+r'|source_manifest.json)$',quiet=True);found=list(folder.rglob(name))
    assert len(found)==1;return json.loads(found[0].read_text()),folder
def publish():
    r=subprocess.run([sys.executable,'publish_github.py'],cwd=ROOT,capture_output=True,text=True)
    save(OUT/'github_publication.json',{'utc':now(),'returncode':r.returncode,'stdout':r.stdout,'stderr':r.stderr});assert r.returncode==0
def add_doc(text):
    with (ROOT/'docs/GENERALIZATION_2026-11-18.rst').open('a') as stream:stream.write('\n'+text+'\n')

try:
    contract_ready=False
    while not contract_ready:
        s=state(CONTRACT+'/1');save(OUT/'status.json',{'utc':now(),'stage':'functional_contract','state':s})
        if s=='COMPLETE':
            r,folder=collect(CONTRACT+'/1','safe_contract_report.json');assert r['status']=='passed_safe_inference_contract' and not r['pandas_imported']
            source=json.loads(next(folder.rglob('source_manifest.json')).read_text())
            assert source['competition_safe_inference.py']==hashlib.sha256((BASE/'competition_safe_inference.py').read_bytes()).hexdigest()
            record({'version':'2026-11-18.generalization.casmi26-safe-fragment-contract.v1','status':r['status'],'kaggle_tested':True,
                'kaggle_runtime_seconds':r['seconds'],'validation_protocol':'Dynamic1/2 identity inputs, malformed peaks, repeated acquisitions, empty spectra, leading-zero IDs, timed completion, known tautomer regression; no accuracy labels'})
            contract_ready=True
        else:time.sleep(45)
    push=OUT/'full_push.json';intent=OUT/'full_push_intent.json'
    if not push.exists():
        assert not intent.exists(),'Ambiguous push intent; inspect before retry'
        save(intent,{'utc':now(),'source_sha256':hashlib.sha256((BASE/'competition_safe_inference.py').read_bytes()).hexdigest()})
        response=api.kernels_push(str(BASE/'kaggle'/FULL.split('/')[1]),timeout=32000)
        value=json.loads(str(response));save(push,{'utc':now(),'result':value});assert not value.get('error')
        record({'version':'2026-11-18.execution_repair.full.v1','status':'remote_running','kernel_version':value['versionNumber'],
            'code_sha256':hashlib.sha256((BASE/'competition_safe_inference.py').read_bytes()).hexdigest(),'kaggle_tested':False,'local_tested':False,'colab_tested':False,
            'model':'Original frozen fragment model with streaming/metric execution repair','official_submission_requested':False})
        publish()
    version=json.loads(push.read_text())['result']['versionNumber'];ref=FULL+'/'+str(version)
    while True:
        s=state(ref);save(OUT/'status.json',{'utc':now(),'stage':'full_public_offline_execution','state':s,'kernel':ref})
        if s=='COMPLETE':break
        time.sleep(45)
    audit,folder=collect(ref,'submission_audit.json')
    assert audit['status']=='passed' and all(audit[k] for k in ['all_ids_once','all_smiles_valid','metric_unique_candidates'])
    assert not audit['degraded'] and audit['fallback_molecules']==0 and audit['fit_calls']==0 and not audit['query_labels_read'] and not audit['pandas_imported']
    assert audit['molecules']>0 and audit['seconds']<32400 and not audit['new_model_quality_claim']
    manifest=json.loads(next(folder.rglob('source_manifest.json')).read_text());assert manifest['competition_safe_inference.py']==json.loads(intent.read_text())['source_sha256']
    record({'version':'2026-11-18.execution_repair.full.v1','status':'public_offline_execution_passed','kaggle_tested':True,'kaggle_runtime_seconds':audit['seconds'],
        'notes':'Public actual-input execution only; hidden rerun and official score remain separate. Original trained model, no new quality claim.'})
    request=OUT/'official_request.json';official_intent=OUT/'official_request_intent.json'
    if not request.exists():
        assert not official_intent.exists(),'Ambiguous submission intent; inspect official refs before retry'
        before=[json.loads(str(r)) for r in read(api.competition_submissions,COMP,page_size=20)]
        save(OUT/'submissions_before.json',before)
        message='Frozen fragment execution repair 2026-11-18 v1: Polars streaming, dynamic input IDs and metric-safe source SMILES. Original trained weights; no quality or medal claim.'
        save(official_intent,{'utc':now(),'kernel':FULL,'version':version,'submission_sha256':audit['submission_sha256'],'message':message,
            'authorization':'Existing explicit request for a functioning first official entry; earlier two attempts failed hidden rerun'})
        response=api.competition_submit_code(file_name='submission.csv',message=message,competition=COMP,kernel=FULL,kernel_version=version,quiet=True)
        value=json.loads(str(response));save(request,{'utc':now(),'result':value,'kernel':FULL,'version':version})
    before=json.loads((OUT/'submissions_before.json').read_text());previous={r['ref'] for r in before};official_ref=None
    while official_ref is None:
        submissions=[json.loads(str(r)) for r in read(api.competition_submissions,COMP,page_size=20)]
        found=[r for r in submissions if r['ref'] not in previous and 'Frozen fragment execution repair 2026-11-18 v1' in (r.get('description') or '')]
        assert len(found)<=1,'More than one matching request; inspect manually'
        if found:official_ref=found[0]['ref']
        else:time.sleep(45)
    record({'version':'2026-11-18.execution_repair.full.v1','status':'official_repair_request_accepted','official_submission_requested':True,'official_submission_ref':official_ref})
    publish()
    while True:
        s=json.loads(str(read(api.get_submission,official_ref)));save(OUT/'official_latest.json',{'utc':now(),'submission':s})
        error=s.get('errorDescription');complete=s.get('status')=='COMPLETE';score=s.get('publicScore')
        if error or complete:
            status='official_hidden_rerun_failed' if error else 'official_completed_score_unavailable' if score is None else 'official_scored'
            final={'utc':now(),'status':status,'submission_ref':official_ref,'submission':s,'public_score':score,'award_claim':False,'hidden_traceback_exposed':False}
            save(OUT/'final_outcome.json',final)
            record({'version':'2026-11-18.execution_repair.full.v1','status':status,'public_lb_score':score,'official_submission_error':error,
                'official_scoring_verified':score is not None and not error,'notes':'Status and errorDescription checked together. No score or medal inferred from COMPLETE alone.'})
            add_doc('Official execution-repair outcome\n---------------------------------\n\n'+json.dumps(final,indent=2));publish();print(json.dumps(final),flush=True);break
        time.sleep(45)
except Exception as e:
    save(OUT/'controller_failure.json',{'utc':now(),'error_type':type(e).__name__,'error':str(e)[:600],'mutation_automatically_retried':False})
    raise
