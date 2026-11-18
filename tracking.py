"""Versioned scores and evidence-backed public medal targets; no CV->LB guessing."""
from pathlib import Path
from datetime import datetime,timezone
import argparse,csv,hashlib,json,math,re,subprocess,zipfile,fcntl

ROOT=Path(__file__).parent
COMP='enveda-CASMI26-molecule-id-mass-spectra'
PROGRESSION='https://www.kaggle.com/progression/competitions'

def now():return datetime.now(timezone.utc).isoformat()
def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def code_hash():
 h=hashlib.sha256()
 for p in sorted((ROOT/'src').glob('*.py')):h.update(p.name.encode());h.update(p.read_bytes())
 return h.hexdigest()

def cutoffs(n):
 gold=(10+n//500) if n>=250 else 10 if n>=100 else math.floor(n*.1)
 silver=math.floor(n*.05) if n>=1000 else 50 if n>=250 else math.floor(n*.2)
 bronze=math.floor(n*.1) if n>=1000 else 100 if n>=250 else math.floor(n*.4)
 return {'gold':gold,'silver':silver,'bronze':bronze}

def medal_for_rank(rank,limits):
 if rank is None:return 'unknown_no_official_rank'
 for medal in ['gold','silver','bronze']:
  if rank<=limits[medal]:return medal
 return 'outside_current_medal_ranks'

def refresh_leaderboard(download=False):
 folder=ROOT/'reports/leaderboard';folder.mkdir(parents=True,exist_ok=True)
 if download:
  subprocess.run(['uv','run','--no-project','--with','kaggle','--with','six','kaggle','competitions','leaderboard',COMP,'--download','-p',str(folder),'-q'],check=True)
 archive=max(folder.glob('*.zip'),key=lambda p:p.stat().st_mtime)
 with zipfile.ZipFile(archive) as z:
  name=next(n for n in z.namelist() if n.endswith('.csv'))
  rows=list(csv.DictReader(z.read(name).decode('utf-8-sig').splitlines()))
 total_rows=len(rows);rows=[r for r in rows if int(r['Rank'])>0]
 n=len(rows);limits=cutoffs(n);snapshot={'captured_utc':now(),'competition':COMP,'ranked_teams':n,
  'export_rows':total_rows,'unranked_rows_excluded':total_rows-n,
  'rank_limit_basis':'Positive official ranks. If the host counts all exported teams, silver/bronze may shift one place; current reported score cutoffs are unchanged.',
  'source_export':name,'archive_sha256':digest(archive),'leaderboard_url':f'https://www.kaggle.com/competitions/{COMP}/leaderboard',
  'progression_rules_url':PROGRESSION,'rank_limits':limits,'thresholds':{},
  'meaning':'Public leaderboard targets at this snapshot. Final medals depend on final private rank, eligibility and changing participation. No probability or CV-to-leaderboard calibration is implied.',
  'own_public_score':None,'own_public_rank':None}
 for medal,rank in limits.items():
  eligible=[r for r in rows if int(r['Rank'])<=rank]
  score=min(float(r['Score']) for r in eligible) if eligible else None
  equal=[int(r['Rank']) for r in rows if score is not None and float(r['Score'])==score]
  snapshot['thresholds'][medal]={'rank_limit':rank,'reported_score':score,
    'equal_reported_score_rank_range':[min(equal),max(equal)] if equal else None,
    'tie_note':'Reported score alone may not distinguish medal ranks; use official rank.'}
 own=[r for r in rows if 'develuse' in re.split(r'[,\s]+',r['TeamMemberUserNames'].casefold())]
 if len(own)==1:
  snapshot['own_public_score']=float(own[0]['Score']);snapshot['own_public_rank']=int(own[0]['Rank'])
 snapshot['own_public_medal_indication']=medal_for_rank(snapshot['own_public_rank'],limits)
 target=ROOT/'reports/medal_targets.json';target.write_text(json.dumps(snapshot,indent=2))
 return snapshot

def record(row):
 with (ROOT/'.versions.lock').open('a+') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX)
  return _record_locked(row)

