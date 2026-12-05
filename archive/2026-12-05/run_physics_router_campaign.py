"""API-only quantum labels/embedding -> classifiers -> controlled ranking experts."""
from pathlib import Path
import datetime,fcntl,hashlib,json,subprocess,sys,time
import requests
from kaggle.api.kaggle_api_extended import KaggleApi
from tracking import record
ROOT=Path(__file__).parent;BASE=ROOT/'experiments/physics_router_20261118';OUT=ROOT/'reports/progress_20261118/physics_router/control';OUT.mkdir(parents=True,exist_ok=True)
lock=(ROOT/'.physics_router_campaign.lock').open('a+');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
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
def state(slug):
    r=read(api.kernels_status,'develuse/'+slug);s=getattr(r.status,'name',str(r.status)).upper()
    if s in ['ERROR','CANCELLED','CANCELED']:
        raw=read(api.kernels_logs,'develuse/'+slug)
        try:raw=''.join(v.get('data','') for v in json.loads(raw))
        except Exception:raw=str(raw)
        (OUT/(slug+'_failure.log')).write_text(raw[-300000:]);raise RuntimeError('Remote physics stage failed: '+slug)
    return s
def collect(slug,name):
    folder=OUT/'receipts'/slug;folder.mkdir(parents=True,exist_ok=True);found=list(folder.rglob(name))
    if not found:
        read(api.kernels_output,'develuse/'+slug+'/1',path=str(folder),file_pattern=r'(^|/)('+name+r'|source_manifest.json|frozen_physics_classifiers.json|frozen_experts_selection.json)$',quiet=True);found=list(folder.rglob(name))
    assert len(found)==1;return json.loads(found[0].read_text())
def push(slug):
    receipt=OUT/(slug+'_push.json');intent=OUT/(slug+'_intent.json')
    if receipt.exists():return
    assert not intent.exists(),'Unresolved mutation intent; inspect before retry'
    folder=BASE/'kaggle'/slug;save(intent,{'utc':now(),'notebook_sha256':hashlib.sha256((folder/'notebook.ipynb').read_bytes()).hexdigest(),'gpu':False})
    r=api.kernels_push(str(folder),timeout=1800);value=json.loads(str(r));save(receipt,{'utc':now(),'result':value});assert not value.get('error')
def publish():
    r=subprocess.run([sys.executable,'publish_github.py'],cwd=ROOT,capture_output=True,text=True);save(OUT/'github_publication.json',{'utc':now(),'returncode':r.returncode,'stdout':r.stdout,'stderr':r.stderr})
def note(title,value):
    with (ROOT/'docs/QUANTUM_PRECLASSIFICATION_2026-11-18.rst').open('a') as stream:stream.write('\n'+title+'\n'+'-'*len(title)+'\n\n'+json.dumps(value,indent=2)+'\n')
try:
    quantum='casmi26-ion-quantum-labels';embedding='casmi26-physics-regime-dreams-t4';classifier='casmi26-quantum-regime-classifiers';experts='casmi26-quantum-soft-ranking-experts'
    states={}
    while True:
        for slug in [quantum,embedding]:
            if states.get(slug)!='COMPLETE':states[slug]=state(slug)
        save(OUT/'status.json',{'utc':now(),'stage':'physics_and_spectral_data','states':states})
        if all(states[s]=='COMPLETE' for s in [quantum,embedding]):break
        time.sleep(45)
    qr=collect(quantum,'quantum_labels_report.json');er=collect(embedding,'physics_embeddings_report.json')
    assert qr['status']=='completed_actual_ion_quantum_labels' and er['status']=='passed_frozen_dreams_physics_embeddings'
    record({'version':'2026-11-18.physics.quantum_labels.v1','status':qr['status'],'code_sha256':hashlib.sha256((BASE/'quantum_labels.py').read_bytes()).hexdigest(),
        'kaggle_tested':True,'local_tested':False,'colab_tested':False,'kernel_version':1,'kaggle_runtime_seconds':qr['seconds'],
        'notes':'Actual explicit protonated GFN2 single points and neutral charge controls at classical geometries; descriptors not BDE/PA/measured mechanisms; no MS quality claim.'})
    record({'version':'2026-11-18.physics.dreams_embeddings.v1','status':er['status'],'code_sha256':hashlib.sha256((BASE/'encode_physics_spectra.py').read_bytes()).hexdigest(),
        'kaggle_tested':True,'local_tested':False,'colab_tested':False,'kernel_version':1,'kaggle_runtime_seconds':er['seconds'],
        'notes':'Tesla T4 frozen DreaMS; CPU/CUDA parity in same Kaggle run. No Colab test claim. Known train spectra/noise/eligible extra acquisitions plus label-free consumed query encoding.'})
    note('Actual physics and encoding receipts',{'quantum':{k:qr[k] for k in ['status','attempted','converged','roles','seconds']},'encoding':{k:er[k] for k in ['status','training_rows','measured_extra_rows_selected','seconds','cpu_cuda_min_cosine']}})
    push(classifier);publish()
    while True:
        s=state(classifier);save(OUT/'status.json',{'utc':now(),'stage':'physics_classifiers','state':s})
        if s=='COMPLETE':break
        time.sleep(45)
    cr=collect(classifier,'physics_classifiers_report.json');note('Classifier outcome',cr)
    record({'version':'2026-11-18.physics.classifiers.v1','status':cr['status'],'code_sha256':hashlib.sha256((BASE/'train_physics_classifiers.py').read_bytes()).hexdigest(),
        'kernel_version':1,'kaggle_tested':True,'local_tested':False,'colab_tested':False,'kaggle_runtime_seconds':cr['seconds'],'physics_classification':cr['models'],
        'notes':'Development-selected histogram/DreaMS/hybrid classifiers; reused scaffold validation. No fresh identification or medal gain implied.'})
    push(experts);publish()
    while True:
        s=state(experts);save(OUT/'status.json',{'utc':now(),'stage':'learned_experts_development','state':s})
        if s=='COMPLETE':break
        time.sleep(45)
    rr=collect(experts,'physics_experts_report.json');save(OUT/'final_outcome.json',rr);note('Ranking expert outcome',rr)
    record({'version':'2026-11-18.physics.ranking_experts.v1','status':rr['status'],'code_sha256':hashlib.sha256((BASE/'train_physics_experts.py').read_bytes()).hexdigest(),
        'kernel_version':1,'kaggle_tested':True,'local_tested':False,'colab_tested':False,'kaggle_runtime_seconds':rr['seconds'],
        'physics_expert_selection':rr['chosen'],'notes':'Predicted-regime weighted experts vs global,ring,uniform and shuffled controls; identity OOF/source-transfer on460 consumed development identities. New confirmation required.'})
    save(OUT/'promotion_gate.json',{'utc':now(),'development_candidate_available':rr['chosen'] is not None,'fresh_identification_confirmation_done':False,'production_promoted':False,'official_submission_requested':False,'gold_probability':None})
    publish();print(json.dumps({'status':rr['status'],'chosen':rr['chosen'],'production_promoted':False}),flush=True)
except Exception as e:
    save(OUT/'controller_failure.json',{'utc':now(),'error_type':type(e).__name__,'error':str(e)[:600],'mutation_retried':False});raise
