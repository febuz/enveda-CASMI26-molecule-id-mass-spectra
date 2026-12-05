"""Small spectrum transformer and frozen-DreaMS controls; no position embeddings."""
import math
import torch
from torch import nn

class SpectrumFingerprintTransformer(nn.Module):
    def __init__(self,variant='hybrid',bits=2048,width=128):
        super().__init__();assert variant in {'raw','dreams','hybrid'};self.variant=variant
        if variant!='dreams':
            self.register_buffer('frequencies',torch.logspace(0,3,16))
            self.project=nn.Sequential(nn.Linear(37,width),nn.LayerNorm(width),nn.GELU())
            self.cls=nn.Parameter(torch.zeros(1,1,width))
            layer=nn.TransformerEncoderLayer(width,4,width*2,dropout=.1,activation='gelu',batch_first=True,norm_first=True)
            self.encoder=nn.TransformerEncoder(layer,2,enable_nested_tensor=False)
        size=(1024 if variant!='raw' else 0)+(width if variant!='dreams' else 0)
        self.head=nn.Sequential(nn.LayerNorm(size),nn.Linear(size,512),nn.GELU(),nn.Dropout(.2),nn.Linear(512,bits))
    def forward(self,spectra,dreams):
        pieces=[]
        if self.variant!='dreams':
            mz=spectra[:,:,0];intensity=spectra[:,:,1];precursor=mz[:,0:1]
            phase=(mz[:,:,None]/1000)*self.frequencies*2*math.pi
            values=torch.cat([torch.stack([mz/1000,(precursor-mz)/1000,intensity,
                torch.log1p(intensity*100)/math.log(101),mz-mz.round()],dim=-1),phase.sin(),phase.cos()],dim=-1)
            tokens=self.project(values);cls=self.cls.expand(len(tokens),-1,-1)
            padding=torch.cat([torch.zeros((len(tokens),1),device=mz.device,dtype=torch.bool),mz==0],dim=1)
            pieces.append(self.encoder(torch.cat([cls,tokens],dim=1),src_key_padding_mask=padding)[:,0])
        if self.variant!='raw':pieces.append(dreams)
        return self.head(torch.cat(pieces,dim=1))