def _record_locked(row):
 path=ROOT/'VERSIONS.json';rows=json.loads(path.read_text()) if path.exists() else []
 existing=next((x for x in rows if x['version']==row['version']),None)
 row={'recorded_utc':now(),'git_commit':None,'code_sha256':None,'public_lb_score':None,'public_lb_rank':None,
      'private_lb_score':None,'medal_indication':'unknown_no_official_rank','colab_tested':False,**(existing or {}),**row}
 row['updated_utc']=now()
 snapshot_path=ROOT/'reports/medal_targets.json'
 if snapshot_path.exists() and (row.get('public_lb_rank') is not None or row.get('public_lb_score') is not None):
  snapshot=json.loads(snapshot_path.read_text());rank=row.get('public_lb_rank');score=row.get('public_lb_score')
  if rank is not None:
   if int(rank)<1:raise ValueError('An official rank must be positive')
   row['medal_indication']='current_public_rank_'+medal_for_rank(int(rank),snapshot['rank_limits'])
  else:
   score=float(score)
   if not math.isfinite(score) or not 0<=score<=1:raise ValueError('MRR must lie in [0,1]')
   row['medal_indication']='outside_current_reported_medal_scores'
   for medal in ['gold','silver','bronze']:
    threshold=snapshot['thresholds'][medal]['reported_score']
    if score>threshold:
     row['medal_indication']='current_public_score_suggests_'+medal;break
    if math.isclose(score,threshold,rel_tol=0,abs_tol=1e-12):
     row['medal_indication']='boundary_'+medal+'_official_rank_required';break
  row['medal_snapshot_utc']=snapshot['captured_utc']
 if existing:rows[rows.index(existing)]={**existing,**row}
 else:rows.append(row)
 path.write_text(json.dumps(rows,indent=2))
 fields=['version','status','class_task','class_accuracy','class_macro_auc','class_log_loss','class_count','class_validation_identities','class_validation_scope','ring_class_accuracy','ring_class_top2_accuracy','ring_class_macro_auc','ring_class_log_loss','ring_class_brier','ring_class_ece','candidate_pair_auc','candidate_pair_average_precision','automl_grouped_cv_auc','automl_grouped_cv_logloss','automl_grouped_cv_rmse','pandas_imported','arrow_bytes_at_exit','recorded_utc','updated_utc','code_sha256','git_commit','dataset_version','kernel_version','model',
  'cv_dev_mrr25','cv_holdout_mrr25','holdout_molecules','known_library_mrr25','known_library_top1','known_library_molecules','public_lb_score','public_lb_rank','private_lb_score',
  'top1','top5','top10','top25','candidate_recall','mrr_absolute_delta','mrr_relative_change',
  'external_mrr25','external_molecules','external_spectra',
  'mrr_delta_ci95','rmse','log_loss','brier','roc_auc_top1_correct','average_precision_top1_correct','confidence_ece_5bins','gold_probability','target_gold_probability',
  'official_submission_requested','official_submission_ref','medal_indication','local_runtime_seconds','kaggle_runtime_seconds','local_tested','kaggle_tested','colab_tested','validation_protocol','notes']
 with (ROOT/'VERSIONS.csv').open('w',newline='') as f:
  writer=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore',lineterminator='\n');writer.writeheader();writer.writerows(rows)
 return rows

