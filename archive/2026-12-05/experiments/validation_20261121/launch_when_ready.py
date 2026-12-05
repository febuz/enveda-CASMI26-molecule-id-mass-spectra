"""Bounded local control plane only: wait for remote prerequisites, launch T4 once."""
from pathlib import Path
import subprocess,json,time,re,fcntl,sys
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'reports/anti_overfit_20261121/strict_launch';OUT.mkdir(parents=True,exist_ok=True)
CLI=['uvx','--from','kaggle','--with','six','kaggle']

def call(args):
    p=subprocess.run(CLI+args,cwd=ROOT,capture_output=True,text=True,timeout=180)
    if p.returncode or 'Kernel push error:' in p.stdout:raise RuntimeError((p.stdout+p.stderr)[-1500:])
    return p.stdout

def main():
    with (OUT/'launch.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        receipt=OUT/'request.json'
        if receipt.exists():print('Launch already recorded; no duplicate.');return
        deadline=time.monotonic()+3*3600;previous=None
        while time.monotonic()<deadline:
            statuses={s:call(['kernels','status','develuse/'+s]) for s in ['casmi26-np-identity-manifest','casmi26-strict-scaffold-check']}
            if statuses!=previous:print(json.dumps(statuses),flush=True);previous=statuses
            if any(any(w in s.upper() for w in ['ERROR','FAILED','CANCEL']) for s in statuses.values()):raise RuntimeError('Remote prerequisite failed')
            if all('COMPLETE' in s.upper() for s in statuses.values()):break
            time.sleep(30)
        else:raise TimeoutError('Prerequisites not complete within three hours; no training launched')
        for slug,filename in [('casmi26-np-identity-manifest','identity_manifest_report.json'),('casmi26-strict-scaffold-check','strict_split_check.json')]:
            call(['kernels','output','develuse/'+slug,'-p',str(OUT/slug),'--file-pattern',filename+'$','-q'])
        checks=json.loads(next((OUT/'casmi26-strict-scaffold-check').rglob('strict_split_check.json')).read_text())
        assert checks['passed']==12 and all(checks['checks'].values())
        manifest=json.loads(next((OUT/'casmi26-np-identity-manifest').rglob('identity_manifest_report.json')).read_text())
        assert manifest['rdkit']=='2026.03.3' and manifest['manifest_sha256']
        assert any(r['split']=='CONFIRM_RESERVED' and r['len']>0 for r in manifest['counts'])
        # Record intent first: ambiguous API outcomes require inspection, not a blind retry.
        receipt.write_text(json.dumps({'status':'requesting','manifest_sha256':manifest['manifest_sha256'],'accuracy_claim':False},indent=2))
        result=call(['kernels','push','-p',str(ROOT/'experiments/validation_20261121/casmi26-strict-scaffold-fpnet'),'--accelerator','NvidiaTeslaT4','--timeout','12000'])
        match=re.search(r'Kernel version (\d+) successfully pushed',result)
        if not match:raise RuntimeError('No version receipt; inspect before retrying')
        receipt.write_text(json.dumps({'status':'submitted','kernel':'develuse/casmi26-strict-scaffold-fpnet','version':int(match[1]),'manifest_sha256':manifest['manifest_sha256'],'response':result,'accuracy_claim':False},indent=2))
        sys.path.insert(0,str(ROOT));from tracking import record
        record({'version':'2026-11-21.strict_scaffold_fpnet.v1','status':'submitted_kaggle_t4','kernel_version':int(match[1]),'validation_protocol':'Reserved metric identities and all shared scaffolds excluded. Inner scaffold validation only; no confirmation scores. Provisional historical ledger.','local_tested':False,'kaggle_tested':False,'notes':'Bounded 170-minute MLP/transformer training. Manifest input SHA verified. Not yet independently validated.'})
        print(result,flush=True)
if __name__=='__main__':main()
