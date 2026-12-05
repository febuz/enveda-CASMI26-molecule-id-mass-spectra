"""Remote CPU software contracts, not an engine-quality experiment."""
from pathlib import Path
import json, hashlib, importlib.util, sys
import numpy as np
import torch
import rdkit
from runtime_contract import (FEATURE_NAMES, engine2_candidate_features,
    engine2_merge_peaks, engine2_load_prepared, engine2_sample_rows,
    engine2_row_batch, engine2_fp_rows)
from recovered_prepare.common import own_structure, own_peaks, own_sha
from vendor.fpmodel import FPNet
from reference_identity import identity

assert importlib.util.find_spec('pandas') is None
assert rdkit.__version__ == '2026.03.3'
torch.set_num_threads(2); torch.manual_seed(202)
raw = ['CCO','OCC','CC(O)=CC(C)=O','CC(=O)CC(C)=O',
       'C[C@H](O)C(=O)O','C[C@@H](O)C(=O)O','c1ccccc1','CC(=O)O']
for smi in raw:
    assert own_structure(smi)[0] == identity(smi)[0]
assert own_structure('invalid') is None
assert own_structure(raw[0])[0] == own_structure(raw[1])[0]
assert own_structure(raw[4])[0] == own_structure(raw[5])[0]
m, v = own_peaks([50.,75.,100.],[.2,1.,.5],150.)
x = engine2_merge_peaks([m],[v],150.)
assert np.array_equal(x[0],m) and np.array_equal(x[1],v)
a = engine2_merge_peaks([m,m+.0001],[v,v],150.)
b = engine2_merge_peaks([m+.0001,m],[v,v],150.)
assert np.array_equal(a[0],b[0]) and np.array_equal(a[1],b[1])
try:
    engine2_merge_peaks([m],[v],float('nan'))
except ValueError:
    pass
else:
    raise AssertionError('nonfinite merge precursor was accepted')
prepared = next(Path('/kaggle/input').rglob('preparation_receipt.json')).parent
data = engine2_load_prepared(prepared)
rng = np.random.default_rng(202)
rows = engine2_sample_rows(data,'train',8,rng)
assert np.all(data['structure_roles'][data['meta']['iid'][rows]] == 0)
for role in ('ranker','dev','holdout'):
    selected = engine2_sample_rows(data,role,8,rng)
    assert np.all(data['structure_roles'][data['meta']['iid'][selected]] == ('train','ranker','dev','holdout').index(role))
args = engine2_row_batch(data, rows,'cpu',merge_probability=1.,rng=rng)
target = engine2_fp_rows(data,data['meta']['iid'][rows])
assert args[0].shape == (8,128) and args[2].dtype == torch.bool
assert target.shape == (8,data['n_bits']) and np.isin(target,[0,1]).all()
iid = int(data['meta']['iid'][rows[0]])
record = data['structures'].row(iid,named=True)
expected = np.unpackbits(own_structure(record['smiles'])[3])[data['fp_bits']]
assert np.array_equal(target[0],expected)
p = np.clip(data['bit_prior'],.01,.99)
q = np.clip(.8*p+.1,.01,.99)
masses = np.full(8,300.001)
features = engine2_candidate_features(p,q,target,masses,300.,data['bit_prior'])
assert features.shape == (8,6) and np.isfinite(features).all()
ll = np.mean(target*np.log(p)+(1-target)*np.log1p(-p),axis=1)
assert np.allclose(features[:,2],ll,atol=2e-6)
order = np.arange(8)[::-1]
assert np.array_equal(features[order],engine2_candidate_features(p,q,target[order],masses[order],300.,data['bit_prior']))
assert engine2_candidate_features(p,q,target[:1],masses[:1],300.,data['bit_prior']).shape == (1,6)
try:
    engine2_candidate_features(p[:-1],q,target,masses,300.,data['bit_prior'])
except ValueError:
    pass
else:
    raise AssertionError('mismatched fingerprint mask was accepted')
model = FPNet(data['n_bits'],d=32,layers=2,heads=4,drop=0.)
optimizer = torch.optim.SGD(model.parameters(),lr=.01)
before = model.head[-1].weight.detach().clone()
logits = model(*args)
assert logits.shape == target.shape and torch.isfinite(logits).all()
loss = torch.nn.functional.binary_cross_entropy_with_logits(logits,torch.from_numpy(target))
loss.backward()
assert all(p.grad is None or torch.isfinite(p.grad).all() for p in model.parameters())
optimizer.step()
assert not torch.equal(before,model.head[-1].weight.detach())
result = {'status':'passed','scope':'remote CPU software/data-contract validation; random tiny-width model only, no quality claim',
          'rdkit':rdkit.__version__,'torch':str(torch.__version__),'pandas_imported':'pandas' in sys.modules,
          'metric_identity_fixtures':len(raw),'single_view_identity':True,'merge_order_invariant':True,
          'nonfinite_merge_rejected':True,'prepared_file_hashes_verified':True,
          'prepared_identities':len(data['structure_roles']),'selected_bits':data['n_bits'],
          'all_roles_sampling_checked':True,'training_targets_match_own_fingerprint_schema':True,
          'feature_names':FEATURE_NAMES,'ll_reference_checked':True,'candidate_permutation_equivariant':True,
          'mask_mismatch_rejected':True,'forward_backward_optimizer_update':True,
          'raw_train_sha256':data['receipt']['raw_train_sha256'],
          'fp_bits_sha256':own_sha(prepared/'fp_bits.npy'),
          'holdout_quality_evaluated':False,'trained_checkpoint_published':False}
Path('/kaggle/working/engine2_contract_report.json').write_text(json.dumps(result,indent=2))
print(json.dumps(result),flush=True)
