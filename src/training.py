"""Training functions shared across Colab and Kaggle compatibility tests."""
from pathlib import Path
import time,json,hashlib,os
import numpy as np,pandas as pd
from pipeline import identity,fp,sequence,make_lstm,read_selected,FEATURES,rrf,pair_features

def train_neural(train,assets,out,max_structures=100000,epochs=10,budget_seconds=5*3600,require_gpu=True):
 import torch
 import pyarrow.parquet as pq
 from pipeline import KNOWN_IDENTITIES
 out=Path(out);out.mkdir(parents=True,exist_ok=True);torch.manual_seed(20261114);np.random.seed(20261114)
 if require_gpu and not torch.cuda.is_available():raise RuntimeError('Select a Colab GPU runtime before starting training')
 device='cuda' if torch.cuda.is_available() else 'cpu';torch.set_num_threads(min(4,os.cpu_count() or 1))
 cachefile=out/'canonical_candidates.parquet'
 if cachefile.exists():
  cached=pd.read_parquet(cachefile,columns=['smiles','metric_key','canonical_smiles'])
  KNOWN_IDENTITIES.update({s:(k,v) for s,k,v in zip(cached.smiles,cached.metric_key,cached.canonical_smiles) if isinstance(k,str)})
  identity.cache_clear();del cached
 if max_structures<=512:
  refs=pd.read_parquet(Path(assets)/'references.parquet')
 else:
  # Retrieval-library sampling must not limit the diversity of neural training.
  refs=pq.read_table(train,columns=['normalized_smiles','inchikey14']).to_pandas()
  refs['row_id']=np.arange(len(refs));refs=refs.drop_duplicates('inchikey14').copy()
 if max_structures<=512:
  refs=refs.sample(min(len(refs),max_structures*2),random_state=20261114).copy()
 # Deterministic identity grouping BEFORE splitting, including tautomer aliases.
 refs=refs.copy();refs['identity']=[x[0] if x else None for x in (identity(s) for s in refs.normalized_smiles)]
 refs=refs.dropna(subset=['identity']).copy()
 refs['split']=refs.identity.map(lambda k:int(hashlib.sha256(k.encode()).hexdigest()[:8],16)%10)
 forbidden=set()
 manifest=Path(assets)/'validation_manifest.parquet'
 if manifest.exists():forbidden=set(pd.read_parquet(manifest,columns=['truth_key']).truth_key)
 allowed=refs[(refs.split<8)&~refs.identity.isin(forbidden)].drop_duplicates('identity')
 train_rows=allowed.sample(min(max_structures,len(allowed)),random_state=20261114).sort_values('row_id')
 peaks=read_selected(train,train_rows.row_id)
 x=np.asarray([sequence(m,v,p) for m,v,p in zip(peaks.ms2_mzs,peaks.ms2_normalized_intensities,peaks.precursor_mz)])
 y=np.asarray([np.asarray(fp(identity(s)[1]),dtype=np.float32) for s in train_rows.normalized_smiles])
 assert len(x)==len(y)
 assert not set(train_rows.identity)&forbidden
 signature=hashlib.sha256('\n'.join(train_rows.identity).encode()).hexdigest()
 model=make_lstm().to(device);opt=torch.optim.Adam(model.parameters(),lr=.001)
 scaler=torch.amp.GradScaler('cuda',enabled=device=='cuda');start=time.monotonic();checkpoint=out/'bilstm_checkpoint.pt';first_epoch=0;history=[]
 if checkpoint.exists():
  ck=torch.load(checkpoint,map_location=device,weights_only=False)
  if ck.get('train_ids_sha256')!=signature:raise RuntimeError('Checkpoint training identities differ; select a fresh output directory')
  model.load_state_dict(ck['model']);opt.load_state_dict(ck['optimizer']);first_epoch=ck['epoch']+1;history=ck['history']
  if 'scaler' in ck:scaler.load_state_dict(ck['scaler'])
 batch=256 if device=='cuda' else 32;reserve=min(120.,max(1.,budget_seconds*.1));steps_run=0
 for epoch in range(first_epoch,epochs):
  if time.monotonic()-start>budget_seconds-reserve:break
  model.train();order=np.random.default_rng(20261114+epoch).permutation(len(x));losses=[]
  for first in range(0,len(x),batch):
   if time.monotonic()-start>budget_seconds-reserve:break
   ix=order[first:first+batch];xb=torch.from_numpy(x[ix]).to(device);yb=torch.from_numpy(y[ix]).to(device)
   opt.zero_grad(set_to_none=True)
   with torch.autocast(device_type=device,dtype=torch.float16,enabled=device=='cuda'):
    loss=torch.nn.functional.binary_cross_entropy_with_logits(model(xb),yb,pos_weight=torch.tensor(8.,device=device))
   scaler.scale(loss).backward();scaler.step(opt);scaler.update();losses.append(float(loss.detach()));steps_run+=1
  history.append({'epoch':epoch,'mean_bce':float(np.mean(losses)) if losses else None,'seconds':time.monotonic()-start})
  tmp=checkpoint.with_suffix('.partial');torch.save({'model':model.state_dict(),'optimizer':opt.state_dict(),'scaler':scaler.state_dict(),
    'epoch':epoch,'history':history,'train_ids_sha256':signature},tmp);tmp.replace(checkpoint)
 torch.save(model.state_dict(),out/'bilstm.pt')
 train_rows[['row_id','identity','split']].to_parquet(out/'neural_train_manifest.parquet',index=False)
 report={'device':device,'train_structures':len(train_rows),'parameters':sum(p.numel() for p in model.parameters()),'history':history,
   'seconds':time.monotonic()-start,'optimizer_steps_this_run':steps_run,
   'status':'trained; not selected until identity-held-out candidate ranking validation passes' if steps_run else 'no new training steps; checkpoint/export only'}
 (out/'neural_report.json').write_text(json.dumps(report,indent=2));return report

