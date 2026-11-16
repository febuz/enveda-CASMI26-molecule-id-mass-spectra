"""Offline DreaMS TorchScript adapter; CPU/GPU chosen by the caller.

Official HF revision c81a62766b10dd1d39fcda3edec5ef88623e5f6b, SHA pinned
below. This implementation mirrors upstream SpectrumPreprocessor's top-100,
base-peak normalization, zero padding and precursor-token conventions.
Use only positive [M+H]+ spectra within the documented 1000 m/z domain.
Embeddings are features, not calibrated probabilities or SMILES predictions.
"""
from pathlib import Path
import hashlib,json,time
import numpy as np

MODEL_SHA256='df69866990b194b27d5497e440f87f6ceca568ee512e7c22cb1f278721376f0c'
REVISION='c81a62766b10dd1d39fcda3edec5ef88623e5f6b'

def eligible(q):
 return q['adduct']=='[M+H]+' and 0<float(q['precursor_mz'])<=1000

def preprocess(q,n=100,prec_intens=1.1):
 mz=np.asarray(q['ms2_mzs'],float);v=np.asarray(q['ms2_normalized_intensities'],float)
 keep=np.isfinite(mz)&np.isfinite(v)&(mz>0)&(mz<=1000)&(v>0);mz=mz[keep];v=v[keep]
 if not len(v):raise ValueError('No valid peaks')
 order=np.argsort(mz,kind='stable');mz=mz[order];v=v[order]
 ix=np.sort(np.argsort(v)[-n:]);mz=mz[ix];v=v[ix]
 out=np.zeros((n+1,2),np.float32);out[0]=[float(q['precursor_mz']),prec_intens]
 out[1:len(mz)+1,0]=mz;out[1:len(v)+1,1]=v/v.max()
 return out

def load_scripted_model(checkpoint,device='cpu'):
 """Move scripted Lightning device attributes as well as parameters/buffers.

 The official checkpoint's _normalize_spec constructs tensors on self._device.
 torch.jit.load(map_location=...) moves tensors but not this torch.device value.
 This changes device metadata only; no graph rewrite or trained-weight change.
 """
 import torch
 target=torch.device(device)
 model=torch.jit.load(str(checkpoint),map_location=target).eval()
 metadata=[]
 for name,module in model.named_modules():
  if hasattr(module,'_device'):
   before=getattr(module,'_device')
   if not isinstance(before,torch.device):
    raise TypeError('Unexpected scripted _device attribute type at '+name)
   setattr(module,'_device',target)
   assert getattr(module,'_device')==target
   metadata.append({'module':name or '<root>','attribute':'_device','before':str(before),'after':str(target)})
 assert metadata,'Expected scripted Lightning device attributes were not found'
 for name,tensor in list(model.named_parameters())+list(model.named_buffers()):
  assert tensor.device.type==target.type,'Parameter/buffer on wrong device: '+name
 return model,metadata

class DreamsEmbedding:
 def __init__(self,checkpoint,device='cpu',threads=2):
  import torch
  self.torch=torch;self.device=device;checkpoint=Path(checkpoint)
  sha=hashlib.file_digest(checkpoint.open('rb'),'sha256').hexdigest()
  if sha!=MODEL_SHA256:raise ValueError('Unrecognized DreaMS checkpoint SHA-256')
  torch.set_num_threads(threads);self.model,self.device_manifest=load_scripted_model(checkpoint,device)
 def encode(self,rows,batch_size=8):
  rows=list(rows)
  if not rows:return np.empty((0,1024),np.float32)
  if not all(eligible(r) for r in rows):raise ValueError('DreaMS domain restriction: positive [M+H]+, precursor <=1000')
  embeddings=[]
  for first in range(0,len(rows),batch_size):
   x=np.stack([preprocess(r) for r in rows[first:first+batch_size]])
   with self.torch.inference_mode():y=self.model(self.torch.from_numpy(x).to(self.device)).float().cpu().numpy()
   if y.ndim!=2 or y.shape[1]!=1024 or not np.isfinite(y).all():raise ValueError('Invalid embedding output')
   embeddings.append(y)
  return np.concatenate(embeddings)

def normalize(embeddings):
 x=np.asarray(embeddings,np.float32)
 return x/np.maximum(np.linalg.norm(x,axis=1,keepdims=True),1e-12)
