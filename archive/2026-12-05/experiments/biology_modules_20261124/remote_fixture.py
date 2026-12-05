"""Remote synthetic contract fixtures only; no chemistry/model-quality claims."""
from pathlib import Path
import json,sys
import polars as pl
from rerank import rerank,all_masks
base=pl.DataFrame({'query_id':['q1','q1','q2','q2'],'candidate_key':['a','b','c','d'],'v17_score':[.6,.5,.2,.1],'v17_rank':[1,2,1,2]})
rows=[]
for i,module in enumerate(['M1','M2','M3','M4','M5']):
 rows.append({'query_id':'q1','candidate_key':'b','module_id':module,'relation_id':'shared' if module in ('M1','M4') else 'r'+str(i),'family_id':'shared_family' if module in ('M1','M4') else 'f'+str(i),'source_id':'synthetic_fixture','raw_score':.8,'confidence':1.})
evidence=pl.DataFrame(rows);weights={m:.2 for m in ['M1','M2','M3','M4','M5']}
all_off=rerank(base,evidence,'00000',weights)
checks={'all32_unique':len(set(all_masks()))==32,'baseline_ranks_preserved':all_off['rank'].to_list()==base['v17_rank'].to_list(),'baseline_scores_preserved':all_off['rank_score'].to_list()==base['v17_score'].to_list()}
for mask in all_masks():
 r=rerank(base,evidence,mask,weights)
 assert r.height==base.height and set(r.select('query_id','candidate_key').iter_rows())==set(base.select('query_id','candidate_key').iter_rows())
checks['all32_candidate_pools_identical']=True
for module,mask in [('M1','10000'),('M2','01000'),('M3','00100'),('M4','00010'),('M5','00001')]:
 checks[module+'_standalone']=rerank(base,evidence,mask,weights).filter(pl.col('candidate_key')=='b')['rank'].item()==1
single=rerank(base,evidence,'10000',weights).filter(pl.col('candidate_key')=='b')['bio_delta'].item()
shared=rerank(base,evidence,'10010',weights).filter(pl.col('candidate_key')=='b')['bio_delta'].item()
checks['shared_relation_not_double_counted']=single==shared
checks['row_order_invariant']=rerank(base,evidence.reverse(),'11111',weights).equals(rerank(base,evidence,'11111',weights))
for name,b,e in [('labels_rejected',base.with_columns(pl.lit(1).alias('label')),evidence),('new_candidates_rejected',base,evidence.with_columns(pl.lit('unknown').alias('candidate_key'))),('lineage_conflict_rejected',base,pl.concat([evidence,evidence.head(1).with_columns(pl.lit('other').alias('family_id'))]))]:
 try:rerank(b,e,'11111',weights)
 except ValueError:checks[name]=True
 else:checks[name]=False
checks['no_pandas']='pandas' not in sys.modules
report={'status':'passed_contract_only' if all(checks.values()) else 'failed','checks':checks,'all32_masks_executed':True,'fixture':'synthetic mechanical features, not real biological data','MRR_gain':None,'RMSE_gain':None,'quality_validated_modules':[],'CONFIRM_opened':False,'official_submission_requested':False}
Path('/kaggle/working/biology_contract_report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report));assert all(checks.values())
