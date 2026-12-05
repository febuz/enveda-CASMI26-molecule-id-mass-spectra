"""Remote-only ring data -> Synapse classifier, with evidence capture, no promotion."""
from pathlib import Path
import datetime,fcntl,hashlib,json,subprocess,sys,time
import requests
from kaggle.api.kaggle_api_extended import KaggleApi
from tracking import record
ROOT=Path(__file__).parent;BASE=ROOT/'experiments/generalization_20261118';OUT=ROOT/'reports/progress_20261118/generalization/ring_control';OUT.mkdir(exist_ok=True)
lock=(ROOT/'.ring_router_campaign.lock').open('a+');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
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
    r=read(api.kernels_status,ref);s=getattr(r.status,'name',str(r.status)).upper()
    if s in ['ERROR','CANCELLED','CANCELED']:
        raw=read(api.kernels_logs,ref)
        try:raw=''.join(v.get('data','') for v in json.loads(raw))
        except Exception:raw=str(raw)
        (OUT/(ref.split('/')[1]+'_failure.log')).write_text(raw[-250000:]);raise RuntimeError('Remote module failed: '+ref)
    return s
def collect(ref,name):
    folder=OUT/'receipts'/ref.split('/')[1];folder.mkdir(parents=True,exist_ok=True);found=list(folder.rglob(name))
    if not found:
        read(api.kernels_output,ref,path=str(folder),file_pattern=r'(^|/)('+name+r'|source_manifest.json|frozen_ring_router.json)$',quiet=True);found=list(folder.rglob(name))
    assert len(found)==1;return json.loads(found[0].read_text())
def publish():
    p=subprocess.run([sys.executable,'publish_github.py'],cwd=ROOT,capture_output=True,text=True);save(OUT/'github_publication.json',{'utc':now(),'returncode':p.returncode,'stdout':p.stdout,'stderr':p.stderr,'publication_needs_retry':p.returncode!=0})
    if p.returncode:print('Publication receipt saved; continue remote experiment dependencies.',flush=True)
