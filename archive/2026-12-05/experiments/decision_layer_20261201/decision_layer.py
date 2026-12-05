"""Calibrated early dispatch with abstention. Never removes candidates or changes scores."""
from __future__ import annotations
from dataclasses import dataclass,asdict
import hashlib,json,math
from typing import Callable,Sequence

THRESHOLDS=(.5,.6,.7,.8,.85,.9,.95,.975,.99)
DEFAULT_AXES={'taxonomy':{'kind':'exclusive','labels':['plant','fungi','bacteria','synthetic','other_np']},
              'chemistry':{'kind':'multilabel','labels':['lipid','sugar','alkaloid','peptide','other']}}


def probability_problem(probabilities, spec):
    if not isinstance(probabilities,dict) or set(probabilities)!=set(spec['labels']):return 'label_schema_mismatch'
    if any(isinstance(v,bool) or not isinstance(v,(float,int)) or not math.isfinite(v) or not 0<=v<=1 for v in probabilities.values()):return 'invalid_probability'
    if spec['kind']=='exclusive' and abs(sum(probabilities.values())-1)>1e-5:return 'probabilities_not_normalized'
    return None


def identity_partition(identity):
    return 'calibration' if int(hashlib.sha256(('decision-v1:'+identity).encode()).hexdigest()[:8],16)%2==0 else 'audit'


def exact_error_upper(errors, count, delta):
    """One-sided Clopper-Pearson. Runtime inference does not depend on SciPy."""
    if count==0 or errors==count:return 1.
    if errors==0:return -math.expm1(math.log(delta)/count)
    from scipy.stats import beta
    return float(beta.ppf(1-delta,errors+1,count-errors))


def fit_policy(cases, model_hashes, domain, axes=None, max_error=.02, delta=.05, minimum_support=50):
    axes=axes or DEFAULT_AXES
    assert 0<max_error<1 and 0<delta<1 and minimum_support>0
    assert domain and domain!='unknown' and model_hashes
    assert all(len(h)==64 and all(c in '0123456789abcdef' for c in h) for h in model_hashes.values())
    seen=set()
    for case in cases:
        axis=case['axis'];assert axis in axes and axis in model_hashes
        assert case.get('identity') and (case['identity'],axis) not in seen,'Aggregate aliases/replicates before calibration'
        seen.add((case['identity'],axis))
        assert probability_problem(case['probabilities'],axes[axis]) is None
        assert set(case['labels'])<=set(axes[axis]['labels'])
        if axes[axis]['kind']=='exclusive':assert len(case['labels'])==1
    tests=len(THRESHOLDS)*sum(len(spec['labels']) for spec in axes.values())
    per_test_delta=delta/tests
    rules={};trials=[]
    for axis,spec in axes.items():
        rows=[c for c in cases if c['axis']==axis]
        for label in spec['labels']:
            accepted=[]
            for threshold in THRESHOLDS:
                selected=[c for c in rows if c['probabilities'][label]>=threshold and
                          (spec['kind']!='exclusive' or max(spec['labels'],key=lambda x:c['probabilities'][x])==label)]
                errors=sum(label not in c['labels'] for c in selected)
                bound=exact_error_upper(errors,len(selected),per_test_delta)
                trial={'axis':axis,'label':label,'threshold':threshold,'identities':len(selected),'errors':errors,'upper_error':bound}
                trials.append(trial)
                if len(selected)>=minimum_support and bound<=max_error:accepted.append(trial)
            if accepted:
                chosen=max(accepted,key=lambda t:(t['identities'],-t['threshold']))
                rules[axis+':'+label]=chosen
    policy={'version':'decision-v1','mode':'priority_only','hard_filter_enabled':False,'axes':axes,
        'domain':domain,'model_hashes':model_hashes,'max_label_error':max_error,'confidence_delta':delta,
        'fixed_hypotheses':tests,'per_test_delta':per_test_delta,'minimum_support':minimum_support,
        'rules':rules,'calibration_identities':sorted({c['identity'] for c in cases}),'trials':trials,
        'limits':['Bounds concern annotated class labels under exchangeability, not molecule identity or hidden-test accuracy',
                  'Candidate filtering and early termination are disabled','No end-to-end speedup or MRR improvement follows from dispatch coverage']}
    policy['policy_sha256']=policy_fingerprint(policy)
    return policy


