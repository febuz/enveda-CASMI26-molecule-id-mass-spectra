"""Bounded GPU OOF-teacher distillation, independent of competition labels. No pandas."""
from pathlib import Path
import argparse,hashlib,json,time,importlib.util
assert importlib.util.find_spec('pandas') is None
import numpy as np
import polars as pl
import lightgbm as lgb
import torch
from analyze_v3 import with_gid,rr_table,boot,PARAMS
from analyze_v4 import load,proxies,MIX
from theory_ranker_dev import add_fp

def main():
 ap=argparse.ArgumentParser()
 for n in ('eval','train','fp','rankers','pop','out'):ap.add_argument('--'+n,type=Path,required=True)
 a=ap.parse_args();a.out.mkdir(parents=True,exist_ok=True);start=time.monotonic();torch.manual_seed(20261123);np.random.seed(20261123);torch.set_num_threads(2)
 assert torch.cuda.is_available(),'Requires remote GPU; no silent CPU training';device='cuda'
 tr=add_fp(with_gid(load(a.train,['TRAIN'])),a.fp,'train');ev=add_fp(with_gid(load(a.eval,['DEV'])),a.fp,'eval')
 assert not set(tr['key'].unique())&set(ev['key'].unique()),'identity overlap'
 rdir=next(p.parent for p in a.rankers.rglob('features.json') if p.parent.name=='Rplusfp');feats=json.loads((rdir/'features.json').read_text())
 pop=pl.read_csv(a.pop,columns=['inchikey14','pop'],schema_overrides={'inchikey14':pl.String,'pop':pl.Float64}).drop_nulls().group_by('inchikey14').agg(pl.col('pop').max());ev=ev.join(pop,left_on='cand_key',right_on='inchikey14',how='left',maintain_order='left').with_columns(pl.col('pop').fill_null(0.))
 tr=tr.filter(pl.col('label').any().over('gid'))
 halves={k:int(hashlib.sha256(k.encode()).hexdigest(),16)%2 for k in tr['key'].unique()};tr=tr.with_columns(pl.col('key').replace_strict(halves).alias('fold'))
 parts=[];folds=[]
 for h in (0,1):
  fit=tr.filter(pl.col('fold')!=h).sort('gid',maintain_order=True);valid=tr.filter(pl.col('fold')==h)
  assert not set(fit['key'])&set(valid['key'])
  ds=lgb.Dataset(fit.select(feats).to_numpy().astype(np.float32),label=fit['label'].cast(pl.Int32).to_numpy(),group=fit.group_by('gid',maintain_order=True).len()['len'].to_numpy(),feature_name=feats)
  teacher=lgb.train({**PARAMS,'seed':17,'bagging_seed':17,'feature_fraction_seed':17},ds,num_boost_round=400)
  valid=valid.with_columns(pl.Series('teacher_oof',teacher.predict(valid.select(feats).to_numpy().astype(np.float32),num_threads=4)))
  parts.append(valid);folds.append({'fold':h,'train_identities':fit['key'].n_unique(),'predicted_identities':valid['key'].n_unique(),'identity_overlap':0})
 tr=pl.concat(parts);z=lambda c:(pl.col(c)-pl.col(c).mean().over('gid'))/(pl.col(c).std(ddof=0).over('gid')+1e-9)
 tr=tr.with_columns(target=z('teacher_oof'),weight=1/pl.len().over('gid'))
 # Deterministic identity-bounded budget; do not use DEV to select training subsets.
 keys=sorted(tr['key'].unique(),key=lambda k:hashlib.sha256(('student-budget'+k).encode()).hexdigest())[:1000];tr=tr.filter(pl.col('key').is_in(keys))
 X=np.nan_to_num(tr.select(feats).to_numpy().astype(np.float32),nan=0.,posinf=0.,neginf=0.);mu=X.mean(0);sd=X.std(0);sd[sd<1e-6]=1
 X=np.clip((X-mu)/sd,-10,10);Y=np.clip(tr['target'].to_numpy().astype(np.float32),-8,8);L=tr['label'].to_numpy().astype(np.float32);W=tr['weight'].to_numpy().astype(np.float32);W/=W.mean()
 model=torch.nn.Sequential(torch.nn.Linear(len(feats),64),torch.nn.ReLU(),torch.nn.Linear(64,32),torch.nn.ReLU(),torch.nn.Linear(32,1)).to(device);optim=torch.optim.AdamW(model.parameters(),lr=.001,weight_decay=.0001)
 Xt=torch.tensor(X,device=device);yt=torch.tensor(Y,device=device);lt=torch.tensor(L,device=device);wt=torch.tensor(W,device=device)
 losses=[];t=time.monotonic()
 for epoch in range(8):
  perm=torch.randperm(len(Xt),device=device);total=0.
  for idx in perm.split(4096):
   pred=model(Xt[idx]).flatten();loss=(wt[idx]*(.75*(pred-yt[idx]).square()+.25*torch.nn.functional.binary_cross_entropy_with_logits(pred,lt[idx],reduction='none'))).mean();optim.zero_grad();loss.backward();optim.step();total+=float(loss.detach())*len(idx)
  losses.append(total/len(Xt));print(json.dumps({'epoch':epoch+1,'loss':losses[-1]}),flush=True)
 torch.cuda.synchronize();train_seconds=time.monotonic()-t
 evalX=np.nan_to_num(ev.select(feats).to_numpy().astype(np.float32),nan=0.,posinf=0.,neginf=0.);evalZ=np.clip((evalX-mu)/sd,-10,10);model.eval();times=[]
 with torch.inference_mode():
  for repeat in range(4):
   torch.cuda.synchronize();t=time.monotonic();student=np.concatenate([model(torch.tensor(b,device=device)).flatten().cpu().numpy() for b in np.array_split(evalZ,max(1,int(np.ceil(len(evalZ)/32768))))]);torch.cuda.synchronize();times.append(time.monotonic()-t)
 teachers=[lgb.Booster(model_file=str(p)) for p in sorted(rdir.glob('classmixed_ranker_seed*.txt'))];assert len(teachers)==3
 t=time.monotonic();base=np.mean([m.predict(evalX,num_threads=4) for m in teachers],axis=0);base_seconds=time.monotonic()-t
 ev=ev.with_columns(pl.Series('teacher',base),pl.Series('student',student)).with_columns(zt=z('teacher'),zs=z('student'));ev=ev.with_columns(blend=.8*pl.col('zt')+.2*pl.col('zs')).with_columns(zblend=z('blend'))
 tables={name:rr_table(ev,pl.col(c)+.15*pl.col('pop')) for name,c in [('baseline','zt'),('student','zs'),('ensemble','zblend')]}
 report={'status':'diagnostic_only_not_promotion_eligible','promotion_eligible':False,'scope':'Reused NP DEV, known catalog metadata problem. Teacher OOF excludes student TRAIN identities but upstream fp encoder exclusion requires separate verification. No HOLDOUT/competition labels.','gpu':torch.cuda.get_device_name(0),'architecture':[len(feats),64,32,1],'epochs':8,'teacher_folds':folds,'training_identities':len(keys),'training_rows':len(X),'losses':losses,'train_seconds':train_seconds,'teacher_cpu_inference_seconds':base_seconds,'student_gpu_inference_seconds_warm':times[1:],'hardware_limit':'CPU teacher versus GPU student is an end-to-end resource tradeoff, not equal-hardware algorithm speed proof. Feature-generation cost excluded.','metrics':{},'score_distillation_rmse':float(np.sqrt(np.mean((ev['zs'].to_numpy()-ev['zt'].to_numpy())**2))),'fingerprint_rmse':None,'fingerprint_rmse_reason':'No structural target bits evaluated; score distillation RMSE is a different metric.'}
 for name,tab in tables.items():
  report['metrics'][name]={'proxy':{c:proxies(tab,'DEV',c) for c in ['clean','perturbed']},'cells':{},'paired':{}}
  for cond in ['clean','perturbed']:
   for cls in ['class1','class2','class3']:
    q=tab.filter((pl.col('subset')=='NP')&(pl.col('cond')==cond)&(pl.col('cls')==cls));report['metrics'][name]['cells'][cond+'_'+cls]={'n':q.height,'mrr':float(q['rr'].mean()) if q.height else None,'top1':float(q['top1'].mean()) if q.height else None}
    if name!='baseline':report['metrics'][name]['paired'][cond+'_'+cls]=boot(tab,tables['baseline'],'DEV',cls,['NP'],cond)
 # Conditional error covariance across families; unordered spectra are not a time series.
 joined=tables['baseline'].select('key','cls','cond','rr').rename({'rr':'rr_teacher'}).join(tables['student'].select('key','cls','cond','rr').rename({'rr':'rr_student'}),on=['key','cls','cond']);corr=[]
 for (cls,cond),g in joined.group_by('cls','cond'):
  x=1-g['rr_teacher'].to_numpy();y=1-g['rr_student'].to_numpy();corr.append({'class':cls,'condition':cond,'n':len(x),'error_covariance':float(np.cov(x,y)[0,1]) if len(x)>1 else None,'error_correlation':float(np.corrcoef(x,y)[0,1]) if min(x.std(),y.std())>0 else None,'reason':'constant residuals' if min(x.std(),y.std())==0 else None})
 report['conditional_errors']=corr;report['seconds']=time.monotonic()-start
 torch.save(model.cpu().state_dict(),a.out/'student.pt');np.savez(a.out/'scaling.npz',mean=mu,std=sd);(a.out/'features.json').write_text(json.dumps(feats));(a.out/'student_report.json').write_text(json.dumps(report,indent=2));print(json.dumps({'done':True,'seconds':report['seconds']}))
if __name__=='__main__':main()
