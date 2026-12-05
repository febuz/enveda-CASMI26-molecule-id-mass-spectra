"""Own private Kaggle CPU primitive contracts; no molecular quality claim."""
import json
from pathlib import Path

root=Path(__file__).parent
code='''import json,sys,time,hashlib
from pathlib import Path
import torch
sys.path.insert(0,'/kaggle/working')
from features import weighted_moments,spectrum_features,interaction_features
start=time.monotonic()
x=torch.tensor([[-1.,1.]])
y,n=weighted_moments(x,torch.ones_like(x))
assert torch.allclose(y[0,:7],torch.tensor([0.,1.,0.,-2.,0.,1.,2.]),atol=1e-6),y
empty,_=weighted_moments(torch.full((1,5),torch.nan),torch.zeros((1,5)))
assert torch.isfinite(empty).all() and empty[0,8]==1
mz=torch.tensor([[10.,30.,70.,90.,float('nan')],[3.,5.,9.,12.,16.]])
it=torch.tensor([[1.,2.,3.,1.,0.],[2.,1.,4.,5.,3.]])
p=torch.tensor([100.,20.])
c,cn=spectrum_features(mz,it,p); assert c.shape==(2,37) and torch.isfinite(c).all()
perm=torch.tensor([4,3,2,1,0])
cp,_=spectrum_features(mz[:,perm],it[:,perm],p)
assert torch.allclose(c,cp,atol=1e-5,rtol=1e-5)
a,_=weighted_moments(mz,it);b,_=weighted_moments(mz,it*17)
assert torch.allclose(a,b,atol=1e-5,rtol=1e-5)
s=torch.tensor([[[1.,2.,3.],[2.,1.,float('nan')],[0.,3.,4.]],[[float('nan'),0.,1.],[float('nan'),0.,1.],[float('nan'),0.,1.]]])
f,fn=interaction_features(s,c,cn)
assert f.shape==(2,3,40) and len(set(fn))==40 and torch.isfinite(f).all()
fp,_=interaction_features(s[:,[2,0,1]],c,cn)
assert torch.allclose(fp,f[:,[2,0,1]],atol=1e-5)
report={'status':'passed','scope':'primitive CPU numerical contracts, synthetic fixtures only; no chemical metric',
 'platform':'Kaggle CPU','gpu':torch.cuda.is_available(),'torch':torch.__version__,
 'tests':['known symmetric weighted moments','empty spectrum','finite context and feature dimensions','peak permutation','intensity-scale invariance of weighted descriptors','missing channel','candidate permutation'],
 'context_fields':37,'candidate_features':40,'seconds':time.monotonic()-start,
 'source_sha256':hashlib.sha256(Path('/kaggle/working/features.py').read_bytes()).hexdigest()}
Path('/kaggle/working/contract_report.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))
'''
nb={'nbformat':4,'nbformat_minor':5,'metadata':{'kernelspec':{'name':'python3','display_name':'Python 3'}},'cells':[{'cell_type':'code','metadata':{},'execution_count':None,'outputs':[],'source':"from pathlib import Path\nPath('/kaggle/working/features.py').write_text("+repr((root/'features.py').read_text())+")\n"},{'cell_type':'code','metadata':{},'execution_count':None,'outputs':[],'source':code}]}
out=root/'kaggle';out.mkdir(exist_ok=True)
(out/'notebook.ipynb').write_text(json.dumps(nb,indent=2)+'\n')
(out/'kernel-metadata.json').write_text(json.dumps({'id':'develuse/casmi26-m7-moments-contracts','title':'CASMI26 M7 moments contracts','code_file':'notebook.ipynb','language':'python','kernel_type':'notebook','is_private':True,'enable_gpu':False,'enable_internet':False,'dataset_sources':[],'competition_sources':[],'kernel_sources':[]},indent=2)+'\n')
print(out)
