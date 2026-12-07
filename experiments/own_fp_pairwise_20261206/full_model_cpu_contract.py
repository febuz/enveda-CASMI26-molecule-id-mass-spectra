"""One CPU forward/backward of the complete architecture, synthetic fixtures only."""
import hashlib,json,time
from pathlib import Path
import torch
from vendor.fpmodel import FPNet
from pairwise import pair_objective
start=time.monotonic();torch.set_num_threads(2);torch.manual_seed(61206)
assert not torch.cuda.is_available()
model=FPNet(6710,d=512,layers=6,heads=8)
mz=torch.zeros(2,128);mz[:,:8]=torch.arange(50,450,50)
intensity=(mz>0).float();pad=~(mz>0)
args=(mz,intensity,pad,torch.tensor([500.,600.]),torch.tensor([0,7]),torch.tensor([1,2]),torch.tensor([20.,35.]),torch.tensor([1.,-1.]))
logits=model(*args)
bits=(torch.rand(2,9,6710)<.1).float();valid=torch.ones(2,9,dtype=torch.bool)
loss,bce,scores=pair_objective(logits,bits,valid);loss.backward()
grads=[p.grad for p in model.parameters() if p.grad is not None]
assert logits.shape==(2,6710) and all(torch.isfinite(g).all() for g in grads) and sum(float(g.abs().sum()) for g in grads)>0
r={'status':'pass','model':{'nbits':6710,'d':512,'layers':6,'heads':8},'batch':2,'peaks':128,'negatives':8,
 'gradient_tensors':len(grads),'loss_finite':bool(torch.isfinite(loss)),'seconds':time.monotonic()-start,'torch':str(torch.__version__),
 'source_sha256':hashlib.sha256(Path(__file__).with_name('pairwise.py').read_bytes()).hexdigest(),'gpu_used':False,'quality_measured':False}
Path('full_model_cpu_report.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r))
