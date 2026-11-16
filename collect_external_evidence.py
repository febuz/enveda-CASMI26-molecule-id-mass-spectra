"""Monitor remaining remote jobs and collect only small reproducibility reports."""
from pathlib import Path
import subprocess,time,json
ROOT=Path(__file__).parent
JOBS=[('develuse/casmi26-independent-full-spectra-library',1,'external_full_library',
 r'^independent_full_library/(benchmark_report\.json|frozen_benchmark_plan\.json)$'),
 ('develuse/casmi26-external-frozen-evaluation',2,'external_evaluation/v2',
 r'^external_evaluation/(external_evaluation\.json|per_molecule\.csv)$')]

def call(args):
 p=subprocess.run(['kaggle',*args],capture_output=True,text=True)
 if p.returncode:raise RuntimeError(p.stderr[-3000:] or p.stdout[-3000:])
 return p.stdout

def main():
 done=set();last={}
 while len(done)<len(JOBS):
  for kernel,version,folder,pattern in JOBS:
   if kernel in done:continue
   status=call(['kernels','status',kernel]).strip()
   if last.get(kernel)!=status:print(json.dumps({'kernel':kernel,'status':status}),flush=True);last[kernel]=status
   if any(x in status.upper() for x in ['ERROR','CANCEL']):
    call(['kernels','output',kernel+'/'+str(version),'-p',str(ROOT/'reports'/folder),'--file-pattern',pattern,'-q'])
    raise RuntimeError('Remote job did not pass: '+kernel)
   if 'COMPLETE' in status.upper():
    call(['kernels','output',kernel+'/'+str(version),'-p',str(ROOT/'reports'/folder),'--file-pattern',pattern,'-q'])
    done.add(kernel);print(json.dumps({'kernel':kernel,'evidence_collected':True}),flush=True)
  if len(done)<len(JOBS):time.sleep(30)
 print('All remaining external evidence collected.',flush=True)

if __name__=='__main__':main()
