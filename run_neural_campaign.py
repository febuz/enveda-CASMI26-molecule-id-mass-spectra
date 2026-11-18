"""Control plane only: dependency-gated remote notebooks, no local ML/data tests.

Idempotent push receipts prevent duplicate runs. This controller never opens
fresh labels or confirmation metrics and never submits an unverified model.
"""
from pathlib import Path
import datetime,json,subprocess,time,hashlib,re,sys,fcntl
import requests
from kaggle.api.kaggle_api_extended import KaggleApi
from tracking import record as track_record

ROOT=Path(__file__).parent;OUT=ROOT/'reports/progress_20261118/campaign_control';OUT.mkdir(parents=True,exist_ok=True)
_controller_lock=(ROOT/'.campaign_controller.lock').open('a+')
try:fcntl.flock(_controller_lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
except BlockingIOError:raise SystemExit('Another campaign controller already owns the process lock; no duplicate started.')
api=KaggleApi();api.authenticate()


def read_api(function,*args,**kwargs):
    """Retry transport-only read failures; never repeat a mutation blindly."""
    attempt=0
    while True:
        try:
            return function(*args,**kwargs)
        except (requests.exceptions.ConnectionError,requests.exceptions.Timeout,requests.exceptions.HTTPError) as error:
            status=getattr(getattr(error,'response',None),'status_code',None)
            if isinstance(error,requests.exceptions.HTTPError) and status not in (408,429,500,502,503,504):raise
            attempt+=1
            delay=60 if status==429 else 30
            receipt={'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
                'operation':function.__name__,'error_type':type(error).__name__,
                'attempt':attempt,'retry_seconds':delay,'http_status':status,'remote_mutation_retried':False}
            (OUT/'transient_read_error.json').write_text(json.dumps(receipt,indent=2))
            print(json.dumps(receipt),flush=True)
            time.sleep(delay)
jobs={
    'casmi26-expanded-catalogue-ranking':{'existing':True},
    'casmi26-mist-confirmation-inputs':{'existing':True},
    'casmi26-mist-stress-inputs':{'existing':True},
    'casmi26-canonical-structure-cache':{'existing':True},
    'casmi26-mist-development-inputs':{'requires':['casmi26-expanded-catalogue-ranking']},
    'casmi26-mist-candidate-scoring-t4':{'requires':['casmi26-mist-development-inputs','casmi26-mist-confirmation-inputs','casmi26-mist-stress-inputs'],'gpu':True},
    'casmi26-mist-synapse-selection':{'requires':['casmi26-mist-candidate-scoring-t4']},
    'casmi26-mist-frozen-confirmation':{'requires':['casmi26-mist-synapse-selection']},
    'casmi26-mist-synapse-submission':{'requires':['casmi26-mist-frozen-confirmation','casmi26-canonical-structure-cache'],
        'quality_gate':True,'gpu':True,'timeout':12600},
}


def collect(slug,filename):
    destination=OUT/'receipts'/slug;destination.mkdir(parents=True,exist_ok=True)
    paths=list(destination.rglob(filename))
    if not paths:
        read_api(api.kernels_output,'develuse/'+slug,path=str(destination),file_pattern=r'(^|/)'+re.escape(filename)+r'$',quiet=True)
        paths=list(destination.rglob(filename))
    assert len(paths)==1,filename
    return json.loads(paths[0].read_text())


REPORTS={
    'casmi26-expanded-catalogue-ranking':('ranking_quality_report.json',2),
    'casmi26-mist-confirmation-inputs':('mist_ranking_preparation_report.json',1),
    'casmi26-mist-stress-inputs':('mist_ranking_preparation_report.json',1),
    'casmi26-canonical-structure-cache':('structure_cache_report.json',1),
    'casmi26-mist-development-inputs':('mist_ranking_preparation_report.json',1),
    'casmi26-mist-candidate-scoring-t4':('mist_candidate_scoring_report.json',1),
    'casmi26-mist-synapse-selection':('selection_report.json',1),
    'casmi26-mist-frozen-confirmation':('confirmation_report.json',1),
    'casmi26-mist-synapse-submission':('submission_audit.json',1),
}


def track_completed(slug):
    flag=OUT/(slug+'_recorded.json')
    if flag.exists():return False
    filename,version=REPORTS[slug];report=collect(slug,filename)
    folder=ROOT/'experiments/campaign_20261117/kaggle'/slug
    notebook=folder/'notebook.ipynb'
    if not notebook.exists():return False
    row={'version':'2026-11-18.'+slug+'.v'+str(version),'status':report.get('status','complete'),
        'code_sha256':hashlib.sha256(notebook.read_bytes()).hexdigest(),'git_commit':None,
        'kernel_version':version,'model':slug,'kaggle_tested':True,'local_tested':False,'colab_tested':False,
        'kaggle_runtime_seconds':report.get('seconds'),'pandas_imported':report.get('pandas_imported'),
        'official_submission_requested':False,'public_lb_score':None,'private_lb_score':None,'gold_probability':None,
        'validation_protocol':'See versioned '+filename+'; source and role kept separate from official scores',
        'notes':'Automatically collected completed remote receipt; no new result inferred from a running job.'}
    if slug=='casmi26-expanded-catalogue-ranking':
        row.update(cv_dev_mrr25=report['metrics']['expanded']['mrr25'],external_molecules=332,
            notes='Previously observed332-identity DEVELOPMENT; fixed model, broader catalogue. Not fresh confirmation or official score.')
    if slug=='casmi26-mist-synapse-selection':row['cv_dev_mrr25']=report['selected']['mrr25']
    if slug=='casmi26-mist-frozen-confirmation':
        row.update(cv_holdout_mrr25=report['metrics']['selected']['mrr25'],holdout_molecules=128,
            mrr_absolute_delta=report['paired_comparisons']['legacy']['mrr_delta'],
            mrr_delta_ci95=report['paired_comparisons']['legacy']['paired_delta_ci95'],
            top1=report['metrics']['selected']['top1'],top25=report['metrics']['selected']['top25'],
            notes='Fresh own tuning identities with references excluded; target catalogue coverage is conditional; foundation pretraining overlap unknown.')
    shown=subprocess.run(['git','show','HEAD:'+str(notebook.relative_to(ROOT))],cwd=ROOT,capture_output=True)
    if shown.returncode==0 and shown.stdout==notebook.read_bytes():
        row['git_commit']=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
    track_record(row);flag.write_text(json.dumps({'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'version':row['version']},indent=2))
    return True


def publish_receipts():
    publisher=ROOT/'publish_github.py'
    if not publisher.exists():return
    result=subprocess.run([sys.executable,str(publisher)],cwd=ROOT,capture_output=True,text=True)
    (OUT/'github_publish_latest.json').write_text(json.dumps({'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
        'returncode':result.returncode,'stdout':result.stdout,'stderr':result.stderr},indent=2))
    if result.returncode:raise RuntimeError('Private GitHub publication failed; remote jobs are unaffected. See github_publish_latest.json.')
previous=None
while True:
    states={}
    for slug,job in jobs.items():
        # A finished immutable version cannot become running again. Poll only
        # unfinished jobs; otherwise nine status reads per loop waste API quota.
        if previous and previous.get(slug)=='COMPLETE':
            states[slug]='COMPLETE';continue
        try:
            state=read_api(api.kernels_status,'develuse/'+slug)
            states[slug]=getattr(state.status,'name',str(state.status)).upper()
        except Exception as error:
            # Kaggle returns 403 for our not-yet-created private notebook slugs.
            # Treat it as absent only before our first recorded push attempt.
            uncreated=(not job.get('existing') and not (OUT/(slug+'_push.json')).exists())
            if '404' in str(error) or 'not found' in str(error).lower() or (uncreated and 'Permission' in str(error)):
                states[slug]='NOT_CREATED'
            else:raise
    snapshot={'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'states':states}
    (OUT/'status.json').write_text(json.dumps(snapshot,indent=2))
    if states!=previous:print(json.dumps(snapshot),flush=True);previous=states
    failed=[s for s,v in states.items() if v in ('ERROR','CANCELLED','CANCELED')]
    if failed:
        for slug in failed:
            (OUT/(slug+'_failure.log')).write_text(read_api(api.kernels_logs,'develuse/'+slug)[-200000:])
            track_record({'version':'2026-11-18.'+slug+'.failed','status':'remote_failed','model':slug,
                'kaggle_tested':True,'local_tested':False,'colab_tested':False,'official_submission_requested':False,
                'notes':'See versioned failure log; no automatic retry or promotion.'})
        publish_receipts();raise RuntimeError('Remote job failed; inspect before retry: '+','.join(failed))
    changed=False
    for slug,state in states.items():
        if state=='COMPLETE' and slug in REPORTS:changed=track_completed(slug) or changed
    if changed:publish_receipts()
    for slug,job in jobs.items():
        if job.get('existing') or states[slug]!='NOT_CREATED':continue
        if not all(states[r]=='COMPLETE' for r in job['requires']):continue
        if job.get('quality_gate'):
            report=collect('casmi26-mist-frozen-confirmation','confirmation_report.json')
            if not report['eligible_for_full_inference']:
                rejection={'utc':snapshot['utc'],'status':'candidate_failed_predeclared_quality_gate','report':report,
                    'official_submission_requested':False}
                (OUT/'quality_gate_rejection.json').write_text(json.dumps(rejection,indent=2))
                print(json.dumps(rejection),flush=True);raise SystemExit(2)
        receipt=OUT/(slug+'_push.json')
        if receipt.exists():continue
        folder=ROOT/'experiments/campaign_20261117/kaggle'/slug
        args=['kaggle','kernels','push','-p',str(folder),'--timeout',str(job.get('timeout',1500 if job.get('gpu') else 31000))]
        if job.get('gpu'):args+=['--accelerator','NvidiaTeslaT4']
        result=subprocess.run(args,capture_output=True,text=True)
        record={'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'slug':slug,'returncode':result.returncode,
            'stdout':result.stdout,'stderr':result.stderr,'requires':job['requires'],
            'notebook_sha256':hashlib.sha256((folder/'notebook.ipynb').read_bytes()).hexdigest()}
        receipt.write_text(json.dumps(record,indent=2));print(json.dumps(record),flush=True)
        if result.returncode:raise RuntimeError('Push failed; see receipt '+str(receipt))
    if states['casmi26-mist-synapse-submission']=='COMPLETE':
        audit=collect('casmi26-mist-synapse-submission','submission_audit.json')
        assert audit['status']=='passed' and not audit['degraded'] and audit['fallback_molecules']==0
        request=OUT/'official_submit_control.json'
        if not request.exists():
            result=subprocess.run([sys.executable,str(ROOT/'submit_neural_official.py'),'--kernel','develuse/casmi26-mist-synapse-submission','--version','1'],
                capture_output=True,text=True)
            record={'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'returncode':result.returncode,
                'stdout':result.stdout,'stderr':result.stderr}
            request.write_text(json.dumps(record,indent=2));print(json.dumps(record),flush=True)
            if result.returncode:raise RuntimeError('Submission control failed; inspect intent/receipt before retry')
            publish_receipts()
        print('Validated offline ensemble submission requested; score and medal remain unverified.',flush=True);break
    time.sleep(30)
