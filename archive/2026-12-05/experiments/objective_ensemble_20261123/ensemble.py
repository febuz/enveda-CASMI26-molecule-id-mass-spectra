"""Fixed LambdaRank + XE_NDCG_MART diagnostic, no selection on public LB."""
from pathlib import Path
import argparse,json,time,importlib.util,hashlib
assert importlib.util.find_spec('pandas') is None
import numpy as np
import polars as pl
import lightgbm as lgb
from analyze_v3 import with_gid,rr_table,boot,PARAMS,SEEDS
from analyze_v4 import load,proxies,cellv,MIX
from theory_ranker_dev import add_fp

def main():
 ap=argparse.ArgumentParser()
 for n in ('eval','train','fp','rankers','pop','out'):ap.add_argument('--'+n,type=Path,required=True)
 a=ap.parse_args();a.out.mkdir(parents=True,exist_ok=True);start=time.monotonic()
 ev=add_fp(with_gid(load(a.eval,['DEV'])),a.fp,'eval');tr=add_fp(with_gid(load(a.train,['TRAIN'])),a.fp,'train')
 assert not set(tr['key'].unique())&set(ev['key'].unique()),'train/eval identity overlap'
 rdir=next(p.parent for p in a.rankers.rglob('features.json') if p.parent.name=='Rplusfp');feats=json.loads((rdir/'features.json').read_text())
 models=[lgb.Booster(model_file=str(p)) for p in sorted(rdir.glob('classmixed_ranker_seed*.txt'))];assert len(models)==3
 objectives=[m.dump_model()['objective'] for m in models];assert all('lambdarank' in o for o in objectives),objectives
 pop=pl.read_csv(a.pop,columns=['inchikey14','pop'],schema_overrides={'inchikey14':pl.String,'pop':pl.Float64}).drop_nulls().group_by('inchikey14').agg(pl.col('pop').max())
 ev=ev.join(pop,left_on='cand_key',right_on='inchikey14',how='left',maintain_order='left').with_columns(pl.col('pop').fill_null(0.))
 X=ev.select(feats).to_numpy().astype(np.float32);tim=time.monotonic();base=np.mean([m.predict(X,num_threads=4) for m in models],axis=0);base_s=time.monotonic()-tim
 tr=tr.filter(pl.col('label').any().over('gid')).sort('gid',maintain_order=True);sizes=tr.group_by('gid',maintain_order=True).len()['len'].to_numpy();trainX=tr.select(feats).to_numpy().astype(np.float32)
 new=[];train_time=[];infer_time=[]
 for seed in SEEDS:
  ds=lgb.Dataset(trainX,label=tr['label'].cast(pl.Int32).to_numpy(),group=sizes,feature_name=feats)
  params={k:v for k,v in PARAMS.items() if not k.startswith('lambdarank_')};params.update(objective='rank_xendcg',seed=seed,bagging_seed=seed,feature_fraction_seed=seed,objective_seed=seed)
  t=time.monotonic();m=lgb.train(params,ds,num_boost_round=400);train_time.append(time.monotonic()-t);t=time.monotonic();new.append(m.predict(X,num_threads=4));infer_time.append(time.monotonic()-t);m.save_model(str(a.out/f'xendcg_seed{seed}.txt'));print(json.dumps({'seed':seed,'train_seconds':train_time[-1]}),flush=True)
 ev=ev.with_columns(pl.Series('lambda_score',base),pl.Series('xe_score',np.mean(new,axis=0)))
 z=lambda c:(pl.col(c)-pl.col(c).mean().over('gid'))/(pl.col(c).std(ddof=0).over('gid')+1e-9)
 ev=ev.with_columns(zlambda=z('lambda_score'),zxe=z('xe_score')).with_columns(mixed=.5*pl.col('zlambda')+.5*pl.col('zxe'))
 # Fixed, preregistered 50:50 blend; same parent prior once, not per member.
 ev=ev.with_columns(zmixed=z('mixed'));prior=.15*pl.col('pop')
 tables={n:rr_table(ev,pl.col(c)+prior) for n,c in [('baseline','zlambda'),('xe_only','zxe'),('ensemble','zmixed')]}
 report={'scope':'Exploratory reused NP DEV with reported truth-row metadata leakage. No HOLDOUT/CONFIRM or competition labels. Router/fp upstream exposure not resolved. Not eligible for promotion.','promotion_eligible':False,'baseline_objectives':objectives,'seeds':list(SEEDS),'blend_lambda_weight':.5,'lightgbm_version':lgb.__version__,'rows':ev.height,'train_rows':tr.height,'train_seconds':train_time,'base_inference_seconds':base_s,'xe_inference_seconds':infer_time,'fingerprint_rmse':None,'fingerprint_rmse_reason':'Encoder unchanged; structural target bits not evaluated. Ranking scores are not calibrated probabilities.','metrics':{}}
 for name,t in tables.items():
  report['metrics'][name]={'proxy':{c:proxies(t,'DEV',c) for c in ['clean','perturbed']},'cells':{},'paired':{}}
  for c in ['clean','perturbed']:
   for cls in ['class1','class2','class3']:
    q=t.filter((pl.col('cond')==c)&(pl.col('cls')==cls)&(pl.col('subset')=='NP'))
    report['metrics'][name]['cells'][c+'_'+cls]={'n':q.height,'mrr25':float(q['rr'].mean()) if q.height else None,'top1':float(q['top1'].mean()) if q.height else None}
    if name!='baseline':report['metrics'][name]['paired'][c+'_'+cls]=boot(t,tables['baseline'],'DEV',cls,['NP'],c)
 report['seconds']=time.monotonic()-start
 (a.out/'objective_ensemble.json').write_text(json.dumps(report,indent=2));print(json.dumps({'done':True,'seconds':report['seconds']}),flush=True)
if __name__=='__main__':main()
