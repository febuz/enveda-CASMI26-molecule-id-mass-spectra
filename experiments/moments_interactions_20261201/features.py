"""Label-free GPU feature blocks; no identity labels or pathway answers as inputs."""
from __future__ import annotations
import itertools
import torch


def weighted_moments(values, intensities):
    """Population descriptors of each measured spectrum, not unbiased sample estimators."""
    valid = torch.isfinite(values) & torch.isfinite(intensities) & (intensities > 0)
    x = torch.where(valid, values, 0).double()
    w = torch.where(valid, intensities, 0).double()
    total = w.sum(-1, keepdim=True)
    w = w / total.clamp_min(1e-30)
    mean = (w*x).sum(-1, keepdim=True)
    centered = x-mean
    variance = (w*centered.square()).sum(-1, keepdim=True)
    degenerate = (variance <= 1e-16) | (total <= 0)
    z = torch.where(valid & ~degenerate, centered/variance.sqrt().clamp_min(1e-8), 0)
    clipped = (valid & (z.abs() > 8)).sum(-1, keepdim=True).double()
    z = z.clamp(-8,8)
    powers = [(w*z.pow(k)).sum(-1, keepdim=True) for k in range(3,7)]
    powers[1] = torch.where(degenerate, 0, powers[1]-3)  # Fisher excess, winsorized at |z|=8
    neff = torch.where(total > 0, 1/w.square().sum(-1,keepdim=True).clamp_min(1e-30), 0)
    entropy = -(w*torch.log(w.clamp_min(1e-30))).sum(-1,keepdim=True)
    output = torch.cat([mean,variance.sqrt(),*powers,neff,entropy,
                        degenerate.double(),clipped],-1)
    return output.float(), ['mean','std','skew','excess_kurtosis','moment5','moment6',
                           'effective_peaks','entropy','degenerate','clipped_z_count']


def spectrum_features(mz, intensity, precursor):
    """All quantities are measured query inputs; do not use hidden neutral truth mass."""
    assert mz.shape == intensity.shape and precursor.shape == mz.shape[:-1]
    valid = torch.isfinite(precursor) & (precursor > 0)
    mz = torch.where(valid[...,None],mz,torch.nan)
    ratio = mz / precursor[...,None].clamp_min(1e-8)
    loss = 1-ratio
    mass_defect = mz-torch.round(mz)
    blocks,names=[],[]
    for tag,values in [('relative_mz',ratio),('neutral_loss',loss),('mass_defect',mass_defect)]:
        block,fields=weighted_moments(values,intensity)
        blocks.append(block); names += [tag+'_'+n for n in fields]
    # Mixed central moments describe m/z-intensity association with uniform peak weights.
    positive = torch.isfinite(ratio) & torch.isfinite(intensity) & (intensity > 0)
    a=torch.where(positive,ratio,0).double(); b=torch.where(positive,torch.log1p(intensity.clamp_min(0)),0).double()
    w=positive.double(); w=w/w.sum(-1,keepdim=True).clamp_min(1)
    za=(a-(w*a).sum(-1,keepdim=True)); zb=(b-(w*b).sum(-1,keepdim=True))
    za=(za/(w*za.square()).sum(-1,keepdim=True).sqrt().clamp_min(1e-8)).clamp(-8,8)
    zb=(zb/(w*zb.square()).sum(-1,keepdim=True).sqrt().clamp_min(1e-8)).clamp(-8,8)
    for p,q in [(1,1),(2,1),(1,2),(2,2),(3,1),(1,3)]:
        blocks.append((w*za.pow(p)*zb.pow(q)).sum(-1,keepdim=True).float())
        names.append(f'mz_log_intensity_mixed_{p}{q}')
    blocks.append((~valid).float()[...,None]);names.append('precursor_missing')
    return torch.cat(blocks,-1),names


def interaction_features(scores, context, context_names):
    """Per-query candidate scores [Q,C,D], measured context [Q,F]. Label-free."""
    assert scores.ndim == 3 and context.ndim == 2 and len(context_names)==context.shape[-1]
    assert scores.shape[0] == context.shape[0]
    finite=torch.isfinite(scores); x=torch.where(finite,scores,0).double()
    n=finite.sum(1,keepdim=True).clamp_min(1)
    mean=x.sum(1,keepdim=True)/n
    centered=torch.where(finite,x-mean,0)
    std=(centered.square().sum(1,keepdim=True)/n).sqrt()
    z=torch.where(finite,centered/std.clamp_min(1e-8),0).float().clamp(-8,8)
    blocks=[z,(~finite).float()];names=[f'z{j}' for j in range(scores.shape[-1])]+[f'missing{j}' for j in range(scores.shape[-1])]
    # Standardized Hermite-style terms, not orthogonal under arbitrary score distributions.
    for order,values in [(2,z.square()-1),(3,z.pow(3)-3*z)]:
        blocks.append(values);names += [f'h{order}_{j}' for j in range(z.shape[-1])]
    for i,j in itertools.combinations(range(z.shape[-1]),2):
        blocks.append((z[...,i]*z[...,j])[...,None]);names.append(f'pair_{i}_{j}')
    if z.shape[-1]>=3:
        blocks.append(z[...,:3].prod(-1,keepdim=True));names.append('triple_0_1_2')
    # Score distribution shape modulates candidate evidence; context alone cannot reorder candidates.
    for k in [3,4]:
        shape=(z.double().pow(k)*finite).sum(1,keepdim=True)/n
        if k==4: shape=shape-3
        blocks.append(z*shape.float());names += [f'z{j}_scoremoment{k}' for j in range(z.shape[-1])]
    selected=[i for i,n in enumerate(context_names) if n in [
        'relative_mz_skew','relative_mz_excess_kurtosis','mass_defect_skew',
        'relative_mz_entropy','relative_mz_effective_peaks','mz_log_intensity_mixed_22']]
    for i in selected:
        c=torch.nan_to_num(context[:,i],nan=0.,posinf=0.,neginf=0.).clamp(-50,50)[:,None,None]
        blocks.append(z*c);names += [f'z{j}_x_{context_names[i]}' for j in range(z.shape[-1])]
    result=torch.cat(blocks,-1)
    assert len(names)==result.shape[-1] and result.shape[-1]<=256
    return result,names
