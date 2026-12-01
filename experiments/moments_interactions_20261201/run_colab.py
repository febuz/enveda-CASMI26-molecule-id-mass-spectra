"""Own bounded Colab runtime; stream private data without a laptop copy; always stop."""
import argparse,datetime,json,subprocess,time
from pathlib import Path


def run():
    ap=argparse.ArgumentParser();ap.add_argument('--gpu',default='L4',choices=['L4','T4']);args=ap.parse_args()
    root=Path(__file__).resolve().parent
    state=Path.home()/'.casmi26_private/moments_20261201';state.mkdir(parents=True,exist_ok=True)
    session='codex-moments-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%d-%H%M%S')
    cli=[str(Path.home()/'.local/bin/colab'),'--auth=oauth2','--config',str(state/'sessions.json')]
    started=time.monotonic();receipt={'session':session,'requested_gpu':args.gpu,'start_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'max_wall_seconds':1800,'status':'starting'}
    out=root.parents[1]/'reports/moments_interactions_20261201';out.mkdir(parents=True,exist_ok=True)
    def call(arguments,limit=180):
        remaining=1800-(time.monotonic()-started)
        assert remaining>0,'30min wall budget exhausted'
        r=subprocess.run(cli+arguments,capture_output=True,text=True,timeout=min(limit,remaining))
        assert r.returncode==0,(arguments[0],r.stdout[-700:],r.stderr[-700:])
        return r.stdout
    try:
        receipt['usage_before']=call(['usage']);receipt['identity']=call(['whoami'])
        (out/'allocation.json').write_text(json.dumps(receipt,indent=2)+'\n')
        print(call(['new','-s',session,'--gpu',args.gpu],limit=300),flush=True)
        receipt['status']='allocated';(out/'allocation.json').write_text(json.dumps(receipt,indent=2)+'\n')
        for name in ['features.py','gpu_screen.py']:
            call(['upload','-s',session,str(root/name),'/content/'+name])
        # Never log or store the stream. Both endpoints are authenticated SSH, no copied tokens.
        sender=subprocess.Popen(['ssh','node2','cat','/mnt/pmem1/casmi26/research_ext/moments_20261201/screen.npz'],stdout=subprocess.PIPE)
        try:
            writer="import sys;from pathlib import Path;Path('/content/screen.npz').write_bytes(sys.stdin.buffer.read())"
            receiver=subprocess.run(cli+['ssh','-s',session,'--','python3','-c',writer],stdin=sender.stdout,capture_output=True,timeout=min(240,1800-(time.monotonic()-started)))
            sender.stdout.close();assert sender.wait(timeout=20)==0
            assert receiver.returncode==0,receiver.stderr.decode(errors='replace')[-700:]
        finally:
            if sender.poll() is None:sender.terminate()
        receipt['data_transport']='node2 SSH -> pipe -> Colab SSH; no local dataset copy or credential transfer'
        # Execute as a normal script. Hardware and input hashes are in its real output receipt.
        log=call(['exec','-s',session,'-f',str(root/'gpu_screen.py'),'--timeout','120'],limit=1000)
        (out/'colab_exec.log').write_text(log);print(log[-3000:],flush=True)
        for name in ['screen_report.json','screen_model.json']:
            call(['download','-s',session,'/content/'+name,str(out/name)])
        receipt['status']='completed'
    except Exception as exc:
        receipt['status']='failed';receipt['error']=str(exc)[-1800:];raise
    finally:
        try:
            stop=subprocess.run(cli+['stop','-s',session],capture_output=True,text=True,timeout=120)
            receipt['stop_returncode']=stop.returncode
            receipt['stop_output']=(stop.stdout+stop.stderr)[-600:]
        except Exception as exc: receipt['stop_error']=type(exc).__name__
        receipt['end_utc']=datetime.datetime.now(datetime.timezone.utc).isoformat()
        receipt['seconds']=time.monotonic()-started
        try:receipt['usage_after']=subprocess.run(cli+['usage'],capture_output=True,text=True,timeout=60).stdout
        except Exception as exc:receipt['usage_after_error']=type(exc).__name__
        (out/'allocation.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt,indent=2),flush=True)


if __name__=='__main__':run()
