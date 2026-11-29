"""Small remote functional checks for CAS9 V2 helper math and split grouping."""
import sys

import torch
import torch.nn.functional as F

from cas9_losses import symmetric_multi_positive_info_nce
from cas9_splits import build_family_split, structure_family_key


def main():
    assert 'pandas' not in sys.modules

    # Single-positive reverse NCE must equal ordinary cross-entropy.
    torch.manual_seed(20261129)
    z_m = torch.randn(3, 8, requires_grad=True)
    z_s = torch.randn(3, 8, requires_grad=True)
    scale = torch.tensor(2.5, requires_grad=True)
    labels = torch.arange(3)
    got = symmetric_multi_positive_info_nce(z_m, z_s, labels, scale)
    expected = F.cross_entropy(scale * (z_m.float() @ z_s.float().T), labels)
    assert torch.allclose(got, expected, atol=1e-6, rtol=1e-6)
    got.backward()
    assert torch.isfinite(z_m.grad).all() and torch.isfinite(z_s.grad).all()
    assert torch.isfinite(scale.grad)

    # Multiple spectra for one molecule are positives and still yield finite gradients.
    z_m2 = torch.randn(3, 8, requires_grad=True)
    z_s2 = torch.randn(5, 8, requires_grad=True)
    idx2 = torch.tensor([0, 0, 1, 2, 2])
    loss2 = symmetric_multi_positive_info_nce(z_m2, z_s2, idx2, torch.tensor(3.0))
    assert torch.isfinite(loss2)
    loss2.backward()
    assert torch.isfinite(z_m2.grad).all() and torch.isfinite(z_s2.grad).all()

    # Ring scaffold siblings and acyclic generic-topology siblings stay grouped.
    ring_a = structure_family_key('Cc1ccccc1', 'ring-a')
    ring_b = structure_family_key('Oc1ccccc1', 'ring-b')
    chain_a = structure_family_key('CCO', 'chain-a')
    chain_b = structure_family_key('CCN', 'chain-b')
    branch = structure_family_key('CC(C)O', 'branch')
    assert ring_a[0] == ring_b[0] and ring_a[1] == 'murcko'
    assert chain_a[0] == chain_b[0] and chain_a[1] == 'acyclic_generic_topology'
    assert branch[0] != chain_a[0]

    split = build_family_split(
        ['ring-a', 'ring-b', 'chain-a', 'chain-b', 'branch', 'amide'],
        ['Cc1ccccc1', 'Oc1ccccc1', 'CCO', 'CCN', 'CC(C)O', 'CC(=O)N'],
    )
    assert split['family_by_id']['ring-a'] == split['family_by_id']['ring-b']
    assert split['family_by_id']['chain-a'] == split['family_by_id']['chain-b']
    family_sets = [
        {split['family_by_id'][i] for i in split[name]}
        for name in ('train_ids', 'dev_ids', 'confirm_ids')
    ]
    assert not (family_sets[0] & family_sets[1])
    assert not (family_sets[0] & family_sets[2])
    assert not (family_sets[1] & family_sets[2])
    assert 'pandas' not in sys.modules
    print('CAS9 V2 helper checks PASS: reverse-NCE equivalence, repeated positives, family split; pandas absent')


if __name__ == '__main__':
    main()
