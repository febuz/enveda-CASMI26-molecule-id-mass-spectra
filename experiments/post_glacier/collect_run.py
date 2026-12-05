"""Resume evidence collection for an already authorized Kaggle pilot.
Reads small remote evidence only. Never submits to the competition.
"""
import argparse
import datetime
import hashlib
import json
import subprocess
import time
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
import tracking


def command(args, timeout=90):
    result=subprocess.run(args,cwd=ROOT,capture_output=True,text=True,timeout=timeout)
    if result.returncode:
        raise RuntimeError(result.stdout+'\n'+result.stderr)
    return result.stdout


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--kernel',default='develuse/casmi26-post-glacier-five-pilots-cpu')
    parser.add_argument('--version',type=int,default=2)
    parser.add_argument('--wait-seconds',type=int,default=3600)
    parser.add_argument('--publish',action='store_true')
    args=parser.parse_args()
    source_sha=hashlib.sha256((ROOT/'experiments/post_glacier/pilot.py').read_bytes()).hexdigest()
    out=ROOT/'reports/post_glacier'/f'cpu_v{args.version}'
    out.mkdir(parents=True,exist_ok=True)
    cli=['uv','run','--no-project','--with','kaggle','--with','six','kaggle']
    deadline=time.monotonic()+args.wait_seconds
    while True:
        status=command(cli+['kernels','status',args.kernel])
        print(datetime.datetime.now(datetime.timezone.utc).isoformat(),status.strip(),flush=True)
        if 'KernelWorkerStatus.COMPLETE' in status or 'KernelWorkerStatus.ERROR' in status:
            break
        if time.monotonic()>deadline:
            raise TimeoutError('Remote run still pending; rerun this collector to resume')
        time.sleep(30)
    command(cli+['kernels','output',args.kernel,'-p',str(out),'--file-pattern',
                 'scorecard.json|.*report.json|.*failure.json|.*manifest.json|paired_rows.jsonl'],timeout=180)
    manifest=json.loads((out/'pilots/run_manifest.json').read_text())
    if manifest['code_sha256']!=source_sha:
        raise ValueError('Downloaded run does not match the current exact pilot source')
    data=json.loads((ROOT/'reports/post_glacier/data_manifest.json').read_text())
    assert manifest['data_sha256']==data['queries_sha256']
    completed=[]
    scores={}
    for variant in ('V37','V38','V39','V40','V41'):
        path=out/'pilots'/variant/'report.json'
        fields={'kernel_version':args.version,'whole_kernel_status':status.strip(),
                'gpu_tested':False,'official_submission_requested':False}
        if path.exists():
            report=json.loads(path.read_text())
            assert report['code_sha256']==source_sha
            assert report['rdkit']=='2026.03.3'
            assert report['device']=='cpu'
            completed.append(variant)
            scores[variant]=report['results']
            fields.update(status='cpu_prototype_completed_research_only',kaggle_tested=True,
                          cv_dev_mrr25=report['results']['R3DEV']['mrr25'],
                          cv_holdout_mrr25=report['results']['R3HOLD']['mrr25'],
                          kaggle_runtime_seconds=report['seconds'],code_sha256=source_sha,
                          git_commit='6a24c29',
                          notes='Exploratory reused R3 FPNet64 panel. No fresh confirmation, full V26e comparison or official score. Entire kernel status recorded separately.')
        else:
            fields.update(status='cpu_prototype_failed',kaggle_tested=False)
        tracking.record({'version':f'2026-12-01.{variant}.post-glacier.prototype.v{args.version}',**fields})
    scorecard=out/'scorecard.json'
    card=json.loads(scorecard.read_text()) if scorecard.exists() else {}
    result={'checked_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
            'kernel':args.kernel,'kernel_version':args.version,'whole_kernel_status':status.strip(),
            'completed_prototypes':completed,'source_sha256':source_sha,
            'paired_ablations':card.get('V40_paired_ablations',{}),
            'teacher_failure':json.loads((out/'teacher_failure.json').read_text()) if (out/'teacher_failure.json').exists() else None,
            'scores':scores,'official_submission':False,'release_status':'research_only',
            'gpu_tested':False,'colab_tested':False}
    target=out/'terminal_summary.json'
    target.write_text(json.dumps(result,indent=2))
    print(json.dumps(result),flush=True)
    if args.publish:
        # Do not commit any pre-existing staged user changes.
        assert not command(['git','diff','--cached','--name-only']).strip()
        assert command(['git','branch','--show-current']).strip()=='research/post-glacier-models'
        command(['git','add','VERSIONS.json','VERSIONS.csv'])
        command(['git','add','--sparse','-f',str(out.relative_to(ROOT))])
        print(command(['gitnexus','detect-changes','-r','casmi-post-glacier','--scope','staged']),flush=True)
        command(['git','commit','-m',f'Record exact Kaggle CPU v{args.version} pilot outcome'])
        command(['git','push','origin','research/post-glacier-models'],timeout=180)
        command(['gh','issue','comment','25','--repo','febuz/enveda-CASMI26-molecule-id-mass-spectra','--body-file',str(target)])
        command([str(Path.home()/'agentbus/agentbus'),'post','-p','casmi26','-f','codex','-t','result',
                 '-k','post-glacier-five-models-20261201','-m',
                 f'Issue #25 CPU v{args.version} terminal. {len(completed)}/5 prototypes completed. Whole kernel: {status.strip()}. Exact source/input hashes verified. Evidence pushed to research/post-glacier-models and issue25. Research only; no official submission; GPU/Colab untested. See reports/post_glacier/cpu_v{args.version}/terminal_summary.json.'])


if __name__=='__main__':
    main()
