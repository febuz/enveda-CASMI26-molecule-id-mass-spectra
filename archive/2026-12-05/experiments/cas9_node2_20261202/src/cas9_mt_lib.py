"""Claude 2-12: helpers for arm MT (molecule-tower regularisation). Pure functions, unit-tested on CPU in test_cas9_mt_lib.py.
Both are no-ops with the defaults (noise 0, lr multiplier 1.0), so cas9_pilot_cont.py behaves exactly as before unless the env flags are set."""
import torch

MOL_PREFIXES = ('mol_in.', 'mol_res.', 'mol_out.')   # molecule tower of CAS9 (cas9_pilot_cont.py class CAS9)


def mol_noise(x, std, seed):
    """Add N(0, std^2) noise to the molecule feature matrix x (training only). The generator is seeded so every DDP rank draws the same noise
    for the same (epoch, batch); the sharded CLIP objective stays rank-consistent (same reason as CL.fp_bit_dropout)."""
    if std <= 0:
        return x
    g = torch.Generator(device=x.device); g.manual_seed(int(seed))
    return x + std * torch.randn(x.shape, generator=g, device=x.device, dtype=x.dtype)


def param_groups(model, base_lr, mol_mult):
    """Two AdamW groups: molecule tower at base_lr*mol_mult, everything else at base_lr. Returns None when mol_mult == 1 (caller keeps the single group)."""
    if mol_mult == 1.0:
        return None
    mol = [p for n, p in model.named_parameters() if n.startswith(MOL_PREFIXES)]
    rest = [p for n, p in model.named_parameters() if not n.startswith(MOL_PREFIXES)]
    assert mol and rest and len(mol) + len(rest) == len(list(model.parameters()))
    return [{'params': rest, 'lr': base_lr}, {'params': mol, 'lr': base_lr * mol_mult}]
