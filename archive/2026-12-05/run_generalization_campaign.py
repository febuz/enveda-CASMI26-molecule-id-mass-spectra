"""API-only dependency controller; all data/model work stays on Kaggle."""
from pathlib import Path
import datetime,fcntl,hashlib,json,re,subprocess,sys,time
import requests
from kaggle.api.kaggle_api_extended import KaggleApi
from tracking import record

ROOT=Path(__file__).parent;BASE=ROOT/'experiments/generalization_20261118';OUT=ROOT/'reports/progress_20261118/generalization/control';OUT.mkdir(parents=True,exist_ok=True)
lock=(ROOT/'.generalization_campaign.lock').open('a+');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
api=KaggleApi();api.authenticate()
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def save(p,v):p.write_text(json.dumps(v,indent=2,allow_nan=False))
def read_api(fn,*args,**kwargs):
    while True:
        try:return fn(*args,**kwargs)
        except (requests.exceptions.ConnectionError,requests.exceptions.Timeout,requests.exceptions.HTTPError) as e:
            code=getattr(getattr(e,'response',None),'status_code',None)
            if isinstance(e,requests.exceptions.HTTPError) and code not in (408,429,500,502,503,504):raise
            save(OUT/'transient_read_error.json',{'utc':now(),'operation':fn.__name__,'error_type':type(e).__name__,'http_status':code,'mutation_retried':False})
            time.sleep(45)
def status(slug):
    r=read_api(api.kernels_status,'develuse/'+slug);s=getattr(r.status,'name',str(r.status)).upper()
    if s in ('ERROR','CANCELLED','CANCELED'):
        raw=read_api(api.kernels_logs,'develuse/'+slug)
        try:raw=''.join(v.get('data','') for v in json.loads(raw))
        except Exception:raw=str(raw)
        (OUT/(slug+'_failure.log')).write_text(raw[-250000:]);raise RuntimeError('Remote job failed: '+slug)
    return s
def collect(slug,filename,version=1):
    path=OUT/'receipts'/slug;path.mkdir(parents=True,exist_ok=True);found=list(path.rglob(filename))
    if not found:
        read_api(api.kernels_output,'develuse/'+slug+'/'+str(version),path=str(path),file_pattern=r'(^|/)('+re.escape(filename)+r'|source_manifest.json|strict_per_identity.csv)$',quiet=True)
        found=list(path.rglob(filename))
    assert len(found)==1,filename
    return json.loads(found[0].read_text())
def publish():
    r=subprocess.run([sys.executable,'publish_github.py'],cwd=ROOT,capture_output=True,text=True)
    save(OUT/'github_publication.json',{'utc':now(),'returncode':r.returncode,'stdout':r.stdout,'stderr':r.stderr})
    assert r.returncode==0,'See GitHub publication receipt'
def duration(v):
    s=str(v);s=s[:-3] if s.endswith('.0s') else s.removesuffix('s');return float(s)
def push_once(slug,gpu=False):
    receipt=OUT/(slug+'_push.json');intent=OUT/(slug+'_intent.json')
    if receipt.exists():return
    assert not intent.exists(),'Unresolved push intent; inspect remote state before any repeated mutation.'
    selection=json.loads((BASE/'frozen_primary_forward.json').read_text())
    assert hashlib.sha256((BASE/'predict_strict_forward.py').read_bytes()).hexdigest()==selection['prediction_worker_sha256']
    assert hashlib.sha256((BASE/'evaluate_strict_forward.py').read_bytes()).hexdigest()==selection['evaluation_worker_sha256']
    if gpu:
        quota=json.loads(str(read_api(api.quota_view)));save(OUT/'quota_before_strict_inference.json',quota)
        q=quota['gpuQuota'];assert duration(q['timeUsed'])+duration(q['timeReserved'])+1800+12600<=duration(q['totalTimeAllowed']),'Insufficient GPU headroom while retaining final-test reserve'
    folder=BASE/'kaggle'/slug
    save(intent,{'utc':now(),'notebook_sha256':hashlib.sha256((folder/'notebook.ipynb').read_bytes()).hexdigest(),'gpu':gpu,'automatic_mutation_retry':False})
    result=api.kernels_push(str(folder),timeout=1800 if gpu else 3600,acc='NvidiaTeslaT4' if gpu else None)
    value=json.loads(str(result));save(receipt,{'utc':now(),'result':value})
    assert not value.get('error'),value.get('error')
    print(json.dumps({'utc':now(),'pushed':slug,'version':value.get('versionNumber')}),flush=True)

try:
    baseline='casmi26-strict-blind-baseline';predict='casmi26-strict-forward-inference';evaluate='casmi26-strict-forward-confirmation'
    states={};done={}
    while True:
        for slug in [baseline,predict,evaluate]:
            if slug!=baseline and not (OUT/(slug+'_push.json')).exists():states[slug]='NOT_CREATED';continue
            if states.get(slug)!='COMPLETE':states[slug]=status(slug)
        save(OUT/'status.json',{'utc':now(),'states':states,'primary':'FIORA_quality40','new_locked_labels_locally_downloaded':False})
        if states[baseline]=='COMPLETE' and predict not in done:
            r=collect(baseline,'blind_baseline_report.json');assert r['molecules']==256 and not r['ground_truth_labels_opened']
            push_once(predict,True);done[predict]=True;publish()
        if states.get(predict)=='COMPLETE' and evaluate not in done:
            r=collect(predict,'strict_forward_report.json');assert r['molecules']==256 and not r['labels_opened']
            push_once(evaluate);done[evaluate]=True;publish()
        if states.get(evaluate)=='COMPLETE':
            r=collect(evaluate,'strict_confirmation_report.json')
            save(OUT/'strict256_consumed_once.json',{'utc':now(),'selection_sha256':r['selection_sha256'],'model_unchanged':not r['selected_configuration_changed'],'raw_label_values_downloaded':False})
            record({'version':'2026-11-18.generalization.strict256.primary','status':r['status'],'model':'Frozen FIORA_quality40 + original baseline',
                'code_sha256':hashlib.sha256((BASE/'evaluate_strict_forward.py').read_bytes()).hexdigest(),'kernel_version':1,
                'kaggle_tested':True,'local_tested':False,'colab_tested':False,'cv_holdout_mrr25':r['selected']['mrr25'],'holdout_molecules':256,
                'mrr_absolute_delta':r['mrr_delta'],'mrr_delta_ci95':r['paired_identity_ci95'],'top1':r['selected']['top1'],
                'kaggle_runtime_seconds':r['seconds'],'official_submission_requested':False,
                'validation_protocol':r['foundation_pretraining_overlap'],'notes':'One frozen primary, strict project-reserved256 real identities; no full400 offline or new-method noise verification yet. Old augmentation128 remains closed.'})
            summary={'utc':now(),'status':'fresh_positive_candidate_pending_full_validation' if r['eligible_for_full_competition_test'] else 'fresh_primary_gate_failed_baseline_retained',
                'metrics':r,'production_promoted':False,'official_submission_requested':False}
            save(OUT/'final_outcome.json',summary)
            doc=ROOT/'docs/GENERALIZATION_2026-11-18.rst'
            with doc.open('a') as f:f.write('\nOne-time strict256 confirmation\n--------------------------------\n\n'+json.dumps(summary,indent=2)+'\n')
            publish();print(json.dumps(summary),flush=True);break
        time.sleep(45)
except Exception as e:
    save(OUT/'controller_failure.json',{'utc':now(),'error_type':type(e).__name__,'error':str(e)[:400],'no_automatic_mutation_retry':True})
    raise
