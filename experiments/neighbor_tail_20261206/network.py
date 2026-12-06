"""Label-blind bounded spectral-neighbor evidence. No truth, fitting or network I/O."""
from dataclasses import dataclass
import numpy as np


@dataclass(frozen=True)
class Spectrum:
    mz: np.ndarray
    intensity: np.ndarray
    precursor: float
    channel: str


def prepare_spectrum(mz, intensity, precursor, channel):
    m=np.asarray(mz,dtype=np.float64);v=np.asarray(intensity,dtype=np.float64)
    if m.ndim!=1 or v.shape!=m.shape:raise ValueError('Peak arrays must have matching 1D shape')
    if not np.isfinite(precursor) or precursor<=0:raise ValueError('Invalid precursor')
    keep=np.isfinite(m)&np.isfinite(v)&(m>0)&(v>0)&(m<precursor-1.5)
    m=m[keep];v=v[keep]
    order=np.lexsort((m,-v))[:128];m=m[order];v=v[order]
    # Collapse duplicate m/z values to one strongest peak before matching.
    order=np.lexsort((-v,m));m=m[order];v=v[order]
    first=np.r_[True,np.diff(m)!=0] if len(m) else np.array([],dtype=bool)
    m=m[first];v=np.sqrt(v[first]);norm=np.linalg.norm(v)
    if norm:v=v/norm
    return Spectrum(m,v,float(precursor),str(channel))


def modified_cosine(left,right):
    if left.channel!=right.channel or not left.channel or not len(left.mz) or not len(right.mz):return 0.,0
    shift=left.precursor-right.precursor
    pairs={}
    for i,m in enumerate(left.mz):
        for offset in (0.,shift):
            target=m-offset
            lo=np.searchsorted(right.mz,target-.02,side='left')
            hi=np.searchsorted(right.mz,target+.02,side='right')
            for j in range(lo,hi):pairs[(i,j)]=float(left.intensity[i]*right.intensity[j])
    used_i=set();used_j=set();score=0.;matches=0
    for (i,j),weight in sorted(pairs.items(),key=lambda x:(-x[1],x[0])):
        if i not in used_i and j not in used_j:
            used_i.add(i);used_j.add(j);score+=weight;matches+=1
    return float(np.clip(score,0.,1.)),matches


def build_neighbor_graph(spectra):
    adjacency=[[] for _ in spectra]
    for i in range(len(spectra)):
        for j in range(i+1,len(spectra)):
            score,count=modified_cosine(spectra[i],spectra[j])
            if score>=.6 and count>=6:
                adjacency[i].append((j,score**4,count));adjacency[j].append((i,score**4,count))
    return [sorted(edges,key=lambda e:(-e[1],e[0]))[:5] for edges in adjacency]


def rerank_neighbor_tail(candidate_keys,baseline_scores,fingerprints,adjacency):
    """Return original-row permutations; all evidence comes from frozen original lists."""
    from rdkit import DataStructs
    n=len(candidate_keys)
    if not(len(baseline_scores)==len(adjacency)==n):raise ValueError('Query lengths differ')
    base=[]
    for keys,raw in zip(candidate_keys,baseline_scores):
        score=np.asarray(raw,dtype=np.float64)
        if len(set(keys))!=len(keys) or score.shape!=(len(keys),) or not np.isfinite(score).all():
            raise ValueError('Candidates must be unique and scores finite')
        base.append(np.lexsort((np.asarray(keys,dtype=str),-score)))
    # Do not let malformed self edges, duplicate edges or invalid weights feed back.
    for i,edges in enumerate(adjacency):
        if len(edges)>5 or len({e[0] for e in edges})!=len(edges):raise ValueError('Invalid neighbor count')
        for j,w,count in edges:
            if j==i or j<0 or j>=n or not np.isfinite(w) or not 0<w<=1 or count<6:
                raise ValueError('Invalid spectral neighbor')
    orders=[];audit=[]
    for i,(keys,raw,order) in enumerate(zip(candidate_keys,baseline_scores,base)):
        top=order[:25];usable=[]
        if not all(fingerprints.get(keys[k]) is not None for k in top):
            orders.append(order.copy());audit.append({'reason':'missing_target_chemistry','used_neighbors':0});continue
        for j,w,_ in adjacency[i]:
            anchors=[(candidate_keys[j][k],1./(r+1)) for r,k in enumerate(base[j][:5])]
            if anchors and all(fingerprints.get(key) is not None for key,_ in anchors):usable.append((anchors,w))
        if not usable or len(top)<=2:
            orders.append(order.copy());audit.append({'reason':'no_usable_neighbor','used_neighbors':0});continue
        support=np.zeros(len(top));denom=sum(w for _,w in usable)
        for anchors,w in usable:
            anchor_fp=[fingerprints[key] for key,_ in anchors];rr=np.array([v for _,v in anchors])
            for t,k in enumerate(top):
                sim=np.asarray(DataStructs.BulkTanimotoSimilarity(fingerprints[keys[k]],anchor_fp))
                support[t]+=w*float(np.max(sim*rr))/denom
        raw=np.asarray(raw,dtype=np.float64);sd=raw.std()
        if sd<=1e-12:
            orders.append(order.copy());audit.append({'reason':'degenerate_scores','used_neighbors':len(usable)});continue
        adjusted=(raw[top]-raw.mean())/sd+.25*support
        tail=np.argsort(-adjusted[2:],kind='stable')+2
        result=np.r_[top[:2],top[tail],order[25:]]
        assert np.array_equal(result[:2],order[:2]) and set(result)==set(order)
        orders.append(result);audit.append({'reason':'scored','used_neighbors':len(usable),'support_max':float(support.max()),
            'positions_changed':int(np.sum(result!=order))})
    return orders,audit
