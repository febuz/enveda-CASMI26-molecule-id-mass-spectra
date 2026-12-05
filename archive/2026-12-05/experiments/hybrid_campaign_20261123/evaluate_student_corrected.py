"""Remote HX01/02 scorer on frozen HX00 corrected parquet, no label-based feature choice."""
from pathlib import Path
import argparse,json,hashlib,time,importlib.util
assert importlib.util.find_spec('pandas') is None
import numpy as np
import polars as pl
import torch
from corrected_panels import assert_label_blind,rr_at25,lb,W

def gate_manifest(manifest,features,expected_contract_sha):
 if manifest.get('contract')!='HX-00 corrected panels v1':raise ValueError('Wrong HX contract')
 if manifest.get('self_sha256')!=expected_contract_sha:raise ValueError('Contract code hash mismatch')
 if manifest.get('exposure_hard_failures'):raise ValueError('Exposure failure')
 required={'eval_x_fitted_ranker_train','eval_x_new_train','eval_not_fpnet_safe'}
 if not required.issubset(manifest.get('exposure',{})):raise ValueError('Missing exposure checks')
 if any(manifest['exposure'][k]!=0 for k in required):raise ValueError('Exposure nonzero')
 assert_label_blind(features)
 return True

def main():
 ap=argparse.ArgumentParser()
 for n in ['contract-dir','student-dir','out']:ap.add_argument('--'+n,type=Path,required=True)
 ap.add_argument('--device',choices=['cpu','cuda'],default='cpu');a=ap.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 m=json.loads((a.contract_dir/'hx00_manifest.json').read_text());feats=json.loads((a.student_dir/'features.json').read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
 import corrected_panels
 gate_manifest(m,feats,sha(corrected_panels.__file__))
 q=a.contract_dir/'hx00_eval_corrected.parquet';assert sha(q)==m['eval_parquet_sha256'];d=pl.read_parquet(q)
 assert set(feats).issubset(d.columns);assert set(d['split'].unique())=={'DEV'},'Do not open CONFIRM in this diagnostic'
 report=json.loads((a.student_dir/'student_report.json').read_text());assert all(x['identity_overlap']==0 for x in report['teacher_folds'])
 scaling=np.load(a.student_dir/'scaling.npz');X=np.nan_to_num(d.select(feats).to_numpy().astype(np.float32),nan=0.,posinf=0.,neginf=0.);X=np.clip((X-scaling['mean'])/scaling['std'],-10,10)
 model=torch.nn.Sequential(torch.nn.Linear(len(feats),64),torch.nn.ReLU(),torch.nn.Linear(64,32),torch.nn.ReLU(),torch.nn.Linear(32,1));model.load_state_dict(torch.load(a.student_dir/'student.pt',map_location='cpu',weights_only=True));model.to(a.device).eval();torch.set_num_threads(4)
 times=[]
 with torch.inference_mode():
  for repeat in range(6):
   if a.device=='cuda':torch.cuda.synchronize()
   start=time.monotonic();pred=np.concatenate([model(torch.tensor(x,device=a.device)).flatten().cpu().numpy() for x in np.array_split(X,max(1,int(np.ceil(len(X)/32768))))])
   if a.device=='cuda':torch.cuda.synchronize()
   times.append(time.monotonic()-start)
 d=d.with_columns(pl.Series('student',pred));z=lambda c:(pl.col(c)-pl.col(c).mean().over('gid'))/(pl.col(c).std(ddof=0).over('gid')+1e-9)
 d=d.with_columns(zb=z('b_rfp'),zs=z('student')).with_columns(blend=.8*pl.col('zb')+.2*pl.col('zs'));d=d.with_columns(zblend=z('blend'));tabs={n:rr_at25(d,pl.col(c)+.15*pl.col('pop_e1')) for n,c in [('B','zb'),('student','zs'),('ensemble','zblend')]}
 out={'protocol':'HX01/02 corrected DEV only','promotion_eligible':False,'stress_status':'not evaluable on clean-only source','fresh_confirmation':'not opened','device':a.device,'student_warm_seconds':times[1:],'scorer_time_p50':float(np.median(times[1:])),'scorer_time_p95':float(np.quantile(times[1:],.95)),'end_to_end_speedup':None,'end_to_end_reason':'Only scoring timed, no generation/feature costs; B timing not measured in this worker','inputs':{'contract_sha':m['self_sha256'],'parquet_sha':m['eval_parquet_sha256'],'student_sha':sha(a.student_dir/'student.pt'),'feature_sha':sha(a.student_dir/'features.json')},'results':{}}
 for name,t in tabs.items():out['results'][name]={'weighted_mrr':lb(t),'classes':{c:{'n':(g:=t.filter(pl.col('cls')==c)).height,'mrr':float(g['rr'].mean()) if g.height else None,'top1':float(g['top1'].mean()) if g.height else None} for c in W}};t.write_parquet(a.out/(name+'_per_identity.parquet'))
 (a.out/'corrected_student_report.json').write_text(json.dumps(out,indent=2));print(json.dumps(out))
if __name__=='__main__':main()
