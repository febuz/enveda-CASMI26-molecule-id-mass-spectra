"""API-only sequential research control. All computation/data stay on Kaggle."""
from pathlib import Path
import csv,datetime,fcntl,hashlib,json,subprocess,sys,time
import requests
from kaggle.api.kaggle_api_extended import KaggleApi
from tracking import record
ROOT=Path(__file__).parent;BASE=ROOT/'experiments/forum_techniques_20261118';OUT=ROOT/'reports/progress_20261118'
lock=(ROOT/'.forum_campaign.lock').open('a+')
try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
except BlockingIOError:raise SystemExit('Forum campaign already active.')
api=KaggleApi();api.authenticate()


def read(function,*args,**kwargs):
    while True:
        try:return function(*args,**kwargs)
        except (requests.exceptions.ConnectionError,requests.exceptions.Timeout) as error:
            print(json.dumps({'utc':now(),'read_error':type(error).__name__,'retry_seconds':30}),flush=True);time.sleep(30)


def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def source(p):
    row={'code_sha256':sha(p),'git_commit':None};shown=subprocess.run(['git','show','HEAD:'+str(p.relative_to(ROOT))],cwd=ROOT,capture_output=True)
    if shown.returncode==0 and shown.stdout==p.read_bytes():row['git_commit']=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
    return row


def publish():subprocess.run([sys.executable,str(ROOT/'publish_github.py')],cwd=ROOT,check=True)


def collect(slug,folder,filename):
    path=next(folder.rglob(filename),None)
    if path is None:
        pattern=r'(^|/)('+filename+r'|per_identity.csv|generation_per_identity.csv|preregistered_plan.json|source_manifest.json|runtime_manifest.json)$'
        read(api.kernels_output,'develuse/'+slug+'/1',path=str(folder),file_pattern=pattern,quiet=True)
        paths=list(folder.rglob(filename));assert len(paths)==1;path=paths[0]
    report=json.loads(path.read_text());assert not report['pandas_imported']
    return report


def track_shortlist(r,notebook,folder):
    assert r['baseline_parity'] and r['top25_candidate_sets_unchanged'] and not r['fresh_confirmation_accessed']
    assert abs(r['baseline']['mrr25']-.283400790140248)<1e-12
    rows=list(csv.DictReader(next(folder.rglob('per_identity.csv')).open()));assert len(rows)==332
    for name,v in r['methods'].items():
        assert abs(sum(float(x['clean__'+name+'_rr']) for x in rows)/332-v['metrics']['clean']['mrr25'])<1e-12
        graph=name.startswith('network');ci=v.get('component_delta_ci95') if graph else v['paired_identity_delta_ci95']
        if name=='network_placebo025' and not r.get('placebo_components_use_permuted_membership'):ci=None
        record({**source(notebook),'version':'2026-11-18.forum.shortlist.v2.'+name,'status':r['status'],
            'model':name+'; fixed-top25 postprocessor','kernel_version':1,'kaggle_tested':True,'local_tested':False,'colab_tested':False,
            'cv_dev_mrr25':v['metrics']['clean']['mrr25'],'top1':v['metrics']['clean']['top1'],'top25':v['metrics']['clean']['top25'],
            'mrr_absolute_delta':v['absolute_mrr_delta'],'mrr_delta_ci95':ci,'kaggle_runtime_seconds':r['seconds'],
            'pandas_imported':False,'official_submission_requested':False,'public_lb_score':None,'gold_probability':None,
            'validation_protocol':r['protocol'],'notes':json.dumps({'scope':'Reused development, not independent confirmation',
                'postprocessor_noise_drop':v['worst_postprocessor_noise_drop'],'familywise_ci':v.get('component_familywise_delta_ci') if graph and (name!='network_placebo025' or r.get('placebo_components_use_permuted_membership')) else v['familywise_delta_ci'] if not graph else None,
                'shared_batch_runtime_not_per_method':True,'placebo_dependency_ci_excluded':name=='network_placebo025' and not r.get('placebo_components_use_permuted_membership'),'production_promoted':False})})
    doc=ROOT/'docs/FORUM_ABLATIONS_2026-11-18.rst';text=doc.read_text().split('\nMeasured shortlist results (v2)\n')[0]
    lines=['','Measured shortlist results (v2)','--------------------------------','',
        f"Remote baseline MRR@25 {r['baseline']['mrr25']:.10f}; top1 {r['baseline']['top1']:.6f}. All332 identities retained.",
        f"Worker duration {r['seconds']:.3f}s shared across the whole batch; no GPU, pandas or fitting.",'']
    for name,v in r['methods'].items():
        lines.append(f"* {name}: MRR {v['metrics']['clean']['mrr25']:.10f}; delta {v['absolute_mrr_delta']:+.10f}; top1 {v['metrics']['clean']['top1']:.6f}; worst postprocessor noise drop {v['worst_postprocessor_noise_drop']:.6f}.")
    lines+=['','Detailed identity/component and familywise intervals are in the small JSON receipt.',
        'Fast-version placebo component intervals use the actual permuted graph membership.',
        'No method is automatically selected or promoted by these development results.','']
    doc.write_text(text+'\n'.join(lines))