@dataclass(frozen=True)
class Decision:
    mode:str
    selected_tags:tuple[str,...]
    reasons:tuple[str,...]
    audit:dict


def decide(policy, observations, model_hashes, domain, ood=False):
    reasons=[];selected=[];details={}
    if policy is None:return Decision('broad',(),('uncalibrated',),{})
    try:
        if policy.get('policy_sha256')!=policy_fingerprint(policy):return Decision('broad',(),('policy_hash_mismatch',),{})
    except (ValueError,TypeError,AttributeError):return Decision('broad',(),('invalid_policy',),{})
    details['policy_sha256']=policy['policy_sha256']
    if policy.get('version')!='decision-v1' or policy.get('mode')!='priority_only' or policy.get('hard_filter_enabled') is not False:
        return Decision('broad',(),('invalid_policy',),{})
    if domain=='unknown' or domain!=policy['domain']:return Decision('broad',(),('domain_not_validated',),{})
    if ood:return Decision('broad',(),('out_of_distribution',),{})
    for axis,spec in policy['axes'].items():
        probabilities=observations.get(axis)
        if probabilities is None:reasons.append(axis+':unavailable');continue
        if model_hashes.get(axis)!=policy['model_hashes'].get(axis):reasons.append(axis+':model_changed');continue
        problem=probability_problem(probabilities,spec)
        if problem:reasons.append(axis+':'+problem);continue
        candidate_labels=spec['labels'] if spec['kind']=='multilabel' else [max(spec['labels'],key=lambda x:probabilities[x])]
        accepted=[]
        for label in candidate_labels:
            rule=policy['rules'].get(axis+':'+label)
            if not rule:continue
            # Never trust a stale/manually loosened calibration rule.
            if rule.get('axis')!=axis or rule.get('label')!=label or rule.get('threshold') not in THRESHOLDS:continue
            if rule.get('identities',0)<policy['minimum_support'] or rule.get('upper_error',1)>policy['max_label_error']:continue
            if probabilities[label]>=rule['threshold']:selected.append(axis+':'+label);accepted.append(label)
        if not accepted:reasons.append(axis+':insufficient_evidence')
        details[axis]={'accepted':accepted,'probabilities':probabilities}
    return Decision('priority' if selected else 'broad',tuple(selected),tuple(reasons),details)


def candidate_plan(candidates, decision):
    """Stable partition; unknown/multi-label candidates remain present exactly once."""
    keys=[c['key'] for c in candidates]
    assert len(set(keys))==len(keys),'Deduplicate by official metric identity upstream'
    selected=set(decision.selected_tags) if decision.mode=='priority' else set()
    first=[i for i,c in enumerate(candidates) if selected.intersection(c.get('tags') or [])]
    chosen=set(first);rest=[i for i in range(len(candidates)) if i not in chosen]
    if not first:return {'mode':'broad','batches':[rest] if rest else [],'keys':keys,'priority_candidates':0,'retained_candidates':len(keys)}
    return {'mode':'priority','batches':[b for b in [first,rest] if b],'keys':keys,
            'priority_candidates':len(first),'retained_candidates':len(keys)}


def score_in_order(candidates, decision, score_batch:Callable):
    """Callback receives the WHOLE pool and requested indices; global normalization stays available.

    Return scores in original order. This API never substitutes unvalidated experts,
    filters candidates, or exits early. A pure per-pool scorer must be used.
    """
    plan=candidate_plan(candidates,decision);scores=[None]*len(candidates)
    for indices in plan['batches']:
        values=list(score_batch(candidates,indices))
        assert len(values)==len(indices),'Incomplete scoring batch'
        for i,value in zip(indices,values):
            assert not isinstance(value,bool) and math.isfinite(float(value)),'Invalid score'
            scores[i]=float(value)
    assert all(v is not None for v in scores)
    return scores,plan


def decision_json(decision):
    return asdict(decision)


def policy_fingerprint(policy):
    body={k:v for k,v in policy.items() if k!='policy_sha256'}
    return hashlib.sha256(json.dumps(body,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
