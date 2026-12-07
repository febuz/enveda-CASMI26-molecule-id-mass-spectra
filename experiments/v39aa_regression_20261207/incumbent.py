"""Shared reconstruction of the incumbent M2/M3 correction and pinned order.

This is a research repair, not permission to reuse a gate trained on E0.
"""
import math
import numpy as np
import polars as pl


def load_m23(folder):
    m2 = {}
    for r in pl.read_parquet(folder/'m2_enzyme_orthology.parquet').iter_rows(named=True):
        hub=bool(r['is_hub_cofactor']); ne=int(r['n_sprot_enzymes']); sec=float(bool(r['is_secondary_metab_ec']))
        raw=math.tanh(.30*math.log1p(ne)+.35*sec) if not hub else .10
        conf=(.85 if ne>0 else .55) if not hub else .15
        m2[r['ik14']]=raw*conf
    m3 = {}
    for r in pl.read_parquet(folder/'m3_molecule_alphafold.parquet').iter_rows(named=True):
        sq=float(r['max_global_plddt'])/100*(.5+.5*float(r['max_frac_plddt_very_high']))
        pocket=0.
        if r['has_afill_pocket'] and r['min_afill_local_rmsd'] is not None:
            pocket=.35*math.exp(-max(float(r['min_afill_local_rmsd']),0))/(1+.25*max(int(r['min_afill_clash_count'] or 0),0))
        m3[r['ik14']]=min(max(sq*.65+pocket,0.),1.)*(.90 if r['has_afill_pocket'] else .65)
    return m2,m3


def full_baseline(e5, baseline_m1, keys, m2, m3, weight=.28):
    e5=np.asarray(e5,dtype=float); base=np.asarray(baseline_m1,dtype=float)
    assert e5.shape == base.shape == (len(keys),) and np.isfinite(e5).all() and np.isfinite(base).all()
    result=base.copy()
    for index in np.argsort(-e5,kind='stable')[:150]:
        result[index]+=weight*(m2.get(keys[index],0.)+m3.get(keys[index],0.))
    return result


def incumbent_order(keys, incumbent, arm, keep):
    """Keep the actual incumbent's first item when requested, not another proxy.

    Input order is the deployment's stable candidate order. Metadata/stereo
    payloads travel by row indices; official metric dedup happens afterwards.
    """
    incumbent=np.asarray(incumbent,dtype=float); arm=np.asarray(arm,dtype=float)
    assert incumbent.shape == arm.shape == (len(keys),)
    assert np.isfinite(incumbent).all() and np.isfinite(arm).all()
    order=np.argsort(-arm,kind='stable')
    if keep and len(keys):
        best=int(np.argmax(incumbent));order=np.r_[best,order[order!=best]]
    return order


def assert_feature_parity(reference, replay, features, keys=('view','metric_key'), atol=1e-6):
    """Block deployment when source-identical query/candidate replay differs.

    This checks actual paired numeric outputs, not medians or an unverified
    metadata flag. Caller must retain the query/source/recipe hashes alongside it.
    """
    if not features or reference.height == 0 or replay.height == 0:
        raise ValueError('empty parity evidence')
    keys=list(keys)
    for frame in (reference,replay):
        if set(keys+list(features))-set(frame.columns):raise ValueError('missing parity columns')
        if frame.select(pl.struct(keys).n_unique()).item()!=frame.height:raise ValueError('duplicate parity pairs')
    right=replay.select(keys+[pl.col(c).alias(c+'__replay') for c in features])
    pairs=reference.select(keys+list(features)).join(right,on=keys,how='full',coalesce=True,validate='1:1')
    if pairs.height!=reference.height or pairs.height!=replay.height:raise ValueError('unmatched parity pairs')
    errors={}
    for name in features:
        a=pairs[name].to_numpy().astype(float);b=pairs[name+'__replay'].to_numpy().astype(float)
        if not np.array_equal(np.isnan(a),np.isnan(b)):raise ValueError('availability mismatch: '+name)
        if np.isinf(a).any() or np.isinf(b).any():raise ValueError('infinite feature: '+name)
        valid=np.isfinite(a);error=float(np.max(np.abs(a[valid]-b[valid]))) if valid.any() else 0.
        if error>atol:raise ValueError('numeric parity failure: '+name)
        errors[name]=error
    return {'status':'PASS','pairs':pairs.height,'feature_max_abs':errors,'atol':atol}