def track_generation(r,notebook):
    assert not r['ranked_mrr_measured'] and not r['unknown_truth_formula_used'] and not r['hidden_test_or_fresh_confirmation_accessed']
    for name,v in r['settings'].items():
        record({**source(notebook),'version':'2026-11-18.forum.generation.v1.'+name,'status':r['status'],'model':name+'; generation coverage only',
            'kernel_version':1,'kaggle_tested':True,'local_tested':False,'colab_tested':False,'cv_dev_mrr25':None,
            'candidate_recall':v['union_coverage'],'kaggle_runtime_seconds':r['seconds'],'pandas_imported':False,
            'official_submission_requested':False,'public_lb_score':None,'gold_probability':None,
            'validation_protocol':r['scope'],'notes':json.dumps({**v,'mrr_not_measured':True,'production_promoted':False,'shared_batch_runtime':True})})
    doc=ROOT/'docs/FORUM_ABLATIONS_2026-11-18.rst';text=doc.read_text().split('\nMeasured generation coverage (v1)\n')[0]
    lines=['','Measured generation coverage (v1)','--------------------------------','',
        f"64 reused development identities; baseline top25 coverage {r['baseline_top25_coverage']:.6f}. Runtime {r['seconds']:.3f}s.",
        'This is candidate generation, not ranked MRR or official accuracy.','']
    for name,v in r['settings'].items():lines.append(f"* {name}: newly recovered targets {v['new_targets_recovered']}; absent from old full panel {v['new_targets_absent_from_full_panel']}; union coverage {v['union_coverage']:.6f}; median extra candidates {v['median_extra_candidates']:.1f}.")
    doc.write_text(text+'\n'.join(lines)+'\n')


jobs=[('casmi26-forum-shortlist-fast-ablation','forum_shortlist_v2','forum_ablation_report.json'),
      ('casmi26-forum-parent-generation','forum_generation_v1','generation_report.json')]
for index,(slug,name,filename) in enumerate(jobs):
    folder=OUT/name;folder.mkdir(exist_ok=True);notebook=BASE/'kaggle'/slug/'notebook.ipynb'
    if index==1 and not (folder/'push_receipt.json').exists():
        # Do not repeat an ambiguous or previously launched mutation.
        if (folder/'push_intent.json').exists():
            raise SystemExit('A prior push intent needs reconciliation; no repeated mutation.')
        (folder/'push_intent.json').write_text(json.dumps({'utc':now(),'slug':slug,'notebook_sha256':sha(notebook)},indent=2))
        result=api.kernels_push(str(notebook.parent),timeout=3600)
        (folder/'push_receipt.json').write_text(json.dumps({'utc':now(),'result':str(result),'notebook_sha256':sha(notebook)},indent=2))
        if getattr(result,'error',None):raise SystemExit('Remote push rejected; receipt preserved.')
    started=time.monotonic()
    while True:
        status=read(api.kernels_status,'develuse/'+slug);state=getattr(status.status,'name',str(status.status));receipt={'utc':now(),'slug':slug,'status':state}
        (folder/'status.json').write_text(json.dumps(receipt,indent=2));print(json.dumps(receipt),flush=True)
        if state=='COMPLETE':
            r=collect(slug,folder,filename)
            if index==0:track_shortlist(r,notebook,folder)
            else:track_generation(r,notebook)
            publish();break
        if state in ('ERROR','CANCELLED','CANCELED'):
            (folder/'failure.log').write_text(str(read(api.kernels_logs,'develuse/'+slug+'/1'))[-250000:])
            record({**source(notebook),'version':'2026-11-18.forum.'+name+'.failed','status':'remote_failed','model':slug,
                'kernel_version':1,'kaggle_tested':True,'local_tested':False,'colab_tested':False,
                'official_submission_requested':False,'notes':'Failure preserved; later stages not launched. No automatic retry.'})
            publish();raise SystemExit('Remote research failed; inspect before retry.')
        if time.monotonic()-started>4200:raise SystemExit('Bounded watch ended; no new result inferred.')
        time.sleep(30)
print('Both research stages completed and published; no official submission or model promotion.',flush=True)
