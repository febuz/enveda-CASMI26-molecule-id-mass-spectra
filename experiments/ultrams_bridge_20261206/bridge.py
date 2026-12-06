"""Candidate-relative embedding features; no rankings, truth, downloads or model fit."""
import numpy as np

FEATURES=('ultra_ice_cosine','ultra_gl_cosine','ultra_forward_mean','ultra_forward_disagreement',
          'ultra_ice_gl_cosine','ultra_ice_available','ultra_gl_available')
CHECKPOINT_SHA256='33fee6cde5e9847b011cb0ff1ca7c3c621db95990c0b2730597f6f434e795d36'
MODEL_REVISION='ecf8d5280f63cf068f8bd938761ab45d860b4e99'


def normalized_rows(vectors):
    arr=np.asarray(vectors,dtype=np.float64)
    if arr.ndim!=2:raise ValueError('Expected embedding matrix [N,D]')
    norms=np.linalg.norm(arr,axis=1)
    valid=np.isfinite(arr).all(axis=1)&np.isfinite(norms)&(norms>1e-12)
    out=np.zeros_like(arr);out[valid]=arr[valid]/norms[valid,None]
    return out,valid


def candidate_embedding_features(query,candidate_keys,ice,gl,*,query_sha,ice_sha,gl_sha):
    """All embeddings must come from the same exact checkpoint and representation.

    ICE and GL rows are aligned to candidate_keys. Missing vectors are zero or NaN;
    their similarities remain NaN, with separate availability flags. Labels absent.
    """
    if not(query_sha==ice_sha==gl_sha==CHECKPOINT_SHA256):raise ValueError('Mixed or unreviewed checkpoints')
    if len(set(candidate_keys))!=len(candidate_keys):raise ValueError('Candidate keys must be unique')
    q=np.asarray(query,dtype=np.float64)
    if q.ndim!=1:raise ValueError('Expected one query embedding')
    qn,qvalid=normalized_rows(q[None,:])
    iv,ivalid=normalized_rows(ice);gv,gvalid=normalized_rows(gl)
    if iv.shape!=gv.shape or iv.shape!=(len(candidate_keys),len(q)):raise ValueError('Candidate/vector alignment differs')
    ivalid=ivalid & qvalid[0];gvalid=gvalid & qvalid[0]
    ic=np.full(len(candidate_keys),np.nan);gc=ic.copy();agreement=ic.copy()
    ic[ivalid]=np.clip(iv[ivalid]@qn[0],-1,1);gc[gvalid]=np.clip(gv[gvalid]@qn[0],-1,1)
    both=ivalid&gvalid;agreement[both]=np.clip(np.sum(iv[both]*gv[both],axis=1),-1,1)
    count=ivalid.astype(int)+gvalid.astype(int)
    mean=np.full(len(candidate_keys),np.nan);present=count>0
    mean[present]=(np.nan_to_num(ic)[present]+np.nan_to_num(gc)[present])/count[present]
    disagreement=np.full(len(candidate_keys),np.nan);disagreement[both]=np.abs(ic[both]-gc[both])
    result=np.column_stack([ic,gc,mean,disagreement,agreement,ivalid.astype(float),gvalid.astype(float)])
    assert result.shape==(len(candidate_keys),len(FEATURES))
    return result