def select_ranker(pairs,out):
 """Grouped OOF dev selection; holdout is never used to choose a weight."""
 import lightgbm as lgb
 out=Path(out);out.mkdir(parents=True,exist_ok=True);d=pd.read_parquet(pairs);groups=[]
 for mid,g in d.groupby('molecule_id',sort=True):
  groups.append({'id':mid,'truth':g.truth_key.iloc[0],'split':g.split.iloc[0],
   'x':g[FEATURES].to_numpy(np.float32),'y':g.label.to_numpy()})
 dev=[g for g in groups if g['split']=='dev'];hold=[g for g in groups if g['split']=='holdout']
 if len(dev)<6:raise ValueError('At least 6 development identities needed')
 def fold(g):return int(hashlib.sha256(g['truth'].encode()).hexdigest()[8:16],16)%3
 def fit(gs):
  data=lgb.Dataset(np.concatenate([g['x'] for g in gs]),label=np.concatenate([g['y'] for g in gs]),group=[len(g['x']) for g in gs],feature_name=FEATURES)
  return lgb.train({'objective':'lambdarank','num_leaves':15,'max_depth':5,'learning_rate':.035,'min_data_in_leaf':40,'feature_fraction':.9,
                   'num_threads':2,'seed':20261114,'verbosity':-1},data,num_boost_round=120)
 def rr(g,s):
  order=np.argsort(-s,kind='stable')[:25];r=[i for i,j in enumerate(order,1) if g['y'][j]];return 1/r[0] if r else 0.
 oof={}
 for f in range(3):
  model=fit([g for g in dev if fold(g)!=f])
  for g in dev:
   if fold(g)==f:oof[g['id']]=model.predict(g['x'],num_threads=2)
 grid=[]
 for w in [(1.,0.),(.75,.25),(.5,.5),(.25,.75),(0.,1.)]:
  score=np.mean([rr(g,w[0]*rrf(g['x'][:,0])+w[1]*rrf(oof[g['id']])) for g in dev]);grid.append({'weights':w,'dev_oof_mrr25':float(score)})
 chosen=max(grid,key=lambda x:x['dev_oof_mrr25']);model=fit(dev);model.save_model(str(out/'lightgbm_ranker.txt'))
 reports=[];per_molecule=[];rr_by_name={}
 for name,w in [('analog',(1.,0.)),('selected',chosen['weights'])]:
  values=[rr(g,w[0]*rrf(g['x'][:,0])+w[1]*rrf(model.predict(g['x'],num_threads=2))) for g in hold]
  rr_by_name[name]=np.asarray(values)
  reports.append({'name':name,'holdout_mrr25':float(np.mean(values))})
  for g,v in zip(hold,values):per_molecule.append({'molecule_id':g['id'],'channel':name,'rr':v})
 pd.DataFrame(per_molecule).to_csv(out/'ranker_holdout_per_molecule.csv',index=False)
 delta=rr_by_name['selected']-rr_by_name['analog'];rng=np.random.default_rng(20261114)
 ci=np.quantile(delta[rng.integers(0,len(delta),size=(2000,len(delta)))].mean(1),[.025,.975]).tolist()
 selection={'weights':chosen['weights'],'features':FEATURES,'dev_grid':grid,'holdout_report':reports,'method':'molecule-grouped OOF; RRF(10+rank)',
   'paired_bootstrap_holdout_delta_95pct':ci,'neural_selected':False,
   'note':'Neural model requires its own OOF candidate scores before ensemble promotion.'}
 (out/'selection.json').write_text(json.dumps(selection,indent=2));return selection

