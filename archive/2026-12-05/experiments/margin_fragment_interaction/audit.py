"""Fixed 2x2 margin and fragment intervention on the archived V5 development panels."""
from pathlib import Path
import json
import time

import numpy as np
import polars as pl

start = time.monotonic()
root = Path('/kaggle/input')
cols = ['key','cls','cond','cand_key','label','fusion','dmax','v2_int12w']
panel = (pl.scan_parquet(sorted(root.rglob('panels/*.parquet')))
         .filter((pl.col('subset')=='NP') & (pl.col('split')=='DEV'))
         .select(cols).collect())
prior = (pl.read_csv(next(root.rglob('pool_popularity.csv')),columns=['inchikey14','pop'])
         .group_by('inchikey14').agg(pl.col('pop').max()))
panel = panel.join(prior,left_on='cand_key',right_on='inchikey14',how='left',maintain_order='left')
rows = []
for (key,cls,cond), frame in panel.partition_by(['key','cls','cond'],as_dict=True,maintain_order=True).items():
    f = frame['fusion'].to_numpy().astype(float)
    d = frame['dmax'].to_numpy()
    base = (f-f.mean())/(f.std()+1e-9) + .15*frame['pop'].fill_null(0).to_numpy() + 10*(d>=.7)*(1+d)
    eligible = bool(d.max()<.7)
    frag = frame['v2_int12w'].to_numpy().astype(float)
    new = base + (.25*np.clip((frag-frag.mean())/(frag.std()+1e-9),-2,2) if eligible else 0.)
    assert np.isfinite(new).all() and frame['cand_key'].n_unique()==len(f) and frame['label'].sum()<=1
    second = float(np.partition(d, -2)[-2]) if len(d)>1 else 0.
    ambiguous = d.max() >= .7 and d.max()-second < .05
    margin = base - (10*(d>=.7)*(1+d) if ambiguous else 0.)
    for name,score in [('baseline',base),('fragment',new),('margin',margin),('both',margin+(new-base))]:
        hits = np.flatnonzero(frame['label'].to_numpy()[np.argsort(-score,kind='stable')[:25]])
        rank = int(hits[0])+1 if len(hits) else 0
        rows.append((key,cls,cond,eligible,name,1/rank if rank else 0.,int(rank==1),int(rank>0)))
metrics = ['mrr','top1','recall25']
df = pl.DataFrame(rows,schema=['key','cls','cond','eligible','version',*metrics],orient='row')
assert df.height==6000 and df['key'].n_unique()==300
out = Path('/kaggle/working')
df.write_parquet(out/'interaction_per_identity.parquet')
def comparison(group, first, second):
    a,b = (group.filter(pl.col('version')==v).group_by('key').agg(pl.col(metrics).mean()).sort('key') for v in (first,second))
    assert a['key'].to_list()==b['key'].to_list()
    dif = b.select(metrics).to_numpy()-a.select(metrics).to_numpy()
    idx = np.random.default_rng(41).integers(0,len(dif),(4000,len(dif)))
    ci = np.quantile(dif[idx].mean(axis=1),[.025,.975],axis=0)
    return dict(n=len(dif),better=int((dif[:,0]>0).sum()),worse=int((dif[:,0]<0).sum()),
                metrics={m:dict(baseline=a[m].mean(),candidate=b[m].mean(),delta=float(dif[:,i].mean()),ci=ci[:,i].tolist()) for i,m in enumerate(metrics)})
pairs = [('baseline','margin'),('baseline','both'),('fragment','both'),('margin','both'),('baseline','fragment')]
def contrasts(group):
    return {a+'_to_'+b:comparison(group,a,b) for a,b in pairs}
result = dict(pooled=contrasts(df),strata={'/'.join(k):contrasts(g) for k,g in df.partition_by(['cls','cond'],as_dict=True).items()},seconds=time.monotonic()-start)
(out/'interaction_audit.json').write_text(json.dumps(result,indent=2))
