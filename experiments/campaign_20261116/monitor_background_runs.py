"""Fetch small Kaggle evidence only. No training, large data download or submission."""
from pathlib import Path
import json,sys
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from tracking import record
from kaggle.api.kaggle_api_extended import KaggleApi
JOBS=[
 ('casmi26-dreams-device-repair-gpu-smoke','2026-11-16.dreams.gpu.smoke.v1',1,r'(^|/)gpu_profile.json$'),
 ('casmi26-dreams-device-repair-gpu-smoke','2026-11-16.dreams.gpu.smoke.v2',2,r'(^|/)gpu_profile.json$'),
 ('casmi26-quantum-chemistry-feasibility','2026-11-16.quantum.feasibility.v2',2,r'(^|/)(quantum_probe_report.json|quantum_descriptor_samples.csv)$'),
 ('casmi26-physics-spectrum-transformer','2026-11-16.transformer.preregistered.v1',1,r'(^|/)(transformer_report.json|preregistered_plan.json|split_manifest.json|frozen_selection.json|training_history.json|confirmation_per_identity.csv)$'),
 ('casmi26-public-library-retrieval-robustness','2026-11-16.public.library.robustness.v1',1,r'(^|/)(public_library_report.json|preregistered_plan.json|known_library_per_identity.csv)$'),
 ('casmi26-transformer-checkpoint-recovery','2026-11-16.transformer.receipt.recovery.v2',2,r'(^|/)recovered_transformer_report.json$')]
def main():
    api=KaggleApi();api.authenticate();base=ROOT/'reports/campaign_20261116';base.mkdir(exist_ok=True);states=[]
    for slug,version,number,pattern in JOBS:
        ref='develuse/'+slug+'/'+str(number)
        response=api.kernels_status(ref)
        status=response.get('status') if isinstance(response,dict) else getattr(response,'status','unknown')
        status=str(getattr(status,'name',status)).rsplit('.',1)[-1]
        row={'kernel':'develuse/'+slug,'kernel_version':number,'version':version,'kaggle_state':status};print(json.dumps(row),flush=True)
        folder=base/slug
        if 'dreams-device-repair' in slug and number>1:folder=folder/('v'+str(number))
        folder.mkdir(parents=True,exist_ok=True)
        if status=='COMPLETE':
            api.kernels_output(ref,path=str(folder),file_pattern=pattern,quiet=True)
            reports=[]
            for p in folder.rglob('*.json'):
                if p.name.endswith('_report.json') or p.name=='gpu_profile.json':reports.append((p,json.loads(p.read_text())))
            passed=bool(reports) and all(r.get('status','').startswith('passed') for _,r in reports)
            row['verified_report_status']='passed' if passed else 'missing_or_failed_receipt'
            receipt_status=reports[0][1]['status'] if passed and len(reports)==1 else 'passed_gpu_numeric_only' if passed else row['verified_report_status']
            update={'version':version,'status':receipt_status,'kaggle_tested':passed,
                'receipts':[str(p.relative_to(ROOT)) for p,_ in reports],'colab_tested':False}
            for p,r in reports:
                if 'seconds' in r:update['kaggle_runtime_seconds']=r['seconds']
                if 'selected_only_on_development' in r:
                    selected=r['selected_only_on_development'];m=r['variants'][selected]
                    update.update(cv_holdout_mrr25=m['mrr25'],holdout_molecules=m['molecules'],top1=m['top1'],
                        top5=m['top5'],top25=m['top25'],candidate_recall=r['candidate_recall'],selected_variant=selected,
                        confirmation_scope=r['scope'],notes='Architecture selected on development only. Read paired intervals and stress results before claiming gain; no promotion.')
                if 'known_library_mrr25' in r:
                    update.update(known_library_mrr25=r['known_library_mrr25'],
                        known_library_validation_identities=r['known_library_validation_identities'],
                        notes='Known-library cross-record validation, not novel-structure accuracy. Hidden competition labels never read.')
            record(update)
        elif status=='ERROR':
            raw=api.kernels_logs(ref);(folder/'failure_log.json').write_text(raw)
            try:decoded=''.join(e.get('data','') for e in json.loads(raw))
            except (ValueError,TypeError):decoded=raw
            (folder/'failure_decoded.log').write_text(decoded)
            errors=list(dict.fromkeys(line for line in decoded.splitlines() if any(t in line for t in ['Error:','Exception:','AssertionError','SyntaxError'])))
            row['errors']=errors[-5:];print('\n'.join(row['errors']),flush=True)
            record({'version':version,'status':'failed','kaggle_tested':False,'error_summary':row['errors'],
                'failure_log':str((folder/'failure_decoded.log').relative_to(ROOT))})
        else:record({'version':version,'status':status.casefold()})
        states.append(row)
    (base/'latest_status.json').write_text(json.dumps(states,indent=2))
if __name__=='__main__':main()