def backfill_verified():
 assets=ROOT/'assets';reports=ROOT/'reports';selection=json.loads((assets/'candidate_selection.json').read_text())
 hold={r['name']:r['holdout_mrr25'] for r in selection['holdout_report']}
 dev={tuple(r['weights']):r['dev_oof_mrr25'] for r in selection['dev_grid']}
 shared={'dataset_version':3,'holdout_molecules':71,'validation_protocol':'identity_holdout_catalog_retrieval_v1; 85 development / 71 holdout identities; target structures remain in candidate catalog',
  'local_tested':True,'colab_tested':False,'public_lb_score':None,'public_lb_rank':None,'private_lb_score':None}
 record({**shared,'version':'2026-11-15.baseline.serial','model':'sparse retrieval + analogue fingerprints','cv_dev_mrr25':dev[(1.,0.)],
   'cv_holdout_mrr25':hold['analog'],'local_runtime_seconds':631.8731161669994,'kaggle_tested':False,
   'notes':'Historical serial implementation. Local source snapshot was superseded; no Git commit is retrospectively invented.'})
 audit=json.loads((reports/'kaggle_inference_passed/inference_audit.json').read_text())
 record({**shared,'version':'2026-11-15.baseline.parallel','model':'four-CPU canonical preparation + analogue retrieval','code_sha256':code_hash(),
   'kernel_version':6,'cv_dev_mrr25':dev[(1.,0.)],'cv_holdout_mrr25':hold['analog'],'local_runtime_seconds':138.9361858329994,
   'kaggle_runtime_seconds':audit['seconds'],'kaggle_tested':True,
   'notes':'Inference v5 completed, v6 has identical source and a 32400s timeout. Local optimization preserved all 400 predictions. Mac/Kaggle top-1 agrees for 400/400; four lower-rank lists differ. CV uses the fixed validation feature artifact, not a public LB score.'})
 record({**shared,'version':'2026-11-15.ranker.candidate','model':'50% analogue + 50% LightGBM ranker, reciprocal-rank fusion','code_sha256':code_hash(),
   'kernel_version':7,'cv_dev_mrr25':max(r['dev_oof_mrr25'] for r in selection['dev_grid']),
   'cv_holdout_mrr25':hold['selected'],'kaggle_tested':True,
   'notes':'OOF dev selection only. Holdout delta CI includes zero; no proven holdout gain. Candidate is not promoted to production weights. Neural/H2O/Synapse quality not validated.'})

def bind_commit(commit):
 path=ROOT/'VERSIONS.json';rows=json.loads(path.read_text())
 # Experiment workers have their own source hash. Bind only when the exact
 # tested bytes are present in this committed snapshot, not merely HEAD's name.
 needed={r.get('code_sha256') for r in rows if not r.get('git_commit') and r.get('code_sha256')}
 matching={}
 tracked=subprocess.run(['git','ls-tree','-r','--name-only',commit],cwd=ROOT,capture_output=True,text=True,check=True).stdout.splitlines()
 for name in tracked:
  p=ROOT/name
  if p.suffix!='.py' or not p.is_file():continue
  h=digest(p)
  if h not in needed or h in matching:continue
  committed=subprocess.run(['git','show',f'{commit}:{name}'],cwd=ROOT,capture_output=True,check=True).stdout
  if hashlib.sha256(committed).hexdigest()==h:matching[h]=name
 for row in rows:
  if row.get('git_commit'):continue
  h=row.get('code_sha256')
  if h==code_hash() or h in matching:
   binding={'version':row['version'],'git_commit':commit}
   if h in matching:binding['code_source_path']=matching[h];binding['git_binding_scope']='Committed snapshot contains exact worker source; not an invented historical execution commit'
   # A background run may have updated its status since rows was read. Apply
   # only binding fields so publication cannot revert a newer remote result.
   record(binding)

def main():
 p=argparse.ArgumentParser();sub=p.add_subparsers(dest='command',required=True)
 s=sub.add_parser('refresh');s.add_argument('--download',action='store_true')
 sub.add_parser('backfill')
 b=sub.add_parser('bind-commit');b.add_argument('commit')
 r=sub.add_parser('record');r.add_argument('file',type=Path)
 args=p.parse_args()
 if args.command=='refresh':print(json.dumps(refresh_leaderboard(args.download),indent=2))
 elif args.command=='backfill':backfill_verified();print('Verified model versions recorded; official LB scores remain unknown.')
 elif args.command=='bind-commit':bind_commit(args.commit);print('Current source records bound to Git commit.')
 else:record(json.loads(args.file.read_text()));print('Version recorded.')

if __name__=='__main__':main()
