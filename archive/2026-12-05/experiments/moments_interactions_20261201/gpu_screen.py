"""Bounded real-panel identity OOF screening. Exploratory, not an official score."""
from __future__ import annotations
import hashlib,json,time,sys
from pathlib import Path
import numpy as np
import torch
sys.path.insert(0,'/content')
from features import spectrum_features,interaction_features,weighted_moments


def rank_metrics(base, score, label, mask, candidates):
    rr=[]
    for i in range(len(score)):
        valid=np.flatnonzero(mask[i]);order=valid[np.lexsort((candidates[i,valid],-score[i,valid]))]
        at=np.flatnonzero(label[i,order]);rank=int(at[0])+1 if len(at) else 100000
        rr.append(1/rank if rank<=25 else 0.)
    return np.array(rr)


def fit_pairs(X, base, label, mask, rows):
    differences=[]
    for i in rows:
        pos=np.flatnonzero(label[i]&mask[i]); neg=np.flatnonzero(~label[i]&mask[i])
        neg=neg[np.argsort(-base[i,neg],kind='stable')[:25]]
        if len(pos) and len(neg): differences.append(X[i,pos[0]]-X[i,neg])
    assert differences,'No positive training pairs'
    # Each query has equal total weight, even with different numbers of negatives.
    weights=torch.cat([torch.full((len(d),),1/len(d),device=X.device) for d in differences])
    design=torch.cat(differences).float();scale=design.square().mean(0).sqrt().clamp_min(.05)
    design=design/scale
    coefficient=torch.zeros(X.shape[-1],device=X.device,requires_grad=True)
    optimizer=torch.optim.Adam([coefficient],lr=.03)
    for _ in range(160):
        optimizer.zero_grad(); loss=(torch.nn.functional.softplus(-(design@coefficient))*weights).sum()/weights.sum()+.1*coefficient.square().sum()
        assert torch.isfinite(loss);loss.backward();optimizer.step()
    return coefficient.detach()/scale


def score_delta(X, coefficient, base, mask, dmax, candidates):
    with torch.no_grad(): response=(X@coefficient).cpu().numpy()
    result=base.copy()
    for i in range(len(base)):
        valid=np.flatnonzero(mask[i]); scale=np.std(base[i,valid]); correction=.1*np.tanh(response[i,valid])*scale
        result[i,valid]+=correction
        first=valid[np.lexsort((candidates[i,valid],-base[i,valid]))[0]]
        if dmax[i,first]>=.7:
            result[i,first]=base[i,first]
            other=valid[valid!=first]; result[i,other]=np.minimum(result[i,other],np.nextafter(base[i,first],-np.inf))
    return result


def summarize(base_rr, rr, identity):
    unique=sorted(set(identity));differences=np.array([(rr-base_rr)[identity==k].mean() for k in unique])
    rng=np.random.default_rng(20261201)
    # Identity macro metric and identity-clustered bootstrap, equal identity weighting.
    boot=np.array([rng.choice(differences,len(differences),replace=True).mean() for _ in range(1000)])
    return {'queries':len(rr),'identities':len(unique),'query_mrr25':float(rr.mean()),'query_baseline_mrr25':float(base_rr.mean()),
        'query_delta':float((rr-base_rr).mean()),'identity_macro_delta':float(differences.mean()),'identity_bootstrap90':[float(np.quantile(boot,.05)),float(np.quantile(boot,.95))]}


