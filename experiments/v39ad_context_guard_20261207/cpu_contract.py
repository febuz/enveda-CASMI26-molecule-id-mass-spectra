"""Remote CPU contracts of the new retrieval path, synthetic vectors only."""
import hashlib,json,time
from pathlib import Path
import numpy as np
from context_guard import normalized_context,retrieve,transfer_scores
start=time.monotonic();tests=[]
q=np.array([[1.,0.],[0.,1.]],np.float32);x=np.array([[1.,0.],[.9,.1],[0.,1.],[.2,.8]],np.float32)
ids=np.array([9,2,7,3]);p=np.array(['+','-','+','-']);a=np.array(['[M+H]+','[M-H]-','[M+Na]+','[M-H]-'])
c=[normalized_context('positive',' [M+H]+ '),normalized_context('negative','[M-H]-')]
chunk=lambda sl:(ids[sl],x[sl],p[sl],a[sl])
one=retrieve(q,[chunk(slice(None))],c,k=3);many=retrieve(q,[chunk(slice(0,2)),chunk(slice(2,4))],c,k=3)
for policy in one['neighbors']:
 for (s,r),(s2,r2) in zip(one['neighbors'][policy],many['neighbors'][policy]):assert np.array_equal(r,r2) and np.allclose(s,s2)
tests.append('chunk_invariance')
assert one['neighbors']['mode'][0][1].tolist()==[9,7];tests.append('polarity_mask')
assert one['neighbors']['mode_adduct'][0][1].tolist()==[9];tests.append('exact_adduct_mask')
missing=retrieve(q[:1],[chunk(slice(None))],[normalized_context(None,None)],k=3)
assert len(missing['neighbors']['mode'][0][1])==0 and missing['missing_reasons']['mode'][0]=='unknown_query_polarity';tests.append('unknown_abstention')
try:normalized_context('positive','[M-H]-')
except ValueError:tests.append('contradiction_rejected')
else:raise AssertionError('contradiction accepted')
tie=retrieve(np.array([[1.,0.]],np.float32),[(np.array([9,2]),np.array([[1.,0.],[1.,0.]]),p[:2],a[:2])],[c[0]],policies=('unfiltered',),k=1)
assert tie['neighbors']['unfiltered'][0][1].tolist()==[2];tests.append('stable_source_row_tie')
try:retrieve(q,[chunk(slice(None)),chunk(slice(None))],c)
except ValueError:tests.append('duplicate_rows_rejected')
else:raise AssertionError('duplicates accepted')
y=transfer_scores([[1,0],[0,1]],[[1,0]],[1.]);assert np.array_equal(y,[1.,0.]);tests.append('tanimoto_transfer')
assert np.isnan(transfer_scores([[1,0]],np.zeros((0,2)),[])).all();tests.append('empty_neighbors_missing')
r={'status':'pass','tests':tests,'seconds':time.monotonic()-start,'source_sha256':hashlib.sha256(Path(__file__).with_name('context_guard.py').read_bytes()).hexdigest(),'gpu_used':False,'quality_measured':False}
Path('cpu_contract_report.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r))
