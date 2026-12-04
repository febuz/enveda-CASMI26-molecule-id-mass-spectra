"""Issue36: inspect missing/zero forward predictions for frozen rank26-60 cases."""
import hashlib,json
from collections import Counter,defaultdict
from pathlib import Path
import polars as pl
root=next(Path('/kaggle/input').rglob('v35_base.parquet')).parent
assert hashlib.sha256((root/'v35_base.parquet').read_bytes()).hexdigest()=='fee11bf77d0d49057bf9df1f252faae8687884220c179061f052d131361e9fba'
b=pl.read_parquet(root/'v35_base.parquet')
selected=b.filter((~pl.col('truth_in_msg'))&(pl.col('label')==1)&(pl.col('rank')>25))
assert selected.height==13
wanted={r['gid']:r for r in selected.iter_rows(named=True)}
result={'scope':__doc__,'models':{},'cases':{},'limitations':'Missing prediction logs may not identify the upstream filtering reason; never equate no record with model failure.'}
for model in ('ice','gl'):
 groups=defaultdict(list);all_keys=Counter();null_signatures=Counter();total=0;nonnull=0
 for line in (root/f'scores_{model}.jsonl').open():
  r=json.loads(line);total+=1;all_keys.update(r.keys());nonnull+=r.get('cos') is not None
  if r.get('cos') is None:
   signature={k:v for k,v in r.items() if k not in ('gid','smiles','cos') and isinstance(v,(str,int,float,bool,type(None)))}
   null_signatures[json.dumps(signature,sort_keys=True)]+=1
  if r['gid'] in wanted:groups[r['gid']].append(r)
 result['models'][model]={'records':total,'nonnull_cos_records':nonnull,'field_names':dict(all_keys),'null_metadata_signatures':dict(null_signatures)}
 for gid,truth in wanted.items():
  rows=groups[gid];matches=[r for r in rows if r['smiles']==truth['smiles']]
  samples=[{k:v for k,v in r.items() if k!='smiles' and isinstance(v,(str,int,float,bool,type(None)))} for r in matches[:2]]
  nulls=[{k:v for k,v in r.items() if k not in ('smiles','gid') and isinstance(v,(str,int,float,bool,type(None)))} for r in rows if r.get('cos') is None]
  case=result['cases'].setdefault(gid,{'key':truth['key'],'cls':truth['cls'],'baseline_rank':int(truth['rank'])})
  case[model]={'query_records':len(rows),'query_nonnull_records':sum(r.get('cos') is not None for r in rows),
    'query_zero_records':sum(r.get('cos')==0 for r in rows),'truth_records':len(matches),'truth_samples':samples,
    'query_null_examples':nulls[:2]}
Path('/kaggle/working/forward_coverage_audit.json').write_text(json.dumps(result,indent=2,allow_nan=False))
print(json.dumps(result,indent=2,allow_nan=False))
