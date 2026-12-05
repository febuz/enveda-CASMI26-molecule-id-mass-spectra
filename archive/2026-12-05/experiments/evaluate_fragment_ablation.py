"""Select on grouped development OOF; evaluate the frozen choice once on audit.

MRR@25 is the competition metric. No model scores here are calibrated class
probabilities; log loss, Brier and RMSE are deliberately not fabricated.
"""
from pathlib import Path
import argparse,sys,json,hashlib,time
import numpy as np,pandas as pd,lightgbm as lgb
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from pipeline import FEATURES,rrf
from fragment_features import NAMES

def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def rr(y,s):
 order=np.argsort(-s,kind='stable')[:25];r=np.flatnonzero(y[order])
 return 1/(int(r[0])+1) if len(r) else 0.
def metrics(values):
 v=np.asarray(values);return {'mrr25':float(v.mean()),'top1':float((v==1).mean()),
   **{f'top{k}':float((v>=1/k).mean()) for k in [5,10,25]},'molecules':len(v)}
def fit(groups,features):
 ds=lgb.Dataset(np.concatenate([g['frame'][features].to_numpy(np.float32) for g in groups]),
   label=np.concatenate([g['y'] for g in groups]),group=[len(g['y']) for g in groups],feature_name=features)
 return lgb.train({'objective':'lambdarank','num_leaves':15,'max_depth':5,'learning_rate':.035,
   'min_data_in_leaf':40,'feature_fraction':.9,'num_threads':2,'seed':20261115,'verbosity':-1},ds,num_boost_round=120)

def main():
 p=argparse.ArgumentParser();p.add_argument('--out',required=True,type=Path);a=p.parse_args();start=time.monotonic()
 d=pd.read_parquet(a.out/'pairs.parquet');groups=[]
 for mid,f in d.groupby('molecule_id',sort=True):
  groups.append({'id':mid,'truth':f.truth_key.iloc[0],'split':f.split.iloc[0],
    'cohort':f.cohort.iloc[0],'frame':f,'y':f.label.to_numpy()})
 dev=[g for g in groups if g['split']=='dev'];audit=[g for g in groups if g['split']=='audit']
 assert len(audit)==120 and not set(g['truth'] for g in dev)&set(g['truth'] for g in audit)
 fold=lambda g:int(hashlib.sha256(g['truth'].encode()).hexdigest()[8:16],16)%3
 families={'base_ranker':FEATURES,'fragment_ranker':FEATURES+NAMES};oof={};grid=[]
 for name,features in families.items():
  scores={}
  for f in range(3):
   model=fit([g for g in dev if fold(g)!=f],features)
   for g in dev:
    if fold(g)==f:scores[g['id']]=model.predict(g['frame'][features].to_numpy(np.float32),num_threads=2)
  oof[name]=scores
  for weight in [0.,.25,.5,.75,1.]:
   values=[rr(g['y'],(1-weight)*rrf(g['frame'].analog)+weight*rrf(scores[g['id']])) for g in dev]
   grid.append({'family':name,'ranker_weight':weight,**metrics(values)})
 chosen=max(grid,key=lambda r:r['mrr25']);features=families[chosen['family']];model=fit(dev,features)
 model.save_model(str(a.out/'experimental_ranker.txt'))
 frozen={'created_utc':pd.Timestamp.now(tz='UTC').isoformat(),'chosen_on':'156 identity-grouped development OOF only',
  'chosen':chosen,'grid':grid,'features':features,'plan_sha256':digest(a.out/'frozen_plan.json'),
  'model_sha256':digest(a.out/'experimental_ranker.txt'),'pairs_sha256':digest(a.out/'pairs.parquet'),
  'production_promoted':False,'audit_used_for_selection':False}
 (a.out/'frozen_selection.json').write_text(json.dumps(frozen,indent=2))
 # The selection and model are persisted before computing any audit outcomes.
 by_name={'analog':[],'selected':[]};rows=[]
 for g in audit:
  raw=model.predict(g['frame'][features].to_numpy(np.float32),num_threads=2);w=chosen['ranker_weight']
  scores={'analog':rrf(g['frame'].analog),'selected':(1-w)*rrf(g['frame'].analog)+w*rrf(raw)}
  row={'molecule_id':g['id'],'cohort':g['cohort'],'candidate_recall':bool(g['y'].any())}
  for name,s in scores.items():
   v=rr(g['y'],s);by_name[name].append(v);row[name+'_rr']=v
  rows.append(row)
 table=pd.DataFrame(rows);table.to_csv(a.out/'audit_per_molecule.csv',index=False)
 rng=np.random.default_rng(20261115);bootstrap=[]
 # Fixed 60/60 cohort mixture; this is not the unknown hidden-test mixture.
 for _ in range(4000):
  ids=np.concatenate([rng.choice(table.index[table.cohort==c],60,replace=True) for c in ['np','synthetic']])
  bootstrap.append([table.loc[ids,'analog_rr'].mean(),table.loc[ids,'selected_rr'].mean()])
 boot=np.asarray(bootstrap);delta=np.asarray(by_name['selected'])-np.asarray(by_name['analog'])
 report={'version':'2026-11-15.fragment.audit','platform':'kaggle_cpu','primary_metric':'MRR@25',
  'selection_sha256':digest(a.out/'frozen_selection.json'),'audit_identities':120,'development_identities':len(dev),
  'metrics':{name:metrics(values) for name,values in by_name.items()},
  'per_cohort':{c:{name:metrics(table.loc[table.cohort==c,name+'_rr']) for name in by_name} for c in ['np','synthetic']},
  'absolute_mrr_delta':float(delta.mean()),'relative_mrr_change':float(delta.mean()/max(np.mean(by_name['analog']),1e-12)),
  'paired_stratified_bootstrap_delta95':np.quantile(boot[:,1]-boot[:,0],[.025,.975]).tolist(),
  'selected_mrr95':np.quantile(boot[:,1],[.025,.975]).tolist(),
  'candidate_recall':float(table.candidate_recall.mean()),'improved_identities':int((delta>0).sum()),
  'worsened_identities':int((delta<0).sum()),'unchanged_identities':int((delta==0).sum()),
  'seconds':time.monotonic()-start,'gold_probability':None,'target_gold_probability':.80,
  'gold_probability_reason':'No official score or validated local-to-private-rank calibration. Validation bootstrap is not probability of a gold medal.',
  'rmse':None,'rmse_reason':'Structure retrieval uses MRR@25, not regression.',
  'log_loss':None,'brier':None,'probability_metric_reason':'LambdaRank outputs are uncalibrated ranking scores.',
  'training':{'lightgbm':lgb.__version__,'gpu_used':False,'folds':3,'rounds':120},
  'validation_scope':'Unseen spectra/metric identities, but target structures remain in the candidate catalog; not de novo performance.',
  'production_promoted':False,'colab_tested':False}
 (a.out/'metrics.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2),flush=True)

if __name__=='__main__':main()
