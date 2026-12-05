"""Claude 2-12: CPU unit tests for cas9_mt_lib (tiny tensors) + the LambdaLR per-group behaviour used in cas9_pilot_cont.py."""
import math, torch, torch.nn as nn
import cas9_mt_lib as M
torch.manual_seed(0)
x = torch.zeros(64, 100)
assert M.mol_noise(x, 0.0, 1) is x                                   # default: identity, same object
a, b, c = M.mol_noise(x, 0.05, 7), M.mol_noise(x, 0.05, 7), M.mol_noise(x, 0.05, 8)
assert torch.equal(a, b) and not torch.equal(a, c)                   # deterministic per seed (DDP-consistent), varies across seeds
assert abs(a.std().item() - 0.05) < 0.005 and abs(a.mean().item()) < 0.005
assert torch.equal(x, torch.zeros(64, 100))                          # input not modified in place
class T(nn.Module):
    def __init__(s):
        super().__init__(); s.mol_in = nn.Linear(4, 4); s.mol_res = nn.Sequential(nn.Linear(4, 4)); s.mol_out = nn.Linear(4, 2); s.spec_enc = nn.Linear(4, 4); s.logit_scale = nn.Parameter(torch.zeros(()))
m = T()
assert M.param_groups(m, 1e-3, 1.0) is None
g = M.param_groups(m, 1e-3, 0.1)
assert len(g[1]['params']) == 6 and len(g[0]['params']) == 3 and g[1]['lr'] == 1e-4 and g[0]['lr'] == 1e-3
opt = torch.optim.AdamW(g, lr=1e-3, weight_decay=0.05, betas=(0.9, 0.98))
sch = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: 0.5)
opt.step(); sch.step()
assert abs(opt.param_groups[0]['lr'] - 5e-4) < 1e-12 and abs(opt.param_groups[1]['lr'] - 5e-5) < 1e-12   # ratio kept by the scheduler
print('cas9_mt_lib tests OK')
