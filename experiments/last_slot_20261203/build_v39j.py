"""Harden the unsubmitted V39i recipe; preserve its inference and exact-output gate."""
from pathlib import Path
import ast,json,hashlib,copy
ROOT=Path(__file__).resolve().parents[2]
REPORT=ROOT/'reports/last_slot_1815utc_20261203'
PARENT=REPORT/'v39i/source'
base_meta=json.loads((PARENT/'kernel-metadata.json').read_text())
nb=json.loads((PARENT/base_meta['code_file']).read_text())
SLUG='casmi26-v39j-v33a-vt-frozen-sources'
FOLDER=ROOT/'experiments/last_slot_20261203/kaggle'/SLUG;FOLDER.mkdir(parents=True,exist_ok=True)
meta=copy.deepcopy(base_meta)
meta.update(id='develuse/'+SLUG,title='CASMI26 V39j V33a VT Frozen Sources',code_file='notebook.ipynb')
for key in ['id_no','docker_image','machine_shape']:meta.pop(key,None)
# Published MIT generator code is a documented rebuild dependency, not loaded by inference.
meta['dataset_sources'].remove('ishankarnick/casmi26-vt-training-code')
policy_tree=ast.parse(''.join(nb['cells'][4]['source']))
registry=ast.literal_eval(policy_tree.body[0].value)
EXTERNAL=[ref for ref in meta['dataset_sources'] if not ref.startswith('develuse/')]
for ref in EXTERNAL:
 registry[ref]={'dependencies':[],'nist_status':'excluded_by_documented_lineage','evidence':'Owner-authorized source 2026-12-03; file hashes pinned by source-freeze cell; GNPS NIST14-MATCHES excluded by parent filtering; metadata in reports/approved_inputs_20261203 and host discussions760376/763616. Declared source lineage, not independent historical training certification.'}
registry['source:vt-mit-build-code']={'dependencies':[],'nist_status':'excluded_by_documented_lineage','evidence':'ishankarnick/casmi26-vt-training-code v3, MIT, published build_tier.py/export_tier.py/lprior.py/export_pid.py; pinned text SHA256 and upstream disclosures in source lineage. Rebuild code is not an inference input.'}
registry['source:vt-upstream-structures']={'dependencies':['competition:enveda-CASMI26-molecule-id-mass-spectra','source:coconut'],'nist_status':'excluded_by_documented_lineage','evidence':'Published VT README: ahmedberatozer/casmi26-v2-pool (train+COCONUT/LOTUS), v4b derive.py MIT transforms, PubChem documentation prior, validation NP panel and RDKit Contrib NP_Score. Source cards and remaining nondeterminism documented; no new spectra or hidden labels.'}
for ref in ['ishankarnick/casmi26-vt0','ishankarnick/casmi26-vtlp','ishankarnick/casmi26-vtpid']:
 registry[ref]['dependencies']=['source:vt-mit-build-code','source:vt-upstream-structures']
