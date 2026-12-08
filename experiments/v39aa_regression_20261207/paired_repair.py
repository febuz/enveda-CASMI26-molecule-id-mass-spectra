"""Descriptive paired effect of the predeclared incumbent correction."""
from pathlib import Path
import hashlib,json
import numpy as np
import polars as pl
assert not str(Path.cwd()).startswith('/Users/')
p=Path('output/per_view.parquet');d=pl.read_parquet(p)
a=d.filter(pl.col('method')=='E1S_full_incumbent_counterfactual')
b=d.filter(pl.col('method')=='E1S_original_gate').select('view',pl.col('rr25').alias('old_rr'))
j=a.join(b,on='view',validate='1:1').with_columns((pl.col('rr25')-pl.col('old_rr')).alias('delta'))
keys=sorted(set(j['truth']));matrix=[];counts=[]
for key in keys:
 q=j.filter(pl.col('truth')==key)
 matrix.append([q.filter(pl.col('cls')==c)['delta'].mean() for c in ['class2','class3']])
 counts.append(q.filter(pl.col('cls')=='class2').height)
x=np.asarray(matrix);counts=np.asarray(counts);rng=np.random.default_rng(390712)
boot=np.asarray([(lambda ix:(x[ix]*counts[ix,None]).sum(0)/counts[ix].sum())(rng.integers(0,len(x),len(x))) for _ in range(10000)])
sha=lambda p:hashlib.file_digest(Path(p).open('rb'),'sha256').hexdigest()
report={'status':'DESCRIPTIVE_POSTHOC_REUSED_DEV','macro_delta':j['delta'].mean(),
 'macro_ci95':np.quantile(boot.mean(1),[.025,.975]).tolist(),
 'per_class':j.group_by('cls').agg(pl.len().alias('views'),pl.col('delta').mean(),(pl.col('delta')>0).sum().alias('improved'),(pl.col('delta')<0).sum().alias('worsened')).sort('cls').to_dicts(),
 'clusters':len(keys),'bootstrap_seed':390712,'gpu_used':False,'official_score_improvement_measured':False,
 'per_view_sha256':sha(p),'source_sha256':sha(__file__)}
Path('paired_repair_report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
