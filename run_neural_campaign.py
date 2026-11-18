"""Control plane only: dependency-gated remote notebooks, no local ML/data tests.

Idempotent push receipts prevent duplicate runs. This controller never opens
fresh labels or confirmation metrics and never submits an unverified model.
"""
from pathlib import Path
import datetime,json,subprocess,time,hashlib,re,sys
from kaggle.api.kaggle_api_extended import KaggleApi

ROOT=Path(__file__).parent;OUT=ROOT/'reports/progress_20261118/campaign_control';OUT.mkdir(parents=True,exist_ok=True)
api=KaggleApi();api.authenticate()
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
        api.kernels_output('develuse/'+slug,path=str(destination),file_pattern=r'(^|/)'+re.escape(filename)+r'$',quiet=True)
        paths=list(destination.rglob(filename))
    assert len(paths)==1,filename
    return json.loads(paths[0].read_text())
previous=None
while True:
    states={}
    for slug,job in jobs.items():
        try:
            state=api.kernels_status('develuse/'+slug)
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
    if failed:raise RuntimeError('Remote job failed; inspect before retry: '+','.join(failed))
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
        print('Validated offline ensemble submission requested; score and medal remain unverified.',flush=True);break
    time.sleep(30)
