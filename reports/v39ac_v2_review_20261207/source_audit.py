"""Independent static review; schema acceptance is not execution evidence."""
import ast,hashlib,json
from pathlib import Path
from v39a_recipe_guard import check_recipe_contract
assert not str(Path.cwd()).startswith('/Users/')
root=Path.cwd();nb=json.loads((root/'notebook.ipynb').read_text());source=(root/'build_v39ac_v2.py').read_text();tree=ast.parse(source)
sha=lambda p:hashlib.file_digest(Path(p).open('rb'),'sha256').hexdigest()
manifest=json.loads((root/'build_manifest.json').read_text());contract=json.loads((root/'feature_recipe_contract.json').read_text());meta=json.loads((root/'kernel-metadata.json').read_text())
assert sha(root/'notebook.ipynb')==manifest['notebook_sha256']==contract['candidate']['notebook_sha256']
constants={}
for node in tree.body:
 if isinstance(node,ast.Assign) and len(node.targets)==1 and isinstance(node.targets[0],ast.Name):
  try:constants[node.targets[0].id]=ast.literal_eval(node.value)
  except (ValueError,TypeError):pass
runtime=None
for cell in nb['cells']:
 if cell['cell_type']!='code':continue
 for node in ast.walk(ast.parse(''.join(cell['source']))):
  if isinstance(node,ast.Assign) and len(node.targets)==1:
   t=node.targets[0]
   if isinstance(t,ast.Subscript) and isinstance(t.value,ast.Name) and t.value.id=='_a' and isinstance(t.slice,ast.Constant) and t.slice.value=='feature_recipe':runtime=ast.literal_eval(node.value)
assert runtime is not None
# Deliberate synthetic transport, just as the builder's self-check. Does not
# allege that an actual candidate run has produced this audit.
mock={'submission_audit':{'feature_recipe':runtime,'csi_prior':constants['PARENT_CSI_PRIOR'],'arm_step':{}}}
checks,details=check_recipe_contract(folder=root,build_manifest=manifest,metadata=meta,kernel=meta['id'],version=2,label='V39ac-V39s-DualRet-UMS-Atlas',notebook_sha256=sha('notebook.ipynb'),output_audit=mock)
literals=[]
for node in ast.walk(tree):
 if not isinstance(node,ast.Call) or not isinstance(node.func,ast.Name) or node.func.id!='write_json_sha' or len(node.args)<2:continue
 path=ast.unparse(node.args[0]);payload=node.args[1]
 if not isinstance(payload,ast.Dict):continue
 for k,v in zip(payload.keys,payload.values):
  if isinstance(k,ast.Constant) and k.value in ['status','scope','placeholder','paired_candidates','pairs','max_abs_score_error','max_abs_error','preregistered_gate_pass'] and isinstance(v,ast.Constant):
   literals.append({'artifact':path,'field':k.value,'literal':v.value,'line':v.lineno})
report={'status':'NO_GO_EVIDENCE_PENDING','notebook_sha256':sha('notebook.ipynb'),'build_source_sha256':sha('build_v39ac_v2.py'),
 'synthetic_audit_contract_pass':all(checks.values()),'synthetic_audit_only':True,'hardcoded_evidence_fields':literals,
 'critical_findings':['Build-time parent parity/labelled replay metrics are constants, not measured by this builder',
 'preregistered_gate_pass=True is asserted for the combination using constituent evidence, without its own paired validation',
 'Exact version2 was RUNNING at independent status check; no completed output or measured replay was verified'],
 'gpu_used':False,'quality_measured':False,'api_submit_calls':0}
Path('source_audit_report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
