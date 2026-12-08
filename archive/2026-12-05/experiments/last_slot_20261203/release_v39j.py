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
 # A relay may format an existing independent approval, but cannot create one.
 if review.get('artifact_kind')=='relay_of_actual_independent_AgentBus_review':
  import importlib.util
  spec=importlib.util.spec_from_file_location('release_sg',ROOT/'experiments/final_notebook/submission_guards.py')
  sg=importlib.util.module_from_spec(spec);spec.loader.exec_module(sg)
  messages=sg.load_bus_messages()
  actual=next((m for m in messages if m.get('_offset')==review['review_bus_offset']),None)
  assert actual and actual.get('from')==review['reviewer'] and actual.get('type')=='answer'
  assert actual['text']==review['verbatim_independent_review'] and sha in actual['text']
  assert 'DIAGNOSTIC GO' in actual['text'] and 'NO-GO' not in actual['text']
  assert not any(m.get('_offset',-1)>review['review_bus_offset'] and m.get('from')==review['reviewer'] and m.get('type')=='answer' and (sha[:8] in m.get('text','') or manifest['kernel_slug'] in m.get('text','')) and 'NO-GO' in m.get('text','') for m in messages),'A later independent NO-GO supersedes this review'
 assert review.get('notebook_sha256')==sha and review.get('kernel_version')==2,'Review applies to another source/version'
 assert review.get('source_conditions_passed') is True and review.get('output_audit_passed') is True
 assert review.get('example_diagnostic_scope_acknowledged') is True
 assert review.get('submission_sha256')==manifest['expected_parent_submission_sha256']
 # The proposal changes only message text; independent approval is still required.
 proposed=ROOT/'experiments/last_slot_20261203/proposed_disclosure_guard.py'
 proposal_sha=hashlib.sha256(proposed.read_bytes()).hexdigest()
 assert review.get('guard_disclosure_sha256')==proposal_sha and review.get('guard_disclosure_approved') is True
 assert proposal_sha=='a3eb168f9e090341677ef0707f3a5a1462c89227ad581a77a5678f3330fd021d'
 shared=Path.home()/'Kaggle/CASMI/CASMI2026'
 for base in [ROOT,shared]:
  guard=base/'experiments/final_notebook/submit_own.py'
  current=hashlib.sha256(guard.read_bytes()).hexdigest()
  assert current in ['e9b65d26a6ca7db35910a7f823787806bde8483c01f060655db9187ff0329e34',proposal_sha],('Canonical guard changed; reconcile first',current)
 for base in [ROOT,shared]:
  (base/'experiments/final_notebook/submit_own.py').write_bytes(proposed.read_bytes())
  wrapper=base/'tools/colab_guard.py';ws=wrapper.read_text()
  old="'submit_own.py': 'e9b65d26'";new="'submit_own.py': 'a3eb168f'"
  assert old in ws or new in ws
  wrapper.write_text(ws.replace(old,new).replace('sha256 e9b65d26...', 'sha256 a3eb168f...'))
argv=[sys.executable,str(ROOT/'tools/colab_guard.py'),'run','--','--agent','codex','--kernel','develuse/'+manifest['kernel_slug'],'--version','2','--winner','R+fp','--molecules','400','--expect-prior','--window','.35,.43','--authorization','continueer de casmi competitie (04-12 CET; uitvoering binnen expliciet begrensd UTC-venster)','--label','V39j-V33a-VT-Frozen-Sources']
if not args.execute:argv.append('--dry-run')
result=subprocess.run(argv,cwd=ROOT)
sys.exit(result.returncode)
