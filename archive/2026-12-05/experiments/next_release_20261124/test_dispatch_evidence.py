"""Control-plane only: no model/data experiment or network/API submission."""
import tempfile,json
from pathlib import Path
import dispatch
with tempfile.TemporaryDirectory() as tmp:
 root=Path(tmp);dispatch.ROOT=root;(root/'report.json').write_text('synthetic control-plane report')
 p={'candidate':'V21-CatNet-Bio3-H2b','notebook_sha256':'a'*64}
 e={'candidate':p['candidate'],'candidate_notebook_sha256':p['notebook_sha256'],'cohort':'CONFIRM-200','unique_identities':200,'frozen_before_confirmation':True,'all_upstream_exclusions_audited':True,'checkpoint_feature_lineage_verified':True,'no_confirmation_tuning':True,'comparison_family_size':3,'reference':'V16','vs_V17':{'delta':.02},'delta_mrr':.03,'corrected_lower_bound':.01,'minimum_class_delta':-.004,'minimum_perturbed_delta':-.004,'top1_accuracy':.5,'validation_regime':'exact_excluded_checkpoint_candidate','production_mapping_audit':{'fixture':True},'rmse':{'definition':'fingerprint RMSE','unavailable_reason':'fixture only'},'artifacts':[{'path':'report.json','sha256':dispatch.sha(root/'report.json')}]}
 assert all(dispatch.evidence_checks(p,e).values())
 checks=1
 for field,value in [('delta_mrr',float('inf')),('delta_mrr',True),('delta_mrr',.019),('corrected_lower_bound',float('nan')),('minimum_class_delta',-.006),('minimum_perturbed_delta',-.006),('top1_accuracy',1.1),('all_upstream_exclusions_audited',False),('validation_regime','architecture_matched_foldsafe_refit'),('comparison_family_size',1),('candidate_notebook_sha256','b'*64),('artifacts',[])]:
  assert not all(dispatch.evidence_checks(p,{**e,field:value}).values()),field
  checks+=1
 assert not all(dispatch.evidence_checks(p,{}).values());checks+=1
 print('PASS',checks,'control-plane fixtures; no model or official submission')
with tempfile.TemporaryDirectory() as tmp:
 root=Path(tmp);evidence=root/'evidence.json';evidence.write_text('{"fixture":true}')
 p={'candidate':'V21-CatNet-Bio3-H2b','notebook_sha256':'a'*64}
 review={'reviewer':'claude','role':'independent_reviewer','decision':'PASS','candidate':p['candidate'],'candidate_notebook_sha256':p['notebook_sha256'],'evidence_sha256':dispatch.sha(evidence),'contributions_disclosed':True,'own_contributions':['TF training fixture disclosure'],'bus_offset':326}
 assert all(dispatch.review_checks(p,evidence,review).values());n=1
 for field,value in [('reviewer','codex'),('decision','HOLD'),('decision','FAIL'),('candidate_notebook_sha256','b'*64),('evidence_sha256','0'*64),('contributions_disclosed',False),('bus_offset',True)]:
  assert not all(dispatch.review_checks(p,evidence,{**review,field:value}).values()),field;n+=1
 evidence.write_text('{"fixture":"changed after review"}')
 assert not all(dispatch.review_checks(p,evidence,review).values());n+=1
 print('PASS',n,'independent-review controls; no model or official submission')
