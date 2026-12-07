"""U-head model (shared by ums_head_train.py, ums_pool_test.py and the Kaggle channel). ResBlock is the CAS9 block, passed in."""
import math, torch
from torch import nn
import torch.nn.functional as F


def make_uhead(meta_dim, mol_dim, nbits_fp, ResBlock, w=1024, mol_w=1024, emb=512, ums_dim=1024):
    class UHead(nn.Module):
        def __init__(self):
            super().__init__()
            self.spec_in = nn.Sequential(nn.LayerNorm(ums_dim + meta_dim), nn.Linear(ums_dim + meta_dim, w), nn.GELU())
            self.spec_res = nn.Sequential(ResBlock(w, 0.1), ResBlock(w, 0.1))
            self.spec_out = nn.Sequential(nn.LayerNorm(w), nn.Linear(w, emb))
            self.fp_head = nn.Sequential(nn.Linear(w, 2048), nn.GELU(), nn.Linear(2048, nbits_fp))
            self.mol_in = nn.Sequential(nn.Linear(mol_dim, mol_w), nn.GELU(), nn.LayerNorm(mol_w), nn.Dropout(0.1))
            self.mol_res = nn.Sequential(ResBlock(mol_w, 0.1), ResBlock(mol_w, 0.1))
            self.mol_out = nn.Sequential(nn.LayerNorm(mol_w), nn.Linear(mol_w, emb))
            self.logit_scale = nn.Parameter(torch.tensor(math.log(14.0)))

        def encode_uspec(self, e, meta, with_fp=False):
            h = self.spec_res(self.spec_in(torch.cat([e.float(), meta.float()], 1)))
            z = F.normalize(self.spec_out(h).float(), dim=-1, eps=1e-6)
            return (z, self.fp_head(h)) if with_fp else z

        def encode_mol(self, x):
            return F.normalize(self.mol_out(self.mol_res(self.mol_in(x))).float(), dim=-1, eps=1e-6)
    return UHead()
