"""Orchestrate remote GPU profiles; controller never imports Torch/CUDA."""
from pathlib import Path
import argparse,csv,json,os,signal,subprocess,sys,time

def main():
    p=argparse.ArgumentParser()
    for name in ['reference','checkpoint','out']:p.add_argument('--'+name,required=True,type=Path)
    p.add_argument('--budget-seconds',type=int,default=1200);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    started=time.monotonic();rows=[];stopped=[]
    hardware=subprocess.run(['nvidia-smi','--query-gpu=name,memory.total,driver_version','--format=csv,noheader'],capture_output=True,text=True)
    assert hardware.returncode==0 and hardware.stdout.strip(),'No actual NVIDIA GPU assigned'
    for precision in ['fp32','fp16','bf16']:
        for batch in [1,2,4,8,16,32,64,128]:
            if time.monotonic()-started>a.budget_seconds-30:stopped.append('walltime_budget');break
            folder=a.out/f'{precision}_batch_{batch}';folder.mkdir(exist_ok=True)
            cmd=[sys.executable,str(Path(__file__).parent/'gpu_stress_worker.py'),'--mode','profile',
                 '--reference',str(a.reference),'--checkpoint',str(a.checkpoint),'--out',str(folder),
                 '--batch',str(batch),'--precision',precision,'--repeats','5']
            proc=None
            try:
                with (folder/'worker.log').open('w') as log:
                    proc=subprocess.Popen(cmd,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
                    proc.wait(timeout=min(300,max(20,a.budget_seconds-(time.monotonic()-started))))
            except subprocess.TimeoutExpired:stopped.append(f'{precision}_{batch}_timeout')
            finally:
                if proc is not None:
                    try:os.killpg(proc.pid,signal.SIGTERM)
                    except ProcessLookupError:pass
                    try:proc.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        try:os.killpg(proc.pid,signal.SIGKILL)
                        except ProcessLookupError:pass
            f=folder/'gpu_profile.json'
            r=json.loads(f.read_text()) if f.exists() else {'status':'failed_without_receipt','batch_size':batch,'precision_requested':precision}
            rows.append(r)
            print(json.dumps({k:r.get(k) for k in ['precision_requested','batch_size','status','median_spectra_per_second','peak_allocated_bytes','min_cosine']}),flush=True)
            (a.out/'intermediate_profiles.json').write_text(json.dumps(rows,indent=2))
            if r['status'] in ['oom','memory_budget_exceeded','skipped','failed_without_receipt','error']:
                stopped.append(f'{precision}: larger batches stopped after '+r['status']);break
        if 'walltime_budget' in stopped:break
    valid=[r for r in rows if r['status']=='passed' and r['precision_requested']=='fp32']
    chosen=max(valid,key=lambda r:r['median_spectra_per_second']) if valid else None
    report={'status':'passed' if valid else 'failed','hardware':hardware.stdout.strip(),'profiles':rows,
            'reference':json.loads((a.reference/'reference_report.json').read_text()),
            'selected_fp32_profile':{k:chosen.get(k) for k in ['batch_size','median_spectra_per_second','peak_allocated_bytes']} if chosen else None,
            'stopped':stopped,'seconds':time.monotonic()-started,'gpu_executed':bool(rows),
            'accuracy_or_mrr_gain_claimed':False,'production_promoted':False,
            'notes':'Runtime and numeric checks only. Repeated spectra measure throughput, not extra independent data. Each child exits and releases its CUDA context.'}
    (a.out/'gpu_stress_report.json').write_text(json.dumps(report,indent=2))
    fields=['precision_requested','batch_size','status','median_spectra_per_second','peak_allocated_bytes','max_abs_error','min_cosine','nearest_neighbor_top1_agreement','retained_allocation_growth_bytes']
    with (a.out/'gpu_profiles.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore');w.writeheader();w.writerows(rows)
    print(json.dumps({k:v for k,v in report.items() if k not in ['profiles','reference']},indent=2),flush=True)

if __name__=='__main__':main()