def main():
    start=time.monotonic();torch.manual_seed(20261201);torch.set_num_threads(2)
    assert torch.cuda.is_available(),'A real allocated CUDA GPU is required'
    path=Path('/content/screen.npz');data=np.load(path,allow_pickle=False)
    device='cuda'; to=lambda key:torch.as_tensor(data[key],device=device)
    ctx,ctxnames=spectrum_features(to('mz'),to('intensity'),to('precursor'))
    X,names=interaction_features(to('scores'),ctx,ctxnames)
    cpu_ctx,_=spectrum_features(torch.as_tensor(data['mz']),torch.as_tensor(data['intensity']),torch.as_tensor(data['precursor']))
    cpu_X,_=interaction_features(torch.as_tensor(data['scores']),cpu_ctx,ctxnames)
    parity=float((X.cpu()-cpu_X).abs().max());assert parity<2e-4,parity
    # Primitive invariance checks execute on the allocated GPU.
    perm=torch.arange(to('mz').shape[-1]-1,-1,-1,device=device)
    perm_ctx,_=spectrum_features(to('mz')[:,perm],to('intensity')[:,perm],to('precursor'))
    assert torch.allclose(ctx,perm_ctx,atol=2e-4,rtol=2e-5)
    # Weighted distribution descriptors (not log-intensity mixed moments) are scale invariant.
    f,_=weighted_moments(to('mz'),to('intensity'));g,_=weighted_moments(to('mz'),to('intensity')*17)
    assert torch.allclose(f,g,atol=2e-4,rtol=2e-5)
    empty,_=weighted_moments(torch.full((2,8),torch.nan,device=device),torch.zeros((2,8),device=device));assert torch.isfinite(empty).all()
    constant,_=weighted_moments(torch.ones((2,8),device=device),torch.ones((2,8),device=device));assert torch.isfinite(constant).all()
    b=data['baseline'].astype(np.float64);label=data['label'];mask=data['mask'];keys=data['keys'];candidates=data['candidates'];fold=data['fold'];train=data['is_train'];dmax=data['scores'][...,2]
    assert not set(keys[train])&set(keys[~train]);assert set(fold)<=set(range(3))
    base_rr=rank_metrics(b,b,label,mask,candidates)
    arms={'linear_channels':list(range(6)), 'higher_score_interactions':[j for j,n in enumerate(names) if '_x_' not in n], 'spectrum_conditioned':list(range(len(names)))}
    reports={};models={}
    for arm,columns in arms.items():
        design=X[...,columns];prediction=b.copy();coefficients=[]
        for k in range(3):
            fit=np.flatnonzero(train&(fold!=k));test=np.flatnonzero(train&(fold==k))
            assert not set(keys[fit])&set(keys[test])
            coefficient=fit_pairs(design,b,label,mask,fit);coefficients.append(coefficient.cpu().tolist())
            prediction[test]=score_delta(design[test],coefficient,b[test],mask[test],dmax[test],candidates[test])
        rr=rank_metrics(b,prediction,label,mask,candidates)
        reports[arm]={'features':len(columns),'identity_oof':summarize(base_rr[train],rr[train],keys[train])}
        coefficient=fit_pairs(design,b,label,mask,np.flatnonzero(train))
        test=np.flatnonzero(~train);prediction[test]=score_delta(design[test],coefficient,b[test],mask[test],dmax[test],candidates[test])
        rr=rank_metrics(b,prediction,label,mask,candidates)
        reports[arm]['reused_dev_diagnostic']=summarize(base_rr[test],rr[test],keys[test])
        models[arm]={'columns':columns,'coefficient':coefficient.cpu().tolist(),'oof_coefficients':coefficients}
        print(json.dumps({'arm':arm,**reports[arm]}),flush=True)
    # Negative control: permute complete score-feature vectors within each candidate pool,
    # retaining the spectrum context and baseline; retrain with the same folds.
    rng=np.random.default_rng(20261201); shuffled=X.clone()
    for i in range(len(mask)):
        ix=np.flatnonzero(mask[i]);shuffled[i,ix]=X[i,rng.permutation(ix)]
    prediction=b.copy()
    for k in range(3):
        fit=np.flatnonzero(train&(fold!=k));test=np.flatnonzero(train&(fold==k))
        coefficient=fit_pairs(shuffled,b,label,mask,fit)
        prediction[test]=score_delta(shuffled[test],coefficient,b[test],mask[test],dmax[test],candidates[test])
    rr=rank_metrics(b,prediction,label,mask,candidates)
    report={'scope':'exploratory identity-OOF on bounded C1 reconstructed panels; DEV reused, no fresh confirmation',
        'gpu':torch.cuda.get_device_name(0),'torch':torch.__version__,'cuda':torch.version.cuda,'source_sha256':{p:hashlib.sha256(Path('/content',p).read_bytes()).hexdigest() for p in ['features.py','gpu_screen.py']},
        'data_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'feature_names':names,'context_names':ctxnames,'arms':reports,
        'shuffled_control_oof':summarize(base_rr[train],rr[train],keys[train]),'parity_max_abs':parity,
        'invariance_checks':['peak_permutation','weighted_moment_intensity_scale','empty_spectrum','constant_spectrum','CPU_CUDA_feature_parity'],
        'train_identities':len(set(keys[train])),'dev_identities':len(set(keys[~train])),
        'top128_truth_presence':float((label&mask).any(1).mean()),'holdout_opened':False,'official_score':None,'production_ready':False,
        'seconds':time.monotonic()-start,'peak_cuda_bytes':torch.cuda.max_memory_allocated()}
    Path('/content/screen_report.json').write_text(json.dumps(report,indent=2)+'\n')
    Path('/content/screen_model.json').write_text(json.dumps(models,indent=2)+'\n')
    print(json.dumps({'stage':'complete','seconds':report['seconds'],'gpu':report['gpu'],'parity':parity}),flush=True)


if __name__=='__main__':main()
