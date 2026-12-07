"""Deterministic bounded-memory Search retrieval with explicit context masks."""
from dataclasses import dataclass
import re
import numpy as np

@dataclass(frozen=True)
class SpectrumContext:
    polarity: str|None
    adduct: str|None


def normalized_context(polarity, adduct):
    p=str(polarity or '').strip().lower()
    p={'positive':'+','pos':'+','+':'+','negative':'-','neg':'-','-':'-'}.get(p)
    a=re.sub(r'\s+','',str(adduct or '')) or None
    inferred=re.search(r'\](?:\d+)?([+-])$',a or '')
    if p is not None and inferred and p!=inferred.group(1):
        raise ValueError('contradictory polarity/adduct')
    return SpectrumContext(p,a)


def eligible(context, library_polarity, library_adduct, policy):
    p=np.asarray(library_polarity);a=np.asarray(library_adduct)
    if p.ndim!=1 or a.shape!=p.shape:raise ValueError('library metadata shape')
    if policy=='unfiltered':return np.ones(len(p),dtype=bool),None
    if policy not in ('mode','mode_adduct'):raise ValueError('unknown policy')
    if context.polarity is None:return np.zeros(len(p),dtype=bool),'unknown_query_polarity'
    mask=p==context.polarity
    if policy=='mode_adduct':
        if context.adduct is None:return np.zeros(len(p),dtype=bool),'unknown_query_adduct'
        mask &= a==context.adduct
    return mask,None


def merge_topk(old_scores, old_rows, new_scores, new_rows, k):
    scores=np.r_[old_scores,np.asarray(new_scores,dtype=np.float32)]
    rows=np.r_[old_rows,np.asarray(new_rows,dtype=np.int64)]
    good=np.isfinite(scores);scores,rows=scores[good],rows[good]
    order=np.lexsort((rows,-scores))[:k]
    return scores[order],rows[order]


def retrieve(queries, chunks, contexts, policies=('unfiltered','mode','mode_adduct'), k=256):
    """chunks yield(row_ids, vectors, normalized_polarity, normalized_adduct).

    Source row IDs must be unique across chunks. No labels or molecular keys
    are accepted by the retrieval routine. Missing metadata never creates a match.
    """
    q=np.asarray(queries,dtype=np.float32)
    if q.ndim!=2 or len(contexts)!=len(q) or not np.isfinite(q).all() or k<1:raise ValueError('query schema')
    if len(set(policies))!=len(policies):raise ValueError('duplicate policies')
    state={p:[(np.empty(0,np.float32),np.empty(0,np.int64)) for _ in contexts] for p in policies}
    reasons={p:[None]*len(contexts) for p in policies};seen=set()
    for row_ids,vectors,lp,la in chunks:
        ids=np.asarray(row_ids,dtype=np.int64);v=np.asarray(vectors,dtype=np.float32)
        if ids.ndim!=1 or v.shape!=(len(ids),q.shape[1]) or not np.isfinite(v).all():raise ValueError('library vector schema')
        current=set(ids.tolist())
        if len(current)!=len(ids) or seen.intersection(current):raise ValueError('duplicate source rows')
        seen.update(current)
        similarities=q@v.T
        for policy in policies:
            for i,c in enumerate(contexts):
                mask,reason=eligible(c,lp,la,policy);reasons[policy][i]=reason
                old_s,old_i=state[policy][i]
                state[policy][i]=merge_topk(old_s,old_i,similarities[i,mask],ids[mask],k)
    return {'neighbors':state,'missing_reasons':reasons,'library_rows':len(seen)}


def transfer_scores(candidate_bits, neighbor_bits, similarities, temperature=.02):
    c=np.asarray(candidate_bits,dtype=np.float32);n=np.asarray(neighbor_bits,dtype=np.float32);s=np.asarray(similarities,dtype=np.float32)
    if c.ndim!=2 or n.ndim!=2 or c.shape[1]!=n.shape[1] or s.shape!=(len(n),) or temperature<=0:
        raise ValueError('transfer schema')
    if not len(n):return np.full(len(c),np.nan,dtype=np.float32)
    if not np.isfinite(s).all() or not np.isin(c,[0,1]).all() or not np.isin(n,[0,1]).all():raise ValueError('invalid transfer values')
    weights=np.exp((s-s.max())/temperature);weights/=weights.sum()
    inter=c@n.T;denom=c.sum(1)[:,None]+n.sum(1)[None,:]-inter
    tan=inter/np.maximum(denom,1)
    return (tan@weights).astype(np.float32)
