"""One exact V39l release, only after actual independent GO and canonical checks."""
from pathlib import Path
import argparse,json,hashlib,subprocess,sys,importlib.util,re
ROOT=Path(__file__).resolve().parents[2];BASE=Path(__file__).resolve().parent
REPORT=ROOT/'reports/v39l_vt_only_20261204';FOLDER=BASE/'kaggle/casmi26-v39l-v33a-vt-only'
p=argparse.ArgumentParser();p.add_argument('--execute',action='store_true');args=p.parse_args()
manifest=json.loads((FOLDER/'build_manifest.json').read_text());sha=hashlib.sha256((FOLDER/'notebook.ipynb').read_bytes()).hexdigest();assert sha==manifest['generated_notebook_sha256']=='71f669f185b76d878c1445411e73ca404491b155ebfbda706e854af4e0f260cf'
live=Path.home()/'Kaggle/CASMI/CASMI2026/experiments/final_notebook'
for name,entry in json.loads((BASE/'canonical_guard_snapshot/PROVENANCE.json').read_text()).items():
 assert hashlib.sha256((live/name).read_bytes()).hexdigest()==entry['sha256'],('Canonical dependency changed; reconcile first',name)
if args.execute:
 spec=importlib.util.spec_from_file_location('sg',live/'submission_guards.py');sg=importlib.util.module_from_spec(spec);spec.loader.exec_module(sg);messages=sg.load_bus_messages()
 relevant=[m for m in messages if m.get('from') in ['gemini','claude'] and m.get('type')=='answer' and sha in m.get('text','')]
 assert relevant,'Actual independent exact-source review is required; no review is fabricated'
 review=relevant[-1];text=review['text'];assert 'NO-GO' not in text.upper() and re.search(r'^\s*(?:Issue\s+#\d+:\s*)?GO\b',text,re.I),'Latest independent review is not a definitive opening GO'
 out=REPORT/'output';audit=json.loads((out/'submission_audit.json').read_text());h=hashlib.sha256((out/'submission.csv').read_bytes()).hexdigest()
 assert h==audit['submission_sha256'] and audit['molecules']==400 and audit['degraded']==audit['full_limit']==0 and audit['pandas_imported'] is False
 assert audit['foldsafe_fpnet'] is None and audit['extlib_cleared'] is None and audit['overlay_764460_clean']['applied']==0,'Removed component unexpectedly active'
 assert isinstance(audit['vt_tier'],dict),'VT addition did not activate'
 source=json.loads((out/'source_manifest.json').read_text());assert source['casmi_final.py']==manifest['changed_modules']['casmi_final.py']['after'] and source['polars_catalogue_inference.py']==manifest['changed_modules']['polars_catalogue_inference.py']['after']
 loaded=json.loads((out/'approved_source_hashes.json').read_text());assert set(loaded)==set(manifest['external_file_locks']) and all(v['sha256']==manifest['external_file_locks'][k]['sha256'] for k,v in loaded.items())
 (REPORT/'actual_independent_go.json').write_text(json.dumps({'artifact_author':'codex (relay only)','reviewer':review['from'],'actual_review_offset':review['_offset'],'verbatim_review':text,'notebook_sha256':sha,'kernel_version':2,'submission_sha256':h,'scope':'Technical diagnostic release only, no quality-gain claim'},indent=2))
argv=[sys.executable,str(ROOT/'tools/colab_guard.py'),'run','--','--agent','codex','--kernel','develuse/'+manifest['kernel_slug'],'--version','2','--winner','R+fp','--molecules','400','--expect-prior','--window','.35,.43','--authorization','verbeter en dien de volgende in (4 december 2026)','--label',manifest['candidate']]
if not args.execute:argv.append('--dry-run')
result=subprocess.run(argv,cwd=ROOT);sys.exit(result.returncode)
