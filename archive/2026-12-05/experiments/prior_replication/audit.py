"""Replay the three deployed ordering formulas on saved NP development panels."""
from pathlib import Path
import json
import numpy as np
import polars as pl

root = Path('/kaggle/input')
files = sorted(root.rglob('panels/*.parquet'))
assert files, 'Missing saved panels'
cols = ['mid','key','cls','cond','cand_key','label','fusion','dmax']
panel = (pl.scan_parquet(files).filter((pl.col('subset')=='NP') & (pl.col('split')=='DEV'))
         .select(cols).collect())
prior_path = next(root.rglob('pool_popularity.csv'))
prior = pl.read_csv(prior_path, columns=['inchikey14','pop'])
mask = np.load(prior_path.parent/'pool_src_mask.npy').reshape(-1)
flags = np.load(prior_path.parent/'pool_np.npy').reshape(-1)
assert len(mask)==len(flags)==prior.height
prior = prior.with_columns(pl.Series('spec',(mask&1)!=0),pl.Series('np',flags!=0)).group_by('inchikey14').agg(pl.col('pop','spec','np').max())
panel = panel.join(prior,left_on='cand_key',right_on='inchikey14',how='left',maintain_order='left')
rows=[]
for g in panel.partition_by(['mid','cls','cond'],maintain_order=True):
    fusion=g['fusion'].to_numpy().astype(float); direct=g['dmax'].to_numpy(); boost=10*(direct>=.7)*(1+direct)
    z=(fusion-fusion.mean())/(fusion.std()+1e-9)
    v5=z+.15*g['pop'].fill_null(0).to_numpy()+boost
    scores={'v4':fusion+boost,'v5':v5,'v5b':v5+.12*g['spec'].fill_null(False).to_numpy()+.12*g['np'].fill_null(False).to_numpy()}
    y=g['label'].to_numpy(); assert y.sum()<=1
    for name,score in scores.items():
        hits=np.flatnonzero(y[np.argsort(-score,kind='stable')[:25]])
        rank=int(hits[0])+1 if len(hits) else 0
        rows.append((g['key'][0],g['cls'][0],g['cond'][0],name,1/rank if rank else 0.,int(rank==1),int(rank>0)))
metrics=['mrr25','top1','recall25']
per=pl.DataFrame(rows,schema=['key','cls','cond','model',*metrics],orient='row').group_by('key','cls','cond','model').agg(pl.col(metrics).mean())
summary=per.group_by('cls','cond','model').agg(pl.len().alias('identities'),pl.col(metrics).mean()).sort('cls','cond','model')
assert set(summary['cond'])=={'clean','perturbed'}
out=Path('/kaggle/working');per.write_parquet(out/'per_identity.parquet');(out/'prior_audit.json').write_text(json.dumps({'population':'NP DEV with saved candidate panels; formula replay at panel precision','fingerprint_rmse':None,'rmse_reason':'Ranking formulas do not output fingerprint probabilities','scores':summary.to_dicts()},indent=2))
