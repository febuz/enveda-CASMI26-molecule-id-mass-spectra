"""Bounded private Colab audit using SSH, never uploading credentials or laptop data."""
import datetime,json,subprocess,time,os
from pathlib import Path

root=Path(__file__).resolve().parent
out=root.parents[1]/'reports/decision_layer_20261201';out.mkdir(parents=True,exist_ok=True)
state=Path.home()/'.casmi26_private/decision_20261201';state.mkdir(parents=True,exist_ok=True)
cli=[str(Path.home()/'.local/bin/colab'),'--auth=oauth2','--config',str(state/'sessions.json')]
gpu=os.environ.get('CASMI_DECISION_GPU','L4');assert gpu in ['L4','T4']
session='codex-decision-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%d-%H%M%S')
start=time.monotonic();receipt={'session':session,'max_wall_seconds':1200,'status':'starting','requested_gpu':gpu,'start_utc':datetime.datetime.now(datetime.timezone.utc).isoformat()}


def colab_command(*args,timeout=180):
    left=1200-(time.monotonic()-start);assert left>0,'Audit time budget exhausted'
    r=subprocess.run(cli+list(args),capture_output=True,text=True,timeout=min(timeout,left))
    assert r.returncode==0,(args[0],r.stdout[-700:],r.stderr[-700:])
    return r.stdout


try:
    receipt['usage_before']=colab_command('usage')
    print(colab_command('new','-s',session,'--gpu',gpu,timeout=300),flush=True)
    receipt['status']='allocated';(out/'allocation.json').write_text(json.dumps(receipt,indent=2)+'\n')
    for name in ['decision_layer.py','colab_audit.py']:
        colab_command('upload','-s',session,str(root/name),'/content/'+name)
    remote='/mnt/pmem1/casmi26/research_ext/decision_20261201'
    paths=[(remote+'/catnet_input.npz','catnet_input.npz'),(remote+'/catnet_definition.py','catnet_definition.py'),
           ('/mnt/pmem1/casmi26/mac_mirror/CASMI2026/reports/catnet_v1_20261124/out/catnet_v1.pt','catnet_v1.pt')]
    for source,name in paths:
        sender=subprocess.Popen(['ssh','node2','cat',source],stdout=subprocess.PIPE)
        try:
            writer="import sys;from pathlib import Path;Path('/content/"+name+"').write_bytes(sys.stdin.buffer.read())"
            result=subprocess.run(cli+['ssh','-s',session,'--','python3','-c',writer],stdin=sender.stdout,capture_output=True,timeout=180)
            sender.stdout.close();assert sender.wait(timeout=20)==0 and result.returncode==0,'Remote stream failed'
        finally:
            if sender.poll() is None:sender.terminate()
    log=colab_command('ssh','-s',session,'--','python3','-u','/content/colab_audit.py',timeout=300)
    (out/'colab_exec.log').write_text(log);print(log[-3000:],flush=True)
    for name in ['decision_audit_report.json','decision_policy.json']:
        colab_command('download','-s',session,'/content/'+name,str(out/name))
    receipt['status']='completed'
except Exception as error:
    receipt['status']='failed';receipt['error']=str(error)[-1500:];raise
finally:
    try:
        stop=subprocess.run(cli+['stop','-s',session],capture_output=True,text=True,timeout=120)
        receipt['stop_returncode']=stop.returncode;receipt['stop_output']=(stop.stdout+stop.stderr)[-600:]
    except Exception as error:receipt['stop_error']=type(error).__name__
    receipt['seconds']=time.monotonic()-start;receipt['end_utc']=datetime.datetime.now(datetime.timezone.utc).isoformat()
    (out/'allocation.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt,indent=2),flush=True)
