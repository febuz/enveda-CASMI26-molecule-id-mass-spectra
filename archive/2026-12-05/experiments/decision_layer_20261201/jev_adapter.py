"""Offline replay/request adapter for Jev research. No network calls or hidden-test export."""
import hashlib,json,math
from decision_layer import DEFAULT_AXES,probability_problem


def jev_research_request(public_features, model_revision):
    allowed={'precursor_mz','ionization_mode','adduct','peak_count','spectral_entropy','candidate_count','matched_fragment_summary','source_context'}
    assert set(public_features)<=allowed,'Only approved public, label-blind research features'
    assert model_revision.startswith('jev-'),'Pin a Jev revision'
    questions={'taxonomy':{'type':'choice','instructions':'Classify the biological source annotation supported by the public spectral evidence. This is a research hypothesis, not verified organism origin.',
        'criteria':{'plant':'Plant-associated annotation','fungi':'Fungal-associated annotation','bacteria':'Bacterial-associated annotation','synthetic':'Synthetic-source annotation','other_np':'Other or ambiguous source annotation'}}}
    for label in DEFAULT_AXES['chemistry']['labels']:
        questions['chemical_'+label]={'type':'noul','instructions':f'Does the public evidence support chemical class {label}? Classes may overlap; do not infer class from organism alone.'}
    questions['sufficient_evidence']={'type':'noul','instructions':'Does this public state contain sufficient chemically relevant evidence for the requested categories?'}
    return {'state':public_features,'model':model_revision,'questions':questions}


def decode_jev_replay(response, request):
    """Use full Choice probabilities and independent Noul values, not confidence twice."""
    assert response.get('model')==request['model'],'Jev revision changed'
    answers=response['answers'];origin=answers['taxonomy']
    assert origin.get('type')=='choice' and probability_problem(origin['probabilities'],DEFAULT_AXES['taxonomy']) is None
    n=len(origin['probabilities']);derived=(max(origin['probabilities'].values())-1/n)/(1-1/n)
    assert abs(origin['confidence']-derived)<=.02,'Inconsistent Choice confidence'
    chemistry={}
    for label in DEFAULT_AXES['chemistry']['labels']:
        p=answers['chemical_'+label]['noul']
        assert not isinstance(p,bool) and isinstance(p,(int,float)) and math.isfinite(p) and 0<=p<=1
        chemistry[label]=p
    sufficient=answers['sufficient_evidence']['noul']
    assert not isinstance(sufficient,bool) and isinstance(sufficient,(float,int)) and math.isfinite(sufficient) and 0<=sufficient<=1
    frozen={'provider':'TypeSafe Jev','revision':request['model'],'questions':request['questions']}
    fingerprint=hashlib.sha256(json.dumps(frozen,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    return {'observations':{'taxonomy':origin['probabilities'],'chemistry':chemistry},
        'model_hashes':{'taxonomy':fingerprint,'chemistry':fingerprint},'evidence_sufficiency_probability':sufficient,
        'provider':'Jev','competition_runtime_allowed':False,'status':'replay_only_not_live_inference',
        'note':'Requires separate spectral calibration; hosted inference not in offline Kaggle runtime'}
