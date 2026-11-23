"""Fixed reference-set normalization vs full-pool normalization, corrected NP DEV only.
No model training, no weight selection. Reused development, never independent confirmation.
"""
from pathlib import Path
import argparse,json,time,importlib.util
assert importlib.util.find_spec('pandas') is None
import polars as pl
import numpy as np
import lightgbm as lgb
from analyze_v3 import with_gid,boot
from analyze_v4 import load
from analyze_t9 import add_fp_gaps
from analyze_t2u import W

def evaluate(x,refnorm,feats,models):
 raw=np.mean([m.predict(x.select(feats).to_numpy().astype(np.float32),num_threads=4) for m in models],axis=0);x=x.with_columns(pl.Series('raw',raw))
 if refnorm:
  stats=x.filter(~pl.col('simulated_generated')).group_by('gid').agg(pl.col('raw').mean().alias('mu'),pl.col('raw').std(ddof=0).alias('sd'),pl.len().alias('nref'))
  x=x.join(stats,on='gid',how='left');missing=x.filter(pl.col('mu').is_null())['gid'].n_unique()
  # Explicit fallback to full-pool scale when there is no catalogue reference.
  x=x.with_columns(pl.col('mu').fill_null(pl.col('raw').mean().over('gid')).alias('mu'),pl.col('sd').fill_null(pl.col('raw').std(ddof=0).over('gid')).alias('sd'));sc=(pl.col('raw')-pl.col('mu'))/(pl.col('sd')+1e-9)+.15*pl.col('pop_e1')
 else:
  missing=0;sc=(pl.col('raw')-pl.col('raw').mean().over('gid'))/(pl.col('raw').std(ddof=0).over('gid')+1e-9)+.15*pl.col('pop_e1')
 x=x.with_columns(score=sc).with_columns(rank=pl.col('score').rank('ordinal',descending=True).over('gid'))
 rr=x.group_by('key','cls').agg(pl.when(pl.col('label')).then(pl.col('rank')).otherwise(None).min().alias('rank')).with_columns(rr=pl.when(pl.col('rank')<=25).then(1/pl.col('rank')).otherwise(0.).fill_null(0.),top1=(pl.col('rank')==1).fill_null(False).cast(pl.Float64))
 return rr,missing

def main():
 ap=argparse.ArgumentParser()
 for n in ('rankers','pop','popfull','out'):ap.add_argument('--'+n,type=Path,required=True)
 ap.add_argument('--panels',type=Path,action='append',required=True);a=ap.parse_args();a.out.mkdir(parents=True,exist_ok=True);start=time.monotonic()
 rdir=next(p.parent for p in a.rankers.rglob('features.json') if p.parent.name=='Rplusfp');feats=json.loads((rdir/'features.json').read_text());models=[lgb.Booster(model_file=str(p)) for p in sorted(rdir.glob('classmixed_ranker_seed*.txt'))]
 pop=pl.read_csv(a.pop,columns=['inchikey14','pop'],schema_overrides={'inchikey14':pl.String,'pop':pl.Float64}).drop_nulls().group_by('inchikey14').agg(pl.col('pop').max());ppop=dict(pl.read_parquet(a.popfull,columns=['std_ik14','pop']).group_by('std_ik14').agg(pl.col('pop').max()).iter_rows())
 x=with_gid(pl.concat([load(p,['DEV']) for p in a.panels],how='vertical_relaxed')).filter(pl.col('cond')=='clean');x=add_fp_gaps(x).join(pop,left_on='cand_key',right_on='inchikey14',how='left',maintain_order='left').with_columns(pl.col('pop').fill_null(0.));novel=(pl.col('catv')=='novel')&pl.col('label')
 x=x.with_columns(pl.col('parent_key').replace_strict(ppop,default=0.,return_dtype=pl.Float64).alias('parent_pop'),pl.col('truth_parent_key').replace_strict(ppop,default=0.,return_dtype=pl.Float64).alias('truth_parent_pop'))
 x=x.with_columns(pl.when(novel).then(0.).otherwise(pl.col('coconut')).alias('coconut'),pop_e1=pl.when(novel).then(pl.col('truth_parent_pop')-1.).when(pl.col('expansion')).then(pl.col('parent_pop')-1.).otherwise(pl.col('pop')),simulated_generated=pl.col('expansion')|novel)
 assert x.filter(novel & (pl.col('coconut')!=0)).height==0
 # Truth flag used only to reproduce a declared novel-origin simulation, not an inference feature.
 arms={};fallback={}
 for variant,data in [('E1',x.filter((pl.col('t2')=='')&~(novel&(pl.col('truth_src')=='t2')))),('E1T2',x)]:
  for mode in [False,True]:
   name=variant+('_reference' if mode else '_full');arms[name],fallback[name]=evaluate(data,mode,feats,models)
 out={'protocol':'RN-01 fixed .15 prior; catalogue-only normalisation vs full-pool normalisation; corrected novel-origin simulation; clean reused NP DEV; no independent confirmation','promotion_eligible':False,'rows':x.height,'panel_shards':len(a.panels),'fallback_groups':fallback,'arms':{},'comparisons':{},'stress_mrr':None,'stress_reason':'T2u source panels in this diagnostic contain clean condition only','fingerprint_rmse':None,'fingerprint_reason':'No new bit-probability predictor','truth_usage':'Labels only for outcomes and correction of simulated novel-row origin metadata. Deployment must use actual generation provenance, never truth flags.'}
 for n,t in arms.items():out['arms'][n]={c:{'n':t.filter(pl.col('cls')==c).height,'mrr':float(t.filter(pl.col('cls')==c)['rr'].mean()),'top1':float(t.filter(pl.col('cls')==c)['top1'].mean())} for c in W}
 rng=np.random.default_rng(20261123)
 for n,b in [('E1T2_reference','E1T2_full'),('E1_reference','E1_full'),('E1T2_reference','E1_full')]:
  j=arms[n].join(arms[b],on=['key','cls'],suffix='_base');keys=sorted(j['key'].unique());d={c:dict(j.filter(pl.col('cls')==c).select('key',(pl.col('rr')-pl.col('rr_base')).alias('d')).iter_rows()) for c in W};point=sum(W[c]*np.mean(list(d[c].values())) for c in W)
  # Same sampled identities shared across classes; preserves cross-class dependence.
  vals=[]
  for _ in range(2000):
   pick=rng.choice(keys,len(keys),replace=True);vals.append(sum(W[c]*np.mean([d[c][k] for k in pick if k in d[c]]) for c in W))
  out['comparisons'][n+'__vs__'+b]={'weighted_delta':float(point),'ci95':[float(np.quantile(vals,.025)),float(np.quantile(vals,.975))],'identities':len(keys),'decision':'exploratory_only'}
 out['seconds']=time.monotonic()-start;(a.out/'reference_normalization.json').write_text(json.dumps(out,indent=2));print(json.dumps(out),flush=True)
if __name__=='__main__':main()