# Preserve the already executed validator implementation, but validate every declared attachment.
policy_source=next(n.args[0].value for n in ast.walk(policy_tree) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr=='write_text' and n.args and isinstance(n.args[0],ast.Constant) and 'def validate_sources' in str(n.args[0].value))
refs=meta['dataset_sources']+meta['kernel_sources']+['competition:'+r for r in meta['competition_sources']]
policy="source_registry="+repr(registry)+"\n(PROJECT/'source_policy.py').write_text("+repr(policy_source)+")\nimport importlib.util\nspec=importlib.util.spec_from_file_location('source_policy',PROJECT/'source_policy.py');sp=importlib.util.module_from_spec(spec);spec.loader.exec_module(sp)\nsource_policy_report=sp.validate_sources("+repr(refs)+",source_registry)\n(WORK/'source_policy_report.json').write_text(json.dumps(source_policy_report,indent=2));print(json.dumps(source_policy_report))\n"
freeze_path=ROOT/'experiments/last_slot_20261203/approved_loaded_inputs.json'
original_lock=json.loads(freeze_path.read_text())
lock={k:v for k,v in original_lock.items() if not k.startswith(('ishankarnick/casmi26-vt-training-code/','ahmedberatozer/'))}
wheel=json.loads((freeze_path.parent/'approved_wheel.json').read_text())
freeze='''# Immutable approved bytes, checked before the baseline can read these files.
APPROVED_LOCK=__LOCK__
loaded={}
for refname,entry in APPROVED_LOCK.items():
 owner,slug,name=refname.split('/',2)
 roots=[p for p in INPUT.rglob(slug) if p.is_dir() and p.parent.name==owner]
 if not roots:roots=[p for p in INPUT.glob(slug) if p.is_dir()]
 assert len(roots)==1,(refname,roots)
 p=roots[0]/name;assert p.is_file(),p
 actual=hashlib.file_digest(p.open('rb'),'sha256').hexdigest();assert actual==entry['sha256'],'Approved input changed: '+refname
 loaded[refname]={'sha256':actual,'bytes':p.stat().st_size}
wheel_candidates=list(INPUT.rglob(__WHEEL_NAME__))
assert wheel_candidates and all(hashlib.file_digest(p.open('rb'),'sha256').hexdigest()==__WHEEL_SHA__ for p in wheel_candidates),'Pinned official RDKit wheel changed'
(WORK/'approved_source_hashes.json').write_text(json.dumps(loaded,indent=2))
print(json.dumps({'approved_file_hashes':'passed','file_count':len(loaded)}))
'''.replace('__LOCK__',repr(lock)).replace('__WHEEL_NAME__',repr(wheel['name'])).replace('__WHEEL_SHA__',repr(wheel['sha256']))
nb['cells'][4]['source']=policy.splitlines(True)
# Run source/data hash checks immediately after Block0 defines INPUT/WORK, before Block1 installation.
nb['cells'].insert(3,{'cell_type':'code','metadata':{},'source':freeze.splitlines(True),'outputs':[],'execution_count':None,'id':'approved-byte-freeze'})
nb['cells'][0]['source']=['# V39j: V33a + low-risk FP/VT, frozen-source release\n\nCodex release hardening of Gemini V39i/1 (never officially submitted). Inference code and scoring remain the parent recipe. All attached sources are now included in the frozen registry and file-hash checks. Published MIT VT generation code is documented as upstream rebuild provenance. VTPID is hashed for alignment/provenance; parent IDs are not a ranking feature in this recipe. No new OOF/holdout gain claimed.\n']
for c in nb['cells']:
 if c['cell_type']=='code':
  src=''.join(c['source']);ast.parse(src);c['execution_count']=None;c['outputs']=[]
# Bind output to the completed, unsubmitted parent's exact CSV; any semantic drift stops release.
end="\nassert hashlib.file_digest((WORK/'submission.csv').open('rb'),'sha256').hexdigest()=='e5ecdccc54c719d20706b7e0e8e2f07d57bb7b7cc5b4fa7d8b9de97d049d7be3','Source-hardening rerun differs from reviewed parent; investigate before release'\n"
nb['cells'][-1]['source']=(''.join(nb['cells'][-1]['source'])+end).splitlines(True)
(FOLDER/'notebook.ipynb').write_text(json.dumps(nb))
(FOLDER/'kernel-metadata.json').write_text(json.dumps(meta,indent=2))
regbytes=(json.dumps(registry,indent=1)+'\n').encode();(FOLDER/'source_registry.json').write_bytes(regbytes)
sha=hashlib.sha256((FOLDER/'notebook.ipynb').read_bytes()).hexdigest()
manifest={'candidate':'V39j-V33a-VT-Frozen-Sources','builder':'codex','generated_notebook_sha256':sha,'kernel_slug':SLUG,'parent_kernel':'develuse/casmi26-v39i-v33a-lowrisk-vt-fastv2/1','parent_generated_notebook_sha256':'9ee75521e219b259eec5c47ec21d1a0a3ce171dd2bb483b423d8897f0dd165e6','registry_sha256':hashlib.sha256(regbytes).hexdigest(),'registry_path':str((FOLDER/'source_registry.json').relative_to(ROOT)),'expected_parent_submission_sha256':'e5ecdccc54c719d20706b7e0e8e2f07d57bb7b7cc5b4fa7d8b9de97d049d7be3','release_scope':'source/byte hardening of an unsubmitted existing model recipe; no scored replay or new OOF tuning','preregistered_public_window':[.35,.43],'window_kind':'broad diagnostic interval, not calibrated prediction'}
(FOLDER/'build_manifest.json').write_text(json.dumps(manifest,indent=2));print(json.dumps(manifest,indent=2))