try:
    active=json.loads((BASE/'ring_router_active.json').read_text())
    data='develuse/casmi26-ring-family-training-data/'+str(active['data_version']);training='develuse/casmi26-ring-family-synapse-router'
    while True:
        s=status(data);save(OUT/'status.json',{'utc':now(),'stage':'data_preparation','status':s})
        if s=='COMPLETE':break
        time.sleep(45)
    report=collect(data,'ring_data_report.json');assert report['identity_overlap']==report['scaffold_group_overlap']==0 and not report['old_augmentation_locked_file_opened']
    record({'version':'2026-11-18.ring_router.data.v'+str(active['data_version']),'status':report['status'],'code_sha256':hashlib.sha256((BASE/'prepare_ring_router.py').read_bytes()).hexdigest(),
        'kaggle_tested':True,'local_tested':False,'colab_tested':False,'kaggle_runtime_seconds':report['seconds'],'kernel_version':active['data_version'],
        'validation_protocol':report['scaffold_rule'],'notes':'Training pool contained in old14032, all8448 augmentation identities excluded. No strict256 inputs or truth. Positive-mode pilot; classification not MRR.'})
    receipt=OUT/'training_push.json';intent=OUT/'training_push_intent.json';plan=json.loads((BASE/'ring_router_plan.json').read_text())
    assert hashlib.sha256((BASE/'train_ring_router.py').read_bytes()).hexdigest()==plan['training_worker_sha256']
    if not receipt.exists():
        assert not intent.exists(),'Ambiguous mutation intent; inspect before retry'
        save(intent,{'utc':now(),'training_worker_sha256':plan['training_worker_sha256']})
        r=api.kernels_push(str(BASE/'kaggle'/training.split('/')[1]),timeout=1800);value=json.loads(str(r));save(receipt,{'utc':now(),'result':value});assert not value.get('error')
        record({'version':'2026-11-18.ring_router.synapse.v'+str(value['versionNumber']),'status':'remote_running','code_sha256':plan['training_worker_sha256'],'kernel_version':value['versionNumber'],
            'kaggle_tested':False,'local_tested':False,'colab_tested':False,'model':'Ring family probability classifier, SynapseML multiclass','official_submission_requested':False})
        publish()
    extra=OUT/'extra_data_push.json';extra_intent=OUT/'extra_data_push_intent.json'
    if not extra.exists():
        assert not extra_intent.exists(),'Ambiguous external-curation push intent'
        save(extra_intent,{'utc':now(),'source_sha256':hashlib.sha256((BASE/'curate_ring_external.py').read_bytes()).hexdigest()})
        response=api.kernels_push(str(BASE/'kaggle/casmi26-ring-family-extra-data'),timeout=1800);value=json.loads(str(response));save(extra,{'utc':now(),'result':value});assert not value.get('error')
    version=json.loads(receipt.read_text())['result']['versionNumber'];ref=training+'/'+str(version)
    while True:
        s=status(ref);save(OUT/'status.json',{'utc':now(),'stage':'training_and_scaffold_validation','status':s})
        if s=='COMPLETE':break
        time.sleep(45)
    r=collect(ref,'ring_router_report.json');save(OUT/'final_outcome.json',r)
    cv=r['variants'][r['chosen_by_development']]['scaffold_validation']
    record({'version':'2026-11-18.ring_router.synapse.v'+str(version),'status':r['status'],'kaggle_tested':True,'kaggle_runtime_seconds':r['seconds'],
        'ring_class_accuracy':cv['accuracy'],'ring_class_top2_accuracy':cv['top2_accuracy'],'ring_class_macro_auc':cv['macro_ovr_auc_supported_classes'],
        'ring_class_log_loss':cv['log_loss'],'ring_class_brier':cv['brier_multiclass'],'ring_class_ece':cv['ece_5bins'],
        'ring_classification_validation':r['variants'][r['chosen_by_development']]['scaffold_validation'],'pandas_imported':r['pandas_imported'],
        'notes':'Class accuracy/AUC/calibration only. No identification MRR measured, no ranking experts or competition deployment promoted. Separate scaffold validation and noise control.'})
    with (ROOT/'docs/RING_FAMILY_SPECIALISTS_2026-11-18.rst').open('a') as stream:stream.write('\nMeasured classification outcome\n-------------------------------\n\n'+json.dumps(r,indent=2)+'\n')
    extra_value=json.loads(extra.read_text())['result'];extra_ref='develuse/casmi26-ring-family-extra-data/'+str(extra_value['versionNumber'])
    while True:
        s=status(extra_ref);save(OUT/'status.json',{'utc':now(),'stage':'extra_measured_data_curation','status':s})
        if s=='COMPLETE':break
        time.sleep(45)
    er=collect(extra_ref,'ring_external_report.json');save(OUT/'extra_data_outcome.json',er)
    record({'version':'2026-11-18.ring_router.extra_data.v'+str(extra_value['versionNumber']),'status':er['status'],'kaggle_tested':True,'local_tested':False,'colab_tested':False,
        'code_sha256':hashlib.sha256((BASE/'curate_ring_external.py').read_bytes()).hexdigest(),'kernel_version':extra_value['versionNumber'],'kaggle_runtime_seconds':er['seconds'],
        'notes':'CC BY4.0 MSnLib measured training curation only; outside-pilot identities not auto-trained; no quality or independent validation claim.'})
    with (ROOT/'docs/RING_FAMILY_SPECIALISTS_2026-11-18.rst').open('a') as stream:stream.write('\nExtra measured data outcome\n----------------------------\n\n'+json.dumps(er,indent=2)+'\n')
    publish();print(json.dumps({'utc':now(),'status':r['status'],'chosen':r['chosen_by_development'],'classification':r['variants'][r['chosen_by_development']]['scaffold_validation']},indent=2),flush=True)
except Exception as e:
    save(OUT/'controller_failure.json',{'utc':now(),'error_type':type(e).__name__,'error':str(e)[:500],'mutation_retried':False});raise
