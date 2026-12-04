"""Issue36: exploratory error mechanisms, not causal module attribution or confirmation."""
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path
import polars as pl

root=next(Path('/kaggle/input').rglob('v35_base.parquet')).parent
sha='fee11bf77d0d49057bf9df1f252faae8687884220c179061f052d131361e9fba'
assert hashlib.sha256((root/'v35_base.parquet').read_bytes()).hexdigest()==sha
base=pl.read_parquet(root/'v35_base.parquet').sort('gid','rank')
prior_path=next(Path('/kaggle/input').rglob('isomer_residual_oof.json'))
prior=json.loads(prior_path.read_text())
rows_path=prior_path.parent/'isomer_residual_oof_rows.parquet'
pred=pl.read_parquet(rows_path)
lookup={r['gid']:r for r in pred.iter_rows(named=True)}
assert len(lookup)==216
models={}
for model, expected in [('ice','21dc8591618a2a364b58452324ec833756a1212dcfbdda5dea8141a2e4721da9'),('gl','8503a311459e00e8476a0b5e922ce1b68baef0b124304601b245e110bdbc31c7')]:
 path=root/f'scores_{model}.jsonl';assert hashlib.sha256(path.read_bytes()).hexdigest()==expected
 acc=defaultdict(list)
 for line in path.open():
  r=json.loads(line)
  if r['cos'] is not None:acc[(r['gid'],r['smiles'])].append(r['cos'])
 models[model]={k:sum(v)/len(v) for k,v in acc.items()}
groups=defaultdict(list)
for r in base.iter_rows(named=True):
 if not r['truth_in_msg']:groups[r['gid']].append(r)
assert len(groups)==216
cases=[]
for gid, candidates in groups.items():
 truths=[r for r in candidates if r['label']==1];assert len(truths)<=1
 truth=truths[0] if truths else None;top=candidates[0]
 rank=int(truth['rank']) if truth else 0
 same=[r for r in candidates if truth and r['formula']==truth['formula']]
 before=[r for r in candidates if truth and r['rank']<rank]
 trace=dict(gid=gid,key=top['key'],cls=top['cls'],category='absent' if not truth else 'top1' if rank==1 else 'rank2_25' if rank<=25 else 'rank26_60',
            baseline_rank=rank,truth_formula=truth['formula'] if truth else None,top_formula=top['formula'],
            formula_first_slot=int(same[0]['rank']) if same else None,
            same_formula_pool_count=len(same) if truth else None,
            same_formula_before=sum(r['formula']==truth['formula'] for r in before) if truth else None,
            other_formula_before=sum(r['formula']!=truth['formula'] for r in before) if truth else None,
            exact_score_ties_before=sum(r['sc']==truth['sc'] for r in before) if truth else None,
            baseline_score_margin_top_minus_truth=float(top['sc']-truth['sc']) if truth else None,
            fixed_ice_rank=lookup[gid]['fixed_ice_rank'],fixed_ice_gl_rank=lookup[gid]['fixed_ice_gl_rank'],
            learned_rank=lookup[gid]['learned_rank'],shuffled_rank=lookup[gid]['learned_shuffled_rank'])
 for model, score in models.items():
  t=score.get((gid,truth['smiles'])) if truth else None
  s=score.get((gid,top['smiles']))
  available=[score.get((gid,r['smiles'])) for r in same]
  trace[model+'_truth_cos']=t;trace[model+'_top_cos']=s
  trace[model+'_truth_minus_top_cos']=t-s if t is not None and s is not None else None
  trace[model+'_same_formula_available']=sum(v is not None for v in available)
  trace[model+'_same_formula_rank_among_available']=1+sum(v>t for v in available if v is not None) if t is not None else None
 # Preserve all numeric cached score fields, but do not give them causal labels.
 trace['numeric_top_minus_truth']={name:float(top[name]-truth[name]) for name,dtype in base.schema.items()
    if truth and name not in ('rank','label') and dtype.is_numeric() and top[name] is not None and truth[name] is not None}
 cases.append(trace)
result={'scope':__doc__,'input_sha256':sha,'schema':{k:str(v) for k,v in base.schema.items()},
        'oof_result_sha256':hashlib.sha256(prior_path.read_bytes()).hexdigest(),
        'query_outcomes_sha256':hashlib.sha256(rows_path.read_bytes()).hexdigest(),
        'groups':216,'identities':108,'summary':{},'outside_top25_cases':[],
        'limitations':['Reused V26e fixed-top60 nonMSG proxy, not full V33a production or hidden test',
          'Forward interventions use previously frozen .5 weights and existing OOF outputs, not new inference',
          'No claim that score correlations are causes; absent truths need upstream candidate traces',
          'No hyperparameter or sample-test selection; no new model or official submission']}
for cls in ('class2','class3'):
 part=[r for r in cases if r['cls']==cls]
 for category in ('all','rank2_25','rank26_60'):
  selected=[r for r in part if category=='all' or r['category']==category]
  present=[r for r in selected if r['baseline_rank']>0]
  summary={'n':len(selected),'categories':dict(Counter(r['category'] for r in selected)),
     'same_formula_top1_when_wrong':sum(r['baseline_rank']>1 and r['truth_formula']==r['top_formula'] for r in present),
     'truth_formula_starts_at_rank1':sum(r['formula_first_slot']==1 for r in present),
     'same_formula_distractors_before':sum(r['same_formula_before'] for r in present),
     'other_formula_distractors_before':sum(r['other_formula_before'] for r in present),
     'cases_with_exact_ties_before':sum(r['exact_score_ties_before']>0 for r in present),
     'interventions':{}}
  for arm in ('fixed_ice','fixed_ice_gl','learned','shuffled'):
   summary['interventions'][arm]={'improved_rank':sum(0<r[arm+'_rank']<r['baseline_rank'] for r in present),
      'worsened_rank':sum(r[arm+'_rank']>r['baseline_rank'] for r in present),
      'rescued_into25':sum(r['baseline_rank']>25 and 0<r[arm+'_rank']<=25 for r in present),
      'pushed_out_of25':sum(0<r['baseline_rank']<=25 and r[arm+'_rank']>25 for r in present),
      'new_top1':sum(r['baseline_rank']>1 and r[arm+'_rank']==1 for r in present)}
  for model in ('ice','gl'):
   available=[r for r in present if r[model+'_truth_minus_top_cos'] is not None]
   summary[model]={'comparable_truth_top':len(available),
      'truth_outscores_top':sum(r[model+'_truth_minus_top_cos']>0 for r in available),
      'truth_ties_top':sum(r[model+'_truth_minus_top_cos']==0 for r in available)}
  result['summary'][cls+'/'+category]=summary
result['outside_top25_cases']=[r for r in cases if r['category']=='rank26_60']
assert len(result['outside_top25_cases'])==13
Path('/kaggle/working/rank_error_audit.json').write_text(json.dumps(result,indent=2,allow_nan=False))
Path('/kaggle/working/all_rank_error_cases.json').write_text(json.dumps(cases,indent=2,allow_nan=False))
print(json.dumps(result,indent=2,allow_nan=False))
