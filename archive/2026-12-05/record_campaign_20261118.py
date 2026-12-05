"""Record only small verified receipts; never open sealed confirmation metrics."""
from pathlib import Path
import hashlib,json,subprocess
from tracking import record
ROOT=Path(__file__).parent;REPORTS=ROOT/'reports/progress_20261118';BASE=ROOT/'experiments/campaign_20261117'


def code(path):
    data=path.read_bytes();result={'code_sha256':hashlib.sha256(data).hexdigest(),'git_commit':None}
    shown=subprocess.run(['git','show','HEAD:'+str(path.relative_to(ROOT))],cwd=ROOT,capture_output=True)
    if shown.returncode==0 and shown.stdout==data:
        result['git_commit']=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
    return result


def receipt(folder,name):
    root=REPORTS/folder
    paths=list(root.rglob(name)) if root.exists() else []
    return json.loads(paths[0].read_text()) if len(paths)==1 else None


shared={'kaggle_tested':True,'local_tested':False,'colab_tested':False,'public_lb_score':None,
    'public_lb_rank':None,'private_lb_score':None,'official_submission_requested':False,'gold_probability':None}
for folder,version,role in [('mist_confirmation_inputs_v1','2026-11-18.mist.confirmation_inputs.v1','confirmation'),
                            ('mist_stress_inputs_v1','2026-11-18.mist.stress_inputs.v1','stress')]:
    r=receipt(folder,'mist_ranking_preparation_report.json')
    if r:
        source=BASE/f'kaggle/casmi26-mist-{role}-inputs/notebook.ipynb'
        record({**shared,**code(source),'version':version,'status':r['status'],'kernel_version':1,
            'model':'MIST candidate-derived raw-input preparation','kaggle_runtime_seconds':r['seconds'],
            'pandas_imported':r['pandas_imported'],'validation_protocol':'Label-blind input preparation; no accuracy/confirmation score read',
            'notes':json.dumps(r['roles'])})
r=receipt('stage_profile_v1','stage_profile.json')
if r:
    record({**shared,**code(BASE/'profile_ranking_cost.py'),'version':'2026-11-18.ranking.stage_profile.v1','status':r['status'],
        'kernel_version':1,'model':'Frozen ranking stage timing,256 hashed candidate samples','pandas_imported':False,
        'validation_protocol':'Four fixed query windows, up to64 candidates each, labels unopened',
        'notes':'Canonical identity consumed98.10% of measured stage time in these samples. No full-pipeline speedup or model gain claimed.'})
r=receipt('vision_t4_v1','vision_probe_report.json')
if r:
    record({**shared,**code(BASE/'vision_free_generation_v1_sources/vision_spectrum_probe.py'),
        'version':'2026-11-18.vision.qwen3vl.free_generation.v1','status':'functional_pass_invalid_output_contract',
        'kernel_version':1,'model':'Official Qwen3-VL-2B-Instruct FP16','kaggle_runtime_seconds':r['seconds'],
        'pandas_imported':r['pandas_imported'],'validation_protocol':'12 reused development identities, text vs image; no fresh/hidden test',
        'notes':'Tesla T4, peak5,007,578,624B. Valid JSON orders text0/12 and vision1/12. Fallback MRR0.088889 is not evidence of a useful vision ranker. Direct candidate-token likelihood replaces this output contract in v2.'})
r=receipt('vision_t4_v2','vision_probe_report.json')
if r:
    record({**shared,**code(BASE/'vision_label_likelihood_v2_sources/vision_spectrum_probe.py'),'version':'2026-11-18.vision.qwen3vl.label_likelihood.v2',
        'status':r['status'],'kernel_version':2,'model':'Qwen3-VL-2B-Instruct, candidate-letter likelihood,2 display permutations',
        'kaggle_runtime_seconds':r.get('seconds'),'pandas_imported':r.get('pandas_imported'),
        'cv_dev_mrr25':r.get('metrics',{}).get('vision',{}).get('mrr25'),
        'validation_protocol':'32 reused development identities; paired text+image vs text; exploratory only',
        'mrr_absolute_delta':r.get('vision_minus_text_mrr'),'mrr_delta_ci95':r.get('paired_identity_delta_ci95'),
        'notes':'No independent accuracy or official score; no automatic promotion. Both modes receive20 numeric peaks; plot contains64 peaks, so any gain can include added peak information.'})
r=receipt('vision_t4_4b_v1','vision_probe_report.json')
if r:
    record({**shared,**code(BASE/'kaggle/casmi26-qwen3-vl-4b-vision-t4/notebook.ipynb'),
        'version':'2026-11-18.vision.qwen3vl4b.label_likelihood.v1','status':r['status'],'kernel_version':1,
        'model':'Qwen3-VL-4B-Instruct, candidate-letter likelihood,2 display permutations',
        'kaggle_runtime_seconds':r.get('seconds'),'pandas_imported':r.get('pandas_imported'),
        'cv_dev_mrr25':r.get('metrics',{}).get('vision',{}).get('mrr25'),
        'validation_protocol':'Same32 reused development identities and prompts as2B; exploratory only',
        'mrr_absolute_delta':r.get('vision_minus_text_mrr'),'mrr_delta_ci95':r.get('paired_identity_delta_ci95'),
        'notes':'No independent accuracy/official score or automatic promotion; image has up to64 peaks vs20 numeric peaks in text.'})
print('Verified November18 receipts recorded; sealed confirmation not opened.')
