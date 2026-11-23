"""Source/contract checks with stdlib fixtures only; no local fitting or spectra."""
import ast,json,hashlib
from pathlib import Path
root=Path(__file__).parent
s=(root/'evaluate_student_corrected.py').read_text();ast.parse(s)
# Execute only the dependency-free gate, with a fixture implementation of label blindness.
tree=ast.parse(s);fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='gate_manifest')
def label_blind(features):
 if set(features)&{'label','key','truth_parent_pop'}:raise ValueError('label leakage')
ns={'assert_label_blind':label_blind};exec(compile(ast.Module(body=[fn],type_ignores=[]),'<preflight>','exec'),ns)
good={'contract':'HX-00 corrected panels v1','self_sha256':'h','exposure_hard_failures':{},'exposure':{'eval_x_fitted_ranker_train':0,'eval_x_new_train':0,'eval_not_fpnet_safe':0}}
assert ns['gate_manifest'](good,['fp_mlp'],'h')
for change,feats in [({'self_sha256':'wrong'},['fp_mlp']),({'exposure_hard_failures':{'x':1}},['fp_mlp']),({'exposure':{}},['fp_mlp']),({},['label'])]:
 try:ns['gate_manifest']({**good,**change},feats,'h')
 except (ValueError,AssertionError):pass
 else:raise AssertionError('unsafe fixture accepted')
print('PASS 5 preflight fixtures: valid contract, wrong SHA, exposure failure, missing exposure, label-side features')
