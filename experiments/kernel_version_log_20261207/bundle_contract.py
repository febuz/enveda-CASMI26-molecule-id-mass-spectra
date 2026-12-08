"""Remote CPU: complete frozen Colab package, no VM or credential operations."""
import hashlib,importlib.util,io,json,shutil,tarfile,tempfile,os
from pathlib import Path
assert not str(Path.cwd()).startswith('/Users/')
spec=importlib.util.spec_from_file_location('checked_colab_guard',Path(__file__).with_name('colab_guard.py'))
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
sha=lambda p:hashlib.file_digest(Path(p).open('rb'),'sha256').hexdigest()
checks=[]
with tempfile.TemporaryDirectory() as td:
 root=Path(td);live=root/'live';wt=root/'worktree';bus=root/'bus';bus.mkdir()
 mods=live/'experiments/final_notebook';mods.mkdir(parents=True)
 for name in m.MODULES:shutil.copy2(Path(name),mods/name)
 assert all(len(v)==64 for v in m.CANON.values());checks.append('all_modules_full_sha256_pinned')
 m.LIVE=live;m.WT=wt;m.BUS=bus
 assert 'v39a_recipe_guard.py' in m.check_canonical();checks.append('new_guard_dependency_included')
 folder=live/'experiments/fixture/kaggle/candidate';folder.mkdir(parents=True)
 other=wt/'experiments/fixture/kaggle/candidate';other.mkdir(parents=True)
 (folder/'notebook.ipynb').write_text('{}')
 (folder/'kernel-metadata.json').write_text('{"code_file":"notebook.ipynb"}')
 (folder/'source_registry.json').write_text('{}')
 def artifact(name,obj):
  p=folder/name;p.parent.mkdir(exist_ok=True,parents=True);p.write_text(json.dumps(obj));return {'path':name,'sha256':sha(p)}
 proof=artifact('evidence/parent.json',{'status':'fixture_only'})
 decision=artifact('evidence/decision.json',{'status':'fixture_only'})
 contract=artifact('feature_recipe_contract.json',{'parent_stage_evidence':proof,'feature_parity':proof,'decision_evidence':decision})
 manifest={'notebook_sha256':sha(folder/'notebook.ipynb'),'feature_recipe_contract':contract}
 (folder/'build_manifest.json').write_text(json.dumps(manifest))
 # Independently newer notebook in a different checkout must not replace the
 # code bound to the selected frozen build directory.
 (other/'notebook.ipynb').write_text('UNRELATED NEWER FILE')
 os.utime(other/'notebook.ipynb',(2000000000,2000000000))
 def unpack(data):
  with tarfile.open(fileobj=io.BytesIO(data),mode='r:gz') as t:return {n:t.extractfile(n).read() for n in t.getnames() if t.getmember(n).isfile()}
 packed=unpack(m.bundle());prefix='repo/experiments/fixture/kaggle/candidate/'
 for name in ['feature_recipe_contract.json','evidence/parent.json','evidence/decision.json']:
  assert prefix+name in packed
 checks.append('hash_referenced_evidence_closure_packaged')
 assert packed[prefix+'notebook.ipynb']==b'{}';checks.append('selected_build_directory_not_mixed_with_newer_foreign_notebook')
 dep='repo/experiments/final_notebook/v39a_recipe_guard.py';assert dep in packed;checks.append('vm_package_contains_recipe_module')
 (folder/'evidence/parent.json').write_text('{"tampered":true}')
 try:m.bundle();raise RuntimeError('accepted changed evidence')
 except ValueError:checks.append('tampered_evidence_rejected')
 (folder/'build_manifest.json').write_text(json.dumps({**manifest,'feature_recipe_contract':{'path':'../escape.json','sha256':'0'*64}}))
 try:m.bundle();raise RuntimeError('accepted escape')
 except ValueError:checks.append('out_of_directory_evidence_rejected')
 (mods/'submit_own.py').write_text('tampered')
 try:m.check_canonical();raise RuntimeError('accepted changed guard')
 except SystemExit:checks.append('wrong_canonical_guard_rejected')
r={'status':'PASS','checks':checks,'no_vm_started':True,'no_credentials_read':True,'no_network':True,'gpu_used':False,
 'source_sha256':{'colab_guard.py':sha('colab_guard.py'),'bundle_contract.py':sha(__file__)}}
Path('bundle_contract_report.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r))
