"""Remote CPU: actual paired computation must detect concealed changes."""
from pathlib import Path
import hashlib,json
import polars as pl
from measure import compare
assert not str(Path.cwd()).startswith('/Users/')
f=pl.DataFrame({'molecule_id':['q','q'],'ci':[0,1],'cand_key':['a','b'],'cand_smiles':['CCO','CCC'],
 'output_smiles':['CCO','CCC'],'expansion':[False,False],'_e5':[.2,.3],'baseline':[.25,.3],'prod':[.25,.5],'fp_mlp':[.6,None]})
assert compare(f,f.reverse())['status']=='PASS'
checks=['pairing_independent_of_row_order']
for name,other in [('score_swap_same_median',f.with_columns(pl.Series('prod',[.5,.25]))),
 ('missing_pair',f.head(1)),('changed_identity',f.with_columns(pl.Series('cand_key',['x','b']))),
 ('changed_null',f.with_columns(pl.col('fp_mlp').fill_null(0.)))]:
 assert compare(f,other)['status']=='FAIL';checks.append('reject_'+name)
try:
 compare(f,pl.concat([f,f.head(1)]));raise RuntimeError('accepted duplicates')
except ValueError:checks.append('reject_duplicate_pairs')
assert compare(f,f)['input_asset_bindings_unchanged'] is None
checks.append('does_not_invent_asset_binding_evidence')
sha=lambda p:hashlib.file_digest(Path(p).open('rb'),'sha256').hexdigest()
r={'status':'PASS','checks':checks,'gpu_used':False,'quality_measured':False,'source_sha256':{p:sha(p) for p in ['measure.py','contract.py']}}
Path('contract_report.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r))
