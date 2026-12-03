"""Fail-closed release through the owner-approved canonical Colab guard only."""
from pathlib import Path
import argparse,hashlib,json,subprocess,sys
ROOT=Path(__file__).resolve().parents[2]
DIR=ROOT/'experiments/last_slot_20261203/kaggle/casmi26-v39j-v33a-vt-frozen-sources'
p=argparse.ArgumentParser();p.add_argument('--review',type=Path);p.add_argument('--execute',action='store_true');args=p.parse_args()
manifest=json.loads((DIR/'build_manifest.json').read_text());sha=hashlib.sha256((DIR/'notebook.ipynb').read_bytes()).hexdigest();assert sha==manifest['generated_notebook_sha256']
# A missing or conditional independent model review cannot be converted into a live GO.
if args.execute:
 assert args.review and args.review.is_file(),'Exact independent model GO is required before live release'
 review=json.loads(args.review.read_text());assert review.get('verdict')=='GO','Independent model review is not GO'
 assert review.get('reviewer') not in [None,'','codex',manifest['builder']],'Builder cannot review its own candidate'
 assert review.get('reviewer_agent_id'),'Independent review agent evidence is required'
 assert review.get('notebook_sha256')==sha and review.get('kernel_version')==1,'Review applies to another source/version'
 assert review.get('source_conditions_passed') is True and review.get('output_audit_passed') is True
 assert review.get('diagnostic_information_gate_passed') is True
 assert review.get('submission_sha256')==manifest['expected_parent_submission_sha256']
argv=[sys.executable,str(ROOT/'tools/colab_guard.py'),'run','--','--agent','codex','--kernel','develuse/'+manifest['kernel_slug'],'--version','1','--winner','R+fp','--molecules','400','--expect-prior','--window','.35,.43','--authorization','Doe de eerste submissie voor de quantum competitie vandaag en ga dan verder met de open casmi submissie slots','--label','V39j-V33a-VT-Frozen-Sources']
if not args.execute:argv.append('--dry-run')
result=subprocess.run(argv,cwd=ROOT)
sys.exit(result.returncode)
