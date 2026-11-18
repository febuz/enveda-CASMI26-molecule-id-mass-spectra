"""Record remote research runs without opening any fresh confirmation labels."""
from pathlib import Path
import hashlib,json,subprocess
from tracking import record
ROOT=Path(__file__).parent;BASE=ROOT/'experiments/campaign_20261118'
REPORTS=ROOT/'reports/progress_20261118'


def source(path):
    raw=path.read_bytes();row={'code_sha256':hashlib.sha256(raw).hexdigest(),'git_commit':None}
    shown=subprocess.run(['git','show','HEAD:'+str(path.relative_to(ROOT))],cwd=ROOT,capture_output=True)
    if shown.returncode==0 and shown.stdout==raw:
        row['git_commit']=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
    return row


common={'public_lb_score':None,'public_lb_rank':None,'private_lb_score':None,
    'kaggle_tested':True,'colab_tested':False,'local_tested':False,'gold_probability':None,
    'official_submission_requested':False,'cv_dev_mrr25':None,'cv_holdout_mrr25':None,
    'validation_protocol':'128 reused public known-library identities; same-compound reference intentionally present; exact accession/peak-array excluded. Not independent/official.'}
for number in [1,2,3]:
    folder=REPORTS/f'entropy_fidelity_v{number}'
    if not folder.exists():continue
    code=BASE/(f'entropy_v{number}_sources/notebook.ipynb' if number<3 else 'kaggle/casmi26-entropy-fidelity-comparison/notebook.ipynb')
    report_paths=list(folder.rglob('entropy_probe_report.json'))
    status=json.loads((folder/'status.json').read_text()).get('status') if (folder/'status.json').exists() else 'UNKNOWN'
    if report_paths:
        assert len(report_paths)==1
        report=json.loads(report_paths[0].read_text());assert report['baseline_parity'] and not report['hidden_or_fresh_confirmation_accessed']
        record({**common,**source(code),'version':f'2026-11-18.entropy_fidelity.v{number}',
            'status':report['status'],'kernel_version':number,'model':'cosine/fidelity/entropy controlled score experiment',
            'kaggle_runtime_seconds':report['seconds'],'pandas_imported':report['pandas_imported'],
            'notes':'All score variants retained in separate version rows. Exact cosine parity and fidelity rank identity verified; no production promotion.'})
        for name,metrics in report['metrics'].items():
            record({**common,**source(code),'version':f'2026-11-18.entropy_fidelity.v{number}.{name}',
                'status':report['status'],'kernel_version':number,'model':name,
                'known_library_mrr25':metrics['mrr25'],'known_library_top1':metrics['top1'],
                'known_library_molecules':report['identities'],'mrr_absolute_delta':metrics['mrr_delta_vs_cosine'],
                'mrr_delta_ci95':metrics['paired_identity_delta_ci95'],'kaggle_runtime_seconds':report['seconds'],
                'pandas_imported':report['pandas_imported'],
                'notes':json.dumps({'scope':report['scope'],'noise':metrics['noise'],'production_promoted':False,
                    'runtime_attribution':'Shared four-channel experiment; not separate per-method timings',
                    'full_library_mrr25_not_competition_mrr':True,'fidelity_ranks_identical':report['cosine_fidelity_rank_lists_identical_for_all_queries_and_noise']})})
    else:
        failed=(folder/'failure.log').exists()
        reason={1:'Offline ijson dependency missing; no spectra evaluated.',2:'New reader fixture caught decimal/exponent chunk boundary; no spectra evaluated.'}.get(number,'Remote report not yet collected; no score inferred.')
        record({**common,**source(code),'version':f'2026-11-18.entropy_fidelity.v{number}',
            'status':'remote_failed_before_data_evaluation' if failed else status.lower(),
            'kernel_version':number,'model':'cosine/fidelity/entropy controlled score experiment',
            'notes':reason+' No model fit, production promotion or official submission.'})
plan=BASE/'quantum_branch_plan.json'
record({**source(plan),'version':'2026-11-18.research.quantum_ion_features.predeclared.v1',
    'status':'research_plan_not_executed','model':'Ion-aware physical features; optional learned surrogate',
    'kaggle_tested':False,'local_tested':False,'colab_tested':False,'official_submission_requested':False,
    'validation_protocol':'Predeclared pilot and matched controls; no measured identification gain.',
    'notes':'Current MIST promotion chain remains independent; sealed fresh confirmation unopened by this work. No quantum hardware or advantage claim.'})
print('Quantum research and actual remote score experiments recorded; no fresh confirmation read.')
