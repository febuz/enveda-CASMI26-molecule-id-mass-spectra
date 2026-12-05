"""Peak/atom cross-encoder. Explicit attention avoids the legacy MHA fastpath."""
import math
import torch
from torch import nn
from torch.nn import functional as F


class XCEAttention(nn.Module):
    def __init__(self, width=96, heads=4):
        super().__init__()
        self.heads=heads; self.dim=width//heads
        self.q=nn.Linear(width,width); self.k=nn.Linear(width,width)
        self.v=nn.Linear(width,width); self.out=nn.Linear(width,width)

    def forward(self, query, context, context_mask, bias=None):
        b,n,d=query.shape; m=context.shape[1]
        q=self.q(query).reshape(b,n,self.heads,self.dim).transpose(1,2)
        k=self.k(context).reshape(b,m,self.heads,self.dim).transpose(1,2)
        v=self.v(context).reshape(b,m,self.heads,self.dim).transpose(1,2)
        logits=(q@k.transpose(-1,-2))/math.sqrt(self.dim)
        if bias is not None: logits=logits+bias
        logits=logits.masked_fill(~context_mask[:,None,None,:],-1e4)
        result=(logits.softmax(-1)@v).transpose(1,2).reshape(b,n,d)
        return self.out(result)


class XCEBlock(nn.Module):
    def __init__(self, width=96, heads=4):
        super().__init__()
        self.attn=XCEAttention(width,heads)
        self.norm1=nn.LayerNorm(width); self.norm2=nn.LayerNorm(width)
        self.ff=nn.Sequential(nn.Linear(width,width*3),nn.GELU(),nn.Linear(width*3,width))

    def forward(self, x, mask, bias=None, context=None, context_mask=None):
        c=x if context is None else context
        cm=mask if context_mask is None else context_mask
        x=self.norm1(x+self.attn(x,c,cm,bias))
        x=self.norm2(x+self.ff(x))
        return x*mask[...,None]


class CrossIsomerRanker(nn.Module):
    def __init__(self, kind='cross', width=96):
        super().__init__()
        assert kind in ('dual','cross')
        self.kind=kind; self.width=width
        self.register_buffer('frequency',2*math.pi*torch.logspace(-2,2,16,dtype=torch.float64))
        self.peak_embed=nn.Linear(68,width)
        self.atom_number=nn.Embedding(120,width,padding_idx=0)
        self.atom_embed=nn.Linear(8,width)
        self.meta_embed=nn.Linear(4,width)
        self.instrument=nn.Embedding(65,width); self.adduct=nn.Embedding(3,width)
        self.graph_layers=nn.ModuleList([XCEBlock(width) for _ in range(2)])
        self.spec_layers=nn.ModuleList([XCEBlock(width) for _ in range(2)])
        self.distance_bias=nn.Embedding(10,4)
        self.bond_bias=nn.Embedding(5,4)
        if kind=='cross':
            self.spec_cross=nn.ModuleList([XCEBlock(width) for _ in range(2)])
            self.graph_cross=nn.ModuleList([XCEBlock(width) for _ in range(2)])
            self.score_head=nn.Sequential(nn.Linear(width*4,width),nn.GELU(),nn.Linear(width,1))
        else:
            self.spec_project=nn.Sequential(nn.Linear(width,width*2),nn.GELU(),nn.Linear(width*2,width))
            self.graph_project=nn.Sequential(nn.Linear(width,width*2),nn.GELU(),nn.Linear(width*2,width))
            self.log_scale=nn.Parameter(torch.tensor(2.3))

    def encode_spectrum(self, peaks, peak_mask, metadata):
        m=peaks[...,0].double(); loss=(metadata[:,0,None].double()*1000-m).clamp(min=0)
        pm=m[...,None]*self.frequency; pl=loss[...,None]*self.frequency
        intensity=peaks[...,1].float()
        features=torch.cat([pm.sin().float(),pm.cos().float(),pl.sin().float(),pl.cos().float(),
                            intensity.sqrt()[...,None],torch.log1p(100*intensity)[...,None],
                            (m/1000).float()[...,None],(loss/1000).float()[...,None]],-1)
        meta=self.meta_embed(metadata[:,:4].float())+self.instrument(metadata[:,4].long())+self.adduct(metadata[:,5].long())
        x=(self.peak_embed(features)+meta[:,None,:])*peak_mask[...,None]
        for layer in self.spec_layers: x=layer(x,peak_mask)
        return x

    def encode_graph(self, atoms, atom_mask, distance, bonds):
        x=(self.atom_number(atoms[...,0].long())+self.atom_embed(atoms[...,1:]))*atom_mask[...,None]
        bias=(self.distance_bias(distance.long())+self.bond_bias(bonds.long())).permute(0,3,1,2)
        for layer in self.graph_layers: x=layer(x,atom_mask,bias)
        return x

    def forward(self, peaks, peak_mask, metadata, atoms, atom_mask, distance, bonds):
        # A query is encoded once; its K candidates share those initial tokens.
        b,k,n,_=atoms.shape
        spec=self.encode_spectrum(peaks,peak_mask,metadata)
        graph=self.encode_graph(atoms.flatten(0,1),atom_mask.flatten(0,1),
                                distance.flatten(0,1),bonds.flatten(0,1))
        spec=spec[:,None,:,:].expand(-1,k,-1,-1).reshape(b*k,spec.shape[1],self.width)
        sm=peak_mask[:,None,:].expand(-1,k,-1).reshape(b*k,-1)
        gm=atom_mask.flatten(0,1)
        if self.kind=='cross':
            for sl,gl in zip(self.spec_cross,self.graph_cross):
                previous_spec=spec; previous_graph=graph
                spec=sl(previous_spec,sm,context=previous_graph,context_mask=gm)
                graph=gl(previous_graph,gm,context=previous_spec,context_mask=sm)
        sp=spec.sum(1)/sm.sum(1,keepdim=True).clamp(min=1)
        gp=graph.sum(1)/gm.sum(1,keepdim=True).clamp(min=1)
        if self.kind=='cross':
            result=self.score_head(torch.cat([sp,gp,sp*gp,(sp-gp).abs()],-1)).flatten()
        else:
            result=(F.normalize(self.spec_project(sp),dim=-1)*F.normalize(self.graph_project(gp),dim=-1)).sum(-1)*self.log_scale.exp().clamp(max=100)
        return result.reshape(b,k)
