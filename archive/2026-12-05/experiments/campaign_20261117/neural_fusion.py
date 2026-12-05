"""Frozen, label-free fusion shared by selection, confirmation and inference."""
import numpy as np


def rrf(values,available=None):
    values=np.asarray(values,float)
    valid=np.isfinite(values) if available is None else (np.asarray(available,bool)&np.isfinite(values))
    result=np.zeros(len(values),float);ids=np.flatnonzero(valid)
    ids=ids[np.argsort(-values[ids],kind='stable')]
    result[ids]=1/(10+np.arange(1,len(ids)+1))
    return result


def fused_scores(base,soft,loglik,available,meta,selection):
    base=np.asarray(base,float);available=np.asarray(available,bool)
    wm=float(selection['mist_weight']);ws=float(selection['synapse_weight'])
    if not available.any():wm=0.
    neural=soft if selection['mist_metric']=='soft' else loglik
    return (1-wm-ws)*rrf(base)+wm*rrf(neural,available)+ws*rrf(meta)


def configuration_grid():
    configs=[{'mist_metric':'soft','mist_weight':0.,'synapse_weight':0.}]
    for metric in ['soft','loglik']:
        for wm,ws in [(0.25,0.),(.5,0.),(.75,0.),(1.,0.),(.25,.25),(.5,.25),(.25,.5),(.5,.5)]:
            configs.append({'mist_metric':metric,'mist_weight':wm,'synapse_weight':ws})
    for ws in [.25,.5,.75,1.]:
        configs.append({'mist_metric':'soft','mist_weight':0.,'synapse_weight':ws})
    return configs


def metrics(values):
    v=np.asarray(values,float)
    return {'mrr25':float(v.mean()),'top1':float((v==1).mean()),
            'top5':float((v>=.2).mean()),'top25':float((v>=.04).mean()),'molecules':len(v)}
