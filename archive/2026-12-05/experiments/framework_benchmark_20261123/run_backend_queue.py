"""Durable bounded CPU diagnostic queue. Does not shadow Python's queue module."""
from pathlib import Path
import datetime,fcntl,hashlib,json,re,subprocess,sys,time
from kaggle.api.kaggle_api_extended import KaggleApi
ROOT=Path(__file__).resolve().parents[2];BASE=Path(__file__).parent
OUT=ROOT/'reports/framework_benchmark_20261123';OUT.mkdir(exist_ok=True)
api=KaggleApi();api.authenticate()
plan_path=OUT/'queue_plan.json'
if plan_path.exists():plan=json.loads(plan_path.read_text())
else:
    plan={'deadline_utc':(datetime.datetime.now(datetime.timezone.utc)+datetime.timedelta(hours=3)).isoformat(),
          'jobs':[]}
    for b in ['spark','synapse','sparkling']:
        folder=BASE/'kaggle'/('casmi26-backend-'+b+'-23nov')
        plan['jobs'].append({'backend':b,'kernel':'develuse/'+folder.name,'folder':str(folder),
                             'notebook_sha256':hashlib.sha256((folder/'notebook.ipynb').read_bytes()).hexdigest()})
    plan_path.write_text(json.dumps(plan,indent=2))


def status(kernel):
    try:return str(api.kernels_status(kernel).status).split('.')[-1]
    except Exception as exc:
        if getattr(getattr(exc,'response',None),'status_code',None)==404:return 'NOT_CREATED'
        raise


with (OUT/'queue.lock').open('a+') as lock:
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    while datetime.datetime.now(datetime.timezone.utc)<datetime.datetime.fromisoformat(plan['deadline_utc']):
        rows=[]
        for job in plan['jobs']:
            name=job['backend'];s=status(job['kernel']);row={**job,'status':s};rows.append(row)
            if s in ['COMPLETE','ERROR','CANCELLED']:
                target=OUT/(name+'_output');target.mkdir(exist_ok=True)
                if not (target/'_retrieved.json').exists():
                    api.kernels_output(job['kernel'],path=str(target),file_pattern=r'backend_report\.json$',quiet=True,page_size=100)
                    (target/'_retrieved.json').write_text(json.dumps({'status':s,'utc':datetime.datetime.now(datetime.timezone.utc).isoformat()}))
                continue
            # One own experiment active at a time; do not crowd out competition reruns.
            if s in ['RUNNING','QUEUED']:break
            folder=Path(job['folder'])
            assert hashlib.sha256((folder/'notebook.ipynb').read_bytes()).hexdigest()==job['notebook_sha256'],'Queued code changed'
            marker=OUT/(name+'_push_attempt.json')
            if marker.exists():row['status']='ambiguous_push_requires_reconciliation';break
            marker.write_text(json.dumps({'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),**job},indent=2))
            result=subprocess.run([sys.executable,'-m','kaggle','kernels','push','-p',str(folder)],cwd=ROOT,capture_output=True,text=True)
            output=result.stdout+'\n'+result.stderr
            (OUT/(name+'_push_log.txt')).write_text(output)
            if 'Maximum batch CPU session count' in output:
                marker.unlink();row['status']='waiting_for_CPU_capacity'
            elif re.search(r'Kernel version \d+ successfully pushed',output):
                row['status']='push_accepted'
            else:
                row['status']='ambiguous_push_requires_reconciliation'
            break
        record={'checked_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'jobs':rows,
                'remaining':[j['backend'] for j in plan['jobs'][len(rows):]],'competition_submissions_requested':False}
        (OUT/'queue_status.json').write_text(json.dumps(record,indent=2));print(json.dumps(record),flush=True)
        if len(rows)==len(plan['jobs']) and all(r['status'] in ['COMPLETE','ERROR','CANCELLED'] for r in rows):break
        if any(r['status']=='ambiguous_push_requires_reconciliation' for r in rows):break
        time.sleep(60)
