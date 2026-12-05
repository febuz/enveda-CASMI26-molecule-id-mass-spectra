"""Submit the verified neural notebook once; never infer a missing score field."""
from pathlib import Path
import argparse,datetime,json,re,subprocess
from kaggle.api.kaggle_api_extended import KaggleApi
from tracking import record

ROOT=Path(__file__).parent
COMP='enveda-CASMI26-molecule-id-mass-spectra'
KERNEL='develuse/casmi26-mist-synapse-submission'


def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()


def main():
    p=argparse.ArgumentParser();p.add_argument('--version',type=int,required=True)
    p.add_argument('--kernel',choices=[KERNEL,'develuse/casmi26-mist-synapse-cpu-submission'],default=KERNEL);a=p.parse_args()
    kernel=a.kernel
    suffix='neural_cpu' if 'cpu-submission' in kernel else 'neural'
    out=ROOT/f'reports/official_submission/{suffix}_v{a.version}';out.mkdir(parents=True,exist_ok=True)
    receipt_path=out/'request_receipt.json'
    api=KaggleApi();api.authenticate()
    if receipt_path.exists():
        print('An exact request receipt already exists; no duplicate submitted.',flush=True)
        print(receipt_path.read_text(),flush=True);return
    state=api.kernels_status(kernel+'/'+str(a.version))
    assert getattr(state.status,'name',str(state.status)).upper()=='COMPLETE','Notebook must finish before submission'
    api.kernels_output(kernel+'/'+str(a.version),path=str(out/'execution'),
        file_pattern=r'(^|/)(submission_audit|source_manifest|competition_(gpu|model)_report)\.json$',quiet=True)
    audit=json.loads(next((out/'execution').rglob('submission_audit.json')).read_text())
    assert audit['status']=='passed' and all(audit[c] for c in ['all_ids_once','all_smiles_valid','metric_unique_candidates'])
    assert audit['fallback_molecules']==0 and not audit['degraded']
    assert audit['molecules']>0 and audit['selected_model_molecules']==audit['molecules']
    assert audit['fit_calls']==0 and not audit['query_labels_read'] and not audit['internet_required'] and audit['seconds']<32400
    args=['kaggle','competitions','submit',COMP,'-k',kernel,'-v',str(a.version),'-f','submission.csv',
        '-m','Frozen chemistry + MIST MSG + SynapseML ensemble. Identity-grouped development; separate fresh/noise confirmation. Offline actual-input execution and metric-unique CSV checks passed; transformer separately checked on T4.']
    # Preserve an intent record too: inspect submissions before manually retrying
    # a transport failure that might occur after server acceptance.
    intent=out/'request_intent.json'
    assert not intent.exists(),'Prior request intent exists without receipt; inspect server submissions before retry'
    intent.write_text(json.dumps({'utc':now(),'kernel':kernel,'version':a.version,'submission_sha256':audit['submission_sha256']},indent=2))
    result=subprocess.run(args,capture_output=True,text=True)
    receipt={'requested_utc':now(),'competition':COMP,'kernel':kernel,'kernel_version':a.version,
        'returncode':result.returncode,'stdout':result.stdout,'stderr':result.stderr,'submission_sha256':audit['submission_sha256'],
        'official_score':None,'score_status':'Not inferred from fields absent in current ApiSubmission schema','award_claim':False}
    match=re.search(r'Submission ref:\s*(\d+)',result.stdout)
    if match:receipt['submission_ref']=int(match[1])
    receipt_path.write_text(json.dumps(receipt,indent=2));print(json.dumps(receipt),flush=True)
    if result.returncode:raise RuntimeError('Official submission request failed; inspect recorded intent/receipt before retry')
    record({'version':'2026-11-18.official.'+suffix+'.v'+str(a.version),'status':'official_request_accepted',
        'kernel_version':a.version,'model':'Frozen MIST MSG and Synapse ensemble','kaggle_tested':True,'local_tested':False,'colab_tested':False,
        'kaggle_runtime_seconds':audit['seconds'],'official_submission_requested':True,'official_submission_ref':receipt.get('submission_ref'),
        'public_lb_score':None,'private_lb_score':None,'gold_probability':None,
        'validation_protocol':'Frozen development selection, fresh/noise confirmation, generic offline actual-input execution',
        'notes':'Submission request accepted. Official scoring/rank are not inferred from unavailable ApiSubmission score fields.'})


if __name__=='__main__':main()
