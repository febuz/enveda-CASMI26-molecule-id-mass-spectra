"""Bounded one-shot release dispatcher. No training/inference or gate waiver."""
from pathlib import Path
import json,datetime,hashlib,subprocess,sys,time,fcntl,argparse,math
ROOT=Path(__file__).resolve().parents[2];B=Path(__file__).parent;OUT=ROOT/'reports/next_release_20261124'
def now():return datetime.datetime.now(datetime.timezone.utc)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def number(x):return isinstance(x,(int,float)) and not isinstance(x,bool) and math.isfinite(x)
def review_checks(plan,evidence_path,review):
 return {'independent_reviewer_is_claude':review.get('reviewer')=='claude',
         'independent_review_role':review.get('role')=='independent_reviewer',
         'review_pass':review.get('decision')=='PASS',
         'review_candidate_matches':review.get('candidate')==plan['candidate'],
         'review_notebook_matches':review.get('candidate_notebook_sha256')==plan['notebook_sha256'],
         'review_evidence_matches':review.get('evidence_sha256')==sha(evidence_path),
         'review_contributions_disclosed':review.get('contributions_disclosed') is True and isinstance(review.get('own_contributions'),list),
         'review_bus_recorded':isinstance(review.get('bus_offset'),int) and not isinstance(review.get('bus_offset'),bool) and review['bus_offset']>0}
def evidence_checks(plan,e):
 c={'candidate_matches':e.get('candidate')==plan['candidate'],
    'frozen_notebook_matches':e.get('candidate_notebook_sha256')==plan['notebook_sha256'],
    'independent_confirm200':e.get('cohort')=='CONFIRM-200' and e.get('unique_identities')==200,
    'frozen_before_confirmation':e.get('frozen_before_confirmation') is True,
    'all_upstream_exclusions_audited':e.get('all_upstream_exclusions_audited') is True,
    'checkpoint_feature_lineage_verified':e.get('checkpoint_feature_lineage_verified') is True,
    'no_confirmation_tuning':e.get('no_confirmation_tuning') is True,
    'three_comparison_correction':e.get('comparison_family_size')==3,
    'primary_reference':e.get('reference')=='V16',
    'V17_attribution_reported':isinstance(e.get('vs_V17'),dict),
    'MRR_gain':number(e.get('delta_mrr')) and .02<=e['delta_mrr']<=1,
    'corrected_lower_bound':number(e.get('corrected_lower_bound')) and 0<e['corrected_lower_bound']<=e.get('delta_mrr',-1),
    'class_floor':number(e.get('minimum_class_delta')) and -.005<=e['minimum_class_delta']<=1,
    'stress_floor':number(e.get('minimum_perturbed_delta')) and -.005<=e['minimum_perturbed_delta']<=1,
    'accuracy_reported':number(e.get('top1_accuracy')) and 0<=e['top1_accuracy']<=1,
    'validation_regime_documented':e.get('validation_regime') == 'exact_excluded_checkpoint_candidate' and bool(e.get('production_mapping_audit')),
    'RMSE_explicit':isinstance(e.get('rmse'),dict) and bool(e['rmse'].get('definition')) and ('value' in e['rmse'] or 'unavailable_reason' in e['rmse'])}
 arts=e.get('artifacts',[])
 c['evidence_artifacts_pinned']=bool(arts) and all((ROOT/a['path']).is_file() and sha(ROOT/a['path'])==a['sha256'] for a in arts)
 return c

def run(watch=False):
 OUT.mkdir(parents=True,exist_ok=True)
 from kaggle.api.kaggle_api_extended import KaggleApi
 api=KaggleApi();api.authenticate();plan=json.loads((B/'candidate_freeze.json').read_text())
 with (OUT/'dispatch.lock').open('a+') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
  while True:
   rows=api.competition_submissions('enveda-CASMI26-molecule-id-mass-spectra')
   existing=[r for r in rows if plan['candidate'] in (r.description or '')]
   ep=ROOT/plan['confirmation_evidence'];checks={};state='awaiting_independent_confirmation'
   if existing:state='already_submitted'
   elif now()>=datetime.datetime.fromisoformat(plan['expires_utc']):state='expired_without_waiving_evidence'
   elif sha(ROOT/plan['notebook'])!=plan['notebook_sha256']:state='frozen_notebook_changed'
   elif ep.exists():
    try:
     evidence=json.loads(ep.read_text());checks=evidence_checks(plan,evidence)
     state='evidence_passed' if all(checks.values()) else 'evidence_gate_failed'
     if state=='evidence_passed':
      rp=ROOT/plan.get('independent_review','reports/next_release_20261124/claude_review.json')
      if not rp.is_file():state='awaiting_claude_independent_review'
      else:
       review=json.loads(rp.read_text());checks.update(review_checks(plan,ep,review))
       if not all(checks.values()):state='independent_review_not_passed'
    except (ValueError,KeyError,TypeError,OSError) as error:
     state='invalid_or_incomplete_evidence';checks={'parse_and_schema_valid':False}
   record={'utc':now().isoformat(),'candidate':plan['candidate'],'state':state,'checks':checks,
           'used_today':sum(r.date.date()==now().date() for r in rows),'existing_refs':[r.ref for r in existing],
           'official_submission_dispatched':False,'policy':'Evidence first; no placeholder or automatic substitution'}
   if state=='evidence_passed':
    if record['used_today']>=5:record['state']='daily_limit_reached'
    elif (OUT/'dispatch_attempt.json').exists():record['state']='prior_attempt_requires_reconciliation'
    else:
     command=[sys.executable,str(ROOT/'experiments/final_notebook/submit_own.py'),'--kernel',plan['kernel'],'--version',str(plan['version']),'--winner','R+fp','--expect-prior','--window',','.join(map(str,plan['exploratory_public_score_window'])),'--label',plan['candidate'],'--authorization',plan['owner_instruction']+'; independent confirmation and runtime gates enforced']
     dry=subprocess.run([*command,'--dry-run'],cwd=ROOT,capture_output=True,text=True)
     (OUT/'runtime_policy_dryrun.log').write_text(dry.stdout+'\n'+dry.stderr)
     if dry.returncode:record['state']='runtime_or_source_gate_failed'
     else:
      # A review must still match immediately before the external mutation.
      fresh_review=json.loads(rp.read_text())
      if not all(review_checks(plan,ep,fresh_review).values()):
       record['state']='review_changed_before_dispatch'
       (OUT/'status.json').write_text(json.dumps(record,indent=2)+'\n')
       return
      (OUT/'dispatch_attempt.json').write_text(json.dumps({'utc':now().isoformat(),'plan':plan,'evidence_sha256':sha(ep)},indent=2))
      result=subprocess.run(command,cwd=ROOT,capture_output=True,text=True)
      (OUT/'dispatch_result.log').write_text(result.stdout+'\n'+result.stderr)
      record.update(state='dispatch_returned' if result.returncode==0 else 'response_requires_reconciliation',official_submission_dispatched=result.returncode==0)
   (OUT/'status.json').write_text(json.dumps(record,indent=2)+'\n');print(json.dumps(record),flush=True)
   if not watch or record['state'] in ['already_submitted','expired_without_waiving_evidence','frozen_notebook_changed','daily_limit_reached','prior_attempt_requires_reconciliation','dispatch_returned','response_requires_reconciliation']:return
   time.sleep(55)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--watch',action='store_true');a=p.parse_args();run(a.watch)
