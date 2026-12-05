"""Small, independently testable CAS9 losses. No dataset or pandas dependency."""
import torch


def symmetric_multi_positive_info_nce(z_molecule, z_spectrum, molecule_index, scale):
    """Balanced molecule-to-spectrum supervised InfoNCE.

    `z_molecule` contains one row per unique molecule in the minibatch;
    `molecule_index[i]` identifies the molecule for spectrum row i. All spectra
    belonging to a molecule are positives. The positive logits are averaged per
    molecule, so molecules with more repeated acquisitions are not upweighted.
    """
    if z_molecule.ndim != 2 or z_spectrum.ndim != 2:
        raise ValueError("Embeddings must be rank-2 tensors")
    if z_molecule.shape[1] != z_spectrum.shape[1]:
        raise ValueError("Molecule and spectrum embedding widths must match")
    if molecule_index.ndim != 1 or molecule_index.numel() != z_spectrum.shape[0]:
        raise ValueError("molecule_index must have one entry per spectrum")
    if z_molecule.shape[0] < 1 or z_spectrum.shape[0] < 1:
        raise ValueError("The minibatch must contain at least one molecule and spectrum")

    idx = molecule_index.to(device=z_spectrum.device, dtype=torch.long)
    logits = scale * (z_molecule.float() @ z_spectrum.float().T)
    positive = idx[None, :] == torch.arange(z_molecule.shape[0], device=idx.device)[:, None]
    counts = positive.sum(dim=1)
    mean_positive_logit = logits.masked_fill(~positive, 0.0).sum(dim=1) / counts.clamp_min(1)
    return (torch.logsumexp(logits, dim=1) - mean_positive_logit).mean()
