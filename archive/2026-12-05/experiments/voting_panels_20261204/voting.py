"""Hierarchical family-normalised RRF over an untruncated candidate union.

Input keys must already use the pinned official chemical identity. This module
contains no hidden novelty labels, model fitting or source-licence approval.
Missing rank is missing support, not a measured zero molecular compatibility.
"""
from collections import defaultdict
import math


def rank_councils(model_rankings, model_map, baseline=(), weights=None, k=30):
    if k<=0:raise ValueError('k must be positive')
    weights=weights or {'library':1.,'inverse':1.,'forward':1.}
    if any(not math.isfinite(w) or w<0 for w in weights.values()):raise ValueError('Invalid council weights')
    pool=set(baseline);family_members=defaultdict(list);support=defaultdict(int)
    for model,ranking in model_rankings.items():
        if model not in model_map:raise ValueError('Unknown model: '+model)
        if len(set(ranking))!=len(ranking):raise ValueError('Duplicate metric key in '+model)
        council,family=model_map[model]
        if council not in weights:raise ValueError('Unknown council')
        ranks={key:i+1 for i,key in enumerate(ranking)}
        pool.update(ranks)
        if ranks:family_members[(council,family)].append(ranks)
        for key in ranks:support[key]+=1
    baseline_rank={key:i for i,key in enumerate(baseline)}
    tie=lambda key:(baseline_rank.get(key,len(baseline)),key)
    council_scores={};council_ranks={}
    for council in weights:
        families=[members for (c,f),members in family_members.items() if c==council]
        if not families:continue
        scores={key:sum(sum(1/(k+r[key]) if key in r else 0. for r in members)/len(members)
                    for members in families)/len(families) for key in pool}
        order=sorted(pool,key=lambda key:(-scores[key],tie(key)))
        # Unscored candidates must not gain a fabricated council vote from their tie order.
        council_scores[council]=scores
        council_ranks[council]={key:i+1 for i,key in enumerate(order) if scores[key]>0}
    active=[c for c in council_ranks if weights[c]>0]
    if not active:
        order=list(dict.fromkeys(baseline))
        order.extend(sorted(pool-set(order)))
        return {'ranking':order,'top25':order[:25],'pool_size':len(pool),'fallback':True,'active_councils':[],
                'candidate_support_models':dict(support),'scores':{key:0. for key in pool}}
    norm=sum(weights[c] for c in active)
    scores={key:sum(weights[c]/(k+council_ranks[c][key]) if key in council_ranks[c] else 0.
                    for c in active)/norm for key in pool}
    order=sorted(pool,key=lambda key:(-scores[key],tie(key)))
    assert len(order)==len(pool) and set(order)==pool
    return {'ranking':order,'top25':order[:25],'pool_size':len(pool),'fallback':False,
            'active_councils':active,'families':{c:len([1 for cc,f in family_members if cc==c]) for c in active},
            'candidate_support_models':dict(support),'scores':scores,'council_ranks':council_ranks}
