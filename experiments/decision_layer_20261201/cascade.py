"""CPU early exit and GPU escalation require a separate molecule-level certificate."""
import hashlib,json,math
from decision_layer import exact_error_upper,THRESHOLDS


def certify_exit(audit_rows, cheap_model_hash, selection_identities, domain, max_error=.01,delta=.05,minimum_support=300,routing_policy_hash=None):
    assert routing_policy_hash and len(routing_policy_hash)==64,'Bind the exact calibrated classification policy'
    assert len(cheap_model_hash)==64 and domain and domain!='unknown'
    identities=[r['identity'] for r in audit_rows]
    assert len(set(identities))==len(identities),'Audit must be canonical identity aggregated'
    assert not set(identities)&set(selection_identities),'Selection and audit identities overlap'
    rows=[]
    for threshold in THRESHOLDS:
        selected=[r for r in audit_rows if r['confidence']>=threshold and r['class_dispatch_accepted']]
        assert all(math.isfinite(r['confidence']) and 0<=r['confidence']<=1 for r in audit_rows)
        for row in selected:
            assert 0<=row['cheap_rr25']<=1 and 0<=row['full_rr25']<=1
        errors=sum(not r['cheap_top1_correct'] for r in selected)
        worse=sum(r['cheap_rr25']<r['full_rr25'] for r in selected)
        upper=exact_error_upper(errors,len(selected),delta/(2*len(THRESHOLDS)))
        worse_upper=exact_error_upper(worse,len(selected),delta/(2*len(THRESHOLDS)))
        rows.append({'threshold':threshold,'identities':len(selected),'top1_errors':errors,'worse_than_full':worse,
                     'top1_error_upper':upper,'ranking_regression_upper':worse_upper})
    valid=[r for r in rows if r['identities']>=minimum_support and r['top1_error_upper']<=max_error and r['ranking_regression_upper']<=max_error]
    rule=max(valid,key=lambda r:(r['identities'],-r['threshold'])) if valid else None
    certificate={'version':'cpu-exit-v1','routing_policy_hash':routing_policy_hash,'cheap_model_hash':cheap_model_hash,'domain':domain,'max_error':max_error,
        'confidence_delta':delta,'minimum_support':minimum_support,'rule':rule,'trials':rows,
        'audit_identities':identities,'selection_identities':list(selection_identities),
        'scope':'Identity-level correctness and relative ranking certificate under same-domain exchangeability, not a hidden-test guarantee'}
    certificate['certificate_sha256']=exit_fingerprint(certificate)
    return certificate


def exit_allowed(certificate, cheap_result, decision, domain, pool_keys):
    if not certificate or certificate.get('version')!='cpu-exit-v1' or decision.mode!='priority' or not decision.selected_tags:return False,'uncertified_molecule'
    try:
        if certificate.get('certificate_sha256')!=exit_fingerprint(certificate):return False,'exit_certificate_changed'
    except (TypeError,ValueError):return False,'invalid_exit_certificate'
    if decision.audit.get('policy_sha256')!=certificate.get('routing_policy_hash'):return False,'routing_policy_changed'
    if certificate.get('domain')!=domain or domain=='unknown':return False,'exit_domain_mismatch'
    if cheap_result.get('model_hash')!=certificate.get('cheap_model_hash'):return False,'cheap_model_changed'
    rule=certificate.get('rule')
    if not rule or rule['identities']<certificate['minimum_support']:return False,'insufficient_exit_evidence'
    if max(rule['top1_error_upper'],rule['ranking_regression_upper'])>certificate['max_error']:return False,'exit_risk_exceeded'
    confidence=cheap_result.get('confidence')
    if isinstance(confidence,bool) or not isinstance(confidence,(float,int)) or not math.isfinite(confidence) or not 0<=confidence<=1:return False,'invalid_cheap_confidence'
    if confidence<rule['threshold']:return False,'cheap_uncertain'
    ranked=cheap_result.get('ranked_keys',[])
    if len(ranked)!=25 or len(set(ranked))!=25 or not set(ranked)<=set(pool_keys):return False,'invalid_cheap_candidates'
    return True,'certified_cpu_exit'


def run_cascade(query,candidates,decision,cheap_predict,heavy_predict,certificate=None):
    """Heavy callback can resolve to current models or a validated own CAS9 checkpoint."""
    try:
        cheap=cheap_predict(query,candidates)
        accepted,reason=exit_allowed(certificate,cheap,decision,query.get('domain','unknown'),[c['key'] for c in candidates])
    except Exception as error:
        accepted=False;reason='cheap_path_failure:'+type(error).__name__
    if accepted:return {'route':'cpu_exit','prediction':cheap,'reason':reason,'gpu_requested':False}
    return {'route':'heavy','prediction':heavy_predict(query,candidates,decision),'reason':reason,'gpu_requested':True}


def choose_heavy_model(registry,preferred='cas9'):
    """Do not treat an untrained/fallback CAS9 prototype as a validated model."""
    model=registry.get(preferred,{})
    if model.get('trained') is True and model.get('production_ready') is True and len(model.get('checkpoint_sha256',''))==64:
        return preferred
    fallback=registry.get('current_ranker',{})
    if fallback.get('production_ready') is True:return 'current_ranker'
    raise RuntimeError('No validated heavy model available')


def exit_fingerprint(certificate):
    fields={k:v for k,v in certificate.items() if k!='certificate_sha256'}
    return hashlib.sha256(json.dumps(fields,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