def h2o_automl(pairs,out,seconds=600):
 """Optional Colab CPU model search; native H2O MOJO exported, never a Spark dependency in inference."""
 import h2o
 from h2o.automl import H2OAutoML
 out=Path(out);out.mkdir(parents=True,exist_ok=True);d=pd.read_parquet(pairs);dev=d[d.split=='dev'].copy();hold=d[d.split=='holdout'].copy()
 dev['fold_id']=dev.truth_key.map(lambda s:int(hashlib.sha256(s.encode()).hexdigest()[:8],16)%3)
 h2o.init(max_mem_size='4G',nthreads=4)
 tr=h2o.H2OFrame(dev[FEATURES+['label','fold_id']]);tr['label']=tr['label'].asfactor()
 aml=H2OAutoML(max_runtime_secs=seconds,max_models=8,seed=20261114,exclude_algos=['DeepLearning','XGBoost'],sort_metric='logloss')
 aml.train(x=FEATURES,y='label',training_frame=tr,fold_column='fold_id')
 mojo=aml.leader.download_mojo(path=str(out),get_genmodel_jar=True)
 result={'mojo':str(mojo),'leader':aml.leader.model_id,'status':'candidate only; evaluate MRR and complementarity before selecting'}
 (out/'h2o_report.json').write_text(json.dumps(result,indent=2));return result

def synapse_ranker(spark,pairs,out):
 """Optional already-configured Spark/Synapse session; never provisions Azure.

 This is a candidate training branch, not a validated additional ensemble member.
 Grouped OOF scoring and native-booster parity are required before promotion.
 """
 from pyspark.ml.feature import VectorAssembler
 from pyspark.sql import functions as F
 from synapse.ml.lightgbm import LightGBMRanker
 out=Path(out);out.mkdir(parents=True,exist_ok=True)
 data=spark.read.parquet(str(pairs)).where(F.col('split')=='dev')
 # Keep every query group together and fix feature order.
 data=data.repartition('molecule_id').sortWithinPartitions('molecule_id','key')
 data=VectorAssembler(inputCols=FEATURES,outputCol='features').transform(data)
 model=LightGBMRanker(objective='lambdarank',featuresCol='features',labelCol='label',groupCol='molecule_id',
       numLeaves=15,maxDepth=5,numIterations=120,learningRate=.035,numThreads=2,baggingSeed=20261114).fit(data)
 path=out/'synapse_lightgbm_native';model.saveNativeModel(str(path),overwrite=True)
 (out/'synapse_report.json').write_text(json.dumps({'native_path':str(path),'features':FEATURES,
    'status':'training candidate; OOF MRR and native inference parity not yet evaluated'},indent=2))
 return model
