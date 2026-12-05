"""Remote execution only: launch, check status or fetch small evidence files.

Install the Kaggle CLI on a control host, authenticate via its normal credential
store, and run from a clone. Never downloads model weights or raw datasets.
"""
from pathlib import Path
import argparse,subprocess
ROOT=Path(__file__).resolve().parent
SLUGS={'prepare':'casmi26-approved-model-preparation','functional':'casmi26-approved-model-offline-functional-test',
       'audit':'casmi26-fragment-ablation-and-audit'}

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=['launch','status','reports'])
 p.add_argument('job',choices=SLUGS);p.add_argument('--version',type=int)
 a=p.parse_args();slug=SLUGS[a.job];ref='develuse/'+slug
 if a.action=='launch':
  args=['kaggle','kernels','push','-p',str(ROOT/'kaggle'/slug),'--timeout','3600' if a.job=='prepare' else '32400']
 elif a.action=='status':args=['kaggle','kernels','status',ref]
 else:
  if a.version is None:p.error('--version is mandatory for evidence downloads')
  folder=ROOT/'reports'/'remote_runs'/slug/f'v{a.version}'
  args=['kaggle','kernels','output',f'{ref}/{a.version}','-p',str(folder),
        '--file-pattern',r'^(integration_report\.json|model_manifest\.json|fragment_ablation/(metrics\.json|frozen_plan\.json|frozen_selection\.json|preparation\.json|audit_per_molecule\.csv))$','-q']
 subprocess.run(args,check=True,cwd=ROOT)

if __name__=='__main__':main()
