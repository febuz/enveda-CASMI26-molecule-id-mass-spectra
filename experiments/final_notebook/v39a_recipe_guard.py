"""Owner1916: fail-closed recipe consistency for every future V39a* release.

This adds evidence requirements; passing it is not itself a quality claim.
Historical receipts and running frozen kernels are not rewritten.
"""
import hashlib
import json
from pathlib import Path
import re

FAILED_E1S = {'17708097ba8fcf4c066da4c8242bfab97eda3a0483e2cca5fce392f76fe13263',
              'cf3a2cd23de4a296df8b474e461aca70b63dba0df4f577bbd238a189a3647a13'}


def recipe_digest(recipe):
    return hashlib.sha256(json.dumps(recipe,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()


def applies(*identifiers):
    return any(re.search(r'(?<![a-z0-9])v39a[a-z]*(?![a-z])',str(s).lower()) for s in identifiers)


def _hash(value):
    return isinstance(value,str) and re.fullmatch('[0-9a-f]{64}',value) is not None


def _artifact(folder, descriptor):
    path=(folder/descriptor['path']).resolve()
    if not path.is_relative_to(folder.resolve()):raise ValueError('evidence escapes candidate directory')
    data=path.read_bytes()
    if not _hash(descriptor['sha256']) or hashlib.sha256(data).hexdigest()!=descriptor['sha256']:
        raise ValueError('evidence hash mismatch: '+path.name)
    return json.loads(data)


def _string_values(value):
    if isinstance(value,str):yield value
    elif isinstance(value,dict):
        for item in value.values():yield from _string_values(item)
    elif isinstance(value,list):
        for item in value:yield from _string_values(item)


def check_recipe_contract(*,folder,build_manifest,metadata,kernel,version,label,notebook_sha256,output_audit):
    folder=Path(folder)
    if not applies(kernel,label,metadata.get('title'),build_manifest.get('candidate')):
        return {},{'applicable':False}
    checks={k:False for k in ['v39a_recipe_contract_bound','v39a_train_runtime_recipe_equal',
      'v39a_prior_matches_training','v39a_full_incumbent_bound','v39a_real_feature_parity',
      'v39a_nonplaceholder_decision','v39a_failed_e1s_not_reused','v39a_full_feature_schema_bound']}
    details={'applicable':True,'owner_bus_offset':1916,'quality_claim':False}
    try:
        c=_artifact(folder,build_manifest['feature_recipe_contract'])
        binding=c['candidate']
        checks['v39a_recipe_contract_bound']=(c['schema_version']==1 and
            binding=={'kernel':kernel,'version':version,'notebook_sha256':notebook_sha256})
        train=c['training_recipe'];infer=c['inference_recipe'];rid=recipe_digest(train)
        audit=output_audit['submission_audit'];runtime=audit['feature_recipe']
        checks['v39a_train_runtime_recipe_equal']=(train==infer and runtime['recipe_sha256']==rid)
        features=train.get('input_features')
        schema_valid=(isinstance(features,list) and bool(features) and
            all(isinstance(x,str) and bool(x) for x in features) and len(set(features))==len(features))
        checks['v39a_full_feature_schema_bound']=(schema_valid and
            runtime.get('feature_schema_sha256')==recipe_digest(features))
        prior=train['csi_prior'];live=audit.get('csi_prior',{})
        if prior['enabled'] is True:
            checks['v39a_prior_matches_training']=(_hash(prior['vector_sha256']) and _hash(prior['file_sha256'])
                and live.get('status')=='loaded_fixed_training_prior'
                and live.get('prior_vector_sha256')==prior['vector_sha256']
                and live.get('source_sha256')==prior['file_sha256'])
        elif prior['enabled'] is False:
            checks['v39a_prior_matches_training']=(live.get('status')=='disabled' and float(live.get('blend',-1))==0.)
        incumbent=train['incumbent']
        checks['v39a_full_incumbent_bound']=(_hash(incumbent['source_sha256'])
            and incumbent['kind']=='full_incumbent'
            and runtime['incumbent_source_sha256']==incumbent['source_sha256'])
        parity=_artifact(folder,c['feature_parity'])
        checks['v39a_real_feature_parity']=(parity.get('status')=='PASS'
            and parity.get('scope')=='labelled_full_production_replay'
            and parity.get('placeholder') is False and parity.get('pairs',0)>0
            and parity.get('recipe_sha256')==rid and _hash(parity.get('cohort_manifest_sha256'))
            and parity.get('missing_pairs')==0 and parity.get('duplicate_pairs')==0
            and parity.get('missing_value_mismatches')==0
            and parity.get('max_abs_error',float('inf'))<=1e-6
            and schema_valid and isinstance(parity.get('features_checked'),list)
            and sorted(parity['features_checked'])==sorted(features)
            and parity.get('canonical_identity_split') is True)
        if c.get('mode')=='inherited_full_incumbent':
            parent_ok,prior_ok=_inherited_parent_checks(folder,c,runtime,audit,rid)
            checks['v39a_real_feature_parity']=parent_ok
            checks['v39a_prior_matches_training']=prior_ok
            checks['v39a_full_incumbent_bound']=parent_ok
            details['evidence_mode']='inherited_full_incumbent; no new learned E5/meta/gate'
        else:
            details['evidence_mode']='matched_training_recipe'
        decision=_artifact(folder,c['decision_evidence'])
        common=(decision.get('recipe_sha256')==rid and decision.get('placeholder') is False
            and decision.get('uses_placeholder_mixture') is False
            and _hash(decision.get('protocol_sha256')) and _hash(decision.get('cohort_manifest_sha256')))
        purpose=c['purpose']
        if purpose=='model_candidate':
            checks['v39a_nonplaceholder_decision']=common and decision.get('preregistered_gate_pass') is True
        elif purpose=='diagnostic_probe':
            checks['v39a_nonplaceholder_decision']=(common and decision.get('promotable') is False
                and decision.get('diagnostic_preregistered') is True
                and ('probe' in label.lower() or audit.get('research_purpose')=='diagnostic_probe'))
        hashes=set(_string_values(train.get('model_hashes',{})))
        hashes.update(_string_values(audit.get('arm_step',{})))
        checks['v39a_failed_e1s_not_reused']=not bool(hashes & FAILED_E1S)
        details.update(purpose=purpose,recipe_sha256=rid,failed_e1s_hashes=sorted(hashes & FAILED_E1S))
    except (OSError,ValueError,TypeError,KeyError,AttributeError) as error:
        details['error']=type(error).__name__+': '+str(error)
    details['contract_pass']=all(checks.values())
    return checks,details


def _inherited_parent_checks(folder,c,runtime,audit,rid):
    """An unchanged parent is not a newly trained E5/meta-ranker recipe.

    This is implementation-equivalence evidence only; it never substitutes
    placeholder statistics for quality evidence.
    """
    proof=_artifact(folder,c['parent_stage_evidence'])
    parent=c['inherited_parent']
    expected='cec8cb82094c4d742bebde16203ccbd8e9c61acb1cd3030bef083ea3a0f07706'
    allowed={expected,'11ba424e32e44022d29aa54452791177e87613a9463f6a0aa34be46d6c847cd5'}
    basic=(parent.get('kernel')=='develuse/casmi26-v39s-v33a-library-hybrid'
        and parent.get('source_sha256')==expected
        and parent.get('notebook_sha256')=='0b50013f5264982ab65308e37ac9ad1405138478df8a830a6158921d022250aa'
        and c['training_recipe']['incumbent'].get('source_sha256')==expected
        and runtime.get('incumbent_source_sha256')==expected
        and proof.get('status')=='PASS' and proof.get('scope')=='output_neutral_parent_stage'
        and proof.get('recipe_sha256')==rid and proof.get('parent_source_sha256')==expected
        and proof.get('observed_driver_sha256') in allowed
        and runtime.get('new_learned_meta_or_gate') is False
        and runtime.get('parent_source_sha256')==expected
        and proof.get('input_asset_bindings_unchanged') is True
        and proof.get('paired_candidates',0)>0 and proof.get('max_abs_score_error',float('inf'))<=1e-6
        and proof.get('missing_pairs')==0 and proof.get('missing_value_mismatches')==0)
    observed=audit.get('csi_prior',{})
    parent_prior=proof.get('parent_csi_prior',{})
    equal_prior=(observed==parent_prior and observed.get('status') in ('computed','disabled','loaded_fixed_training_prior'))
    return basic,basic and equal_prior
