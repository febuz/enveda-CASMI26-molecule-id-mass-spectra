"""Remote CPU contracts; no full model, dataset or GPU training."""
import hashlib,json,time
from pathlib import Path
import numpy as np
import torch
from pairwise import pair_objective,mass_bank,candidate_bits,row_for_ids
start=time.monotonic();tests=[]
logits=torch.tensor([[0.2,-0.5,0.7],[0.8,-0.4,-0.1]],requires_grad=True)
bits=torch.tensor([[[1.,0.,1.],[0.,1.,0.],[1.,0.,1.]],[[1.,0.,0.],[0.,1.,1.],[1.,0.,0.]]])
valid=torch.tensor([[True,True,False],[True,True,False]])
loss,bce,score=pair_objective(logits,bits,valid);loss.backward()
assert torch.isfinite(logits.grad).all() and logits.grad.abs().sum()>0;tests.append('finite_differentiable_loss')
padded=bits.clone();padded[:,2,:]=0
assert torch.allclose(loss,pair_objective(logits,padded,valid)[0]);tests.append('masked_padding_invariant')
nohard=valid.clone();nohard[:,1:]=False
assert torch.allclose(pair_objective(logits,bits,nohard)[0],bce);tests.append('no_negatives_bce_fallback')
try:pair_objective(logits,bits,torch.zeros_like(valid))
except ValueError:tests.append('missing_positive_rejected')
else:raise AssertionError('missing positive accepted')
data={'iid_index':(np.arange(5),np.arange(6),np.arange(5)),
 'structure_roles':np.array([0,0,2,2,3]),'masses':np.array([100.,100.001,100.,100.001,100.]),
 'fingerprints':np.array([[128],[64],[32],[16],[8]],dtype=np.uint8),'n_bits':3,'meta':{'iid':np.arange(5)}}
train=mass_bank(data,0);dev=mass_bank(data,2)
assert set(train)=={0,1} and set(dev)=={2,3}
assert all(set(x)<=set(train) for x in train.values());tests.append('negative_role_isolation')
b,v=candidate_bits(data,np.array([0,1,4]),train)
assert b.shape==(3,9,3) and np.array_equal(v.sum(1),[2,2,1]);tests.append('missing_negatives_mask')
assert np.array_equal(row_for_ids(data,np.array([1,0,1]),np.random.default_rng(1)),[1,0,1]);tests.append('rows_preserve_identity')
assert all(not isinstance(k,float) for k in train);tests.append('stable_integer_identity_keys')
r={'status':'pass','tests':tests,'source_sha256':hashlib.sha256(Path(__file__).with_name('pairwise.py').read_bytes()).hexdigest(),
 'seconds':time.monotonic()-start,'torch':str(torch.__version__),'gpu_used':False,'quality_measured':False,
 'pandas_imported':'pandas' in __import__('sys').modules}
Path('cpu_contract_report.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r))
