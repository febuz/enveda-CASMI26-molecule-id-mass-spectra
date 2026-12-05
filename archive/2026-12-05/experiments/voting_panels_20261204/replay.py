"""Frozen two-council replay of existing V26e/ICE/GL scores. Exploratory DEV only.
No new source inference, no tuning, no class1 data or candidate expansion.
"""
import hashlib,json
from collections import defaultdict
from pathlib import Path
import numpy as np
import polars as pl
from voting import rank_councils

root=next(Path('/kaggle/input').rglob('v35_base.parquet')).parent
sha='fee11bf77d0d49057bf9df1f252faae8687884220c179061f052d131361e9fba'
assert hashlib.sha256((root/'v35_base.parquet').read_bytes()).hexdigest()==sha
base=pl.read_parquet(root/'v35_base.parquet').sort('gid','rank')
score={}
for model,sha_model in [('ice','21dc8591618a2a364b58452324ec833756a1212dcfbdda5dea8141a2e4721da9'),('gl','8503a311459e00e8476a0b5e922ce1b68baef0b124304601b245e110bdbc31c7')]:
 path=root/f'scores_{model}.jsonl';assert hashlib.sha256(path.read_bytes()).hexdigest()==sha_model
 acc=defaultdict(list)
 for line in path.open():
  row=json.loads(line)
  if row['cos'] is not None and np.isfinite(row['cos']):acc[(row['gid'],row['smiles'])].append(row['cos'])
 score[model]={key:sum(values)/len(values) for key,values in acc.items()}
groups=defaultdict(list)
for row in base.iter_rows(named=True):
 if not row['truth_in_msg']:groups[row['gid']].append(row)
assert len(groups)==216
mapping={'anchor':('anchor','baseline'),'ice':('forward','iceberg'),'gl':('forward','glacier')}
flatmap={'anchor':('anchor','baseline'),'ice':('ice','iceberg'),'gl':('gl','glacier')}
records=[]
for gid,rows in groups.items():
 keys=[r['cand_key'] for r in rows];assert len(set(keys))==len(keys)
 bykey={r['cand_key']:r for r in rows};rankings={'anchor':keys}
 for model,sc in score.items():
  available=[key for key in keys if (gid,bykey[key]['smiles']) in sc]
  informative=available and max(sc[(gid,bykey[key]['smiles'])] for key in available)-min(sc[(gid,bykey[key]['smiles'])] for key in available)>1e-12
  rankings[model]=sorted(available,key=lambda key:(-sc[(gid,bykey[key]['smiles'])],keys.index(key))) if informative else []
 primary=rank_councils(rankings,mapping,keys,weights={'anchor':1.,'forward':1.})
 flat=rank_councils(rankings,flatmap,keys,weights={'anchor':1.,'ice':1.,'gl':1.})
 # One fixed joint within-formula permutation is a negative control, not a p-value.
 rng=np.random.default_rng(int(hashlib.sha256((gid+'|voting20261204').encode()).hexdigest()[:16],16))
 formula=defaultdict(list)
 for key in keys:formula[bykey[key]['formula']].append(key)
 permutation={}
 for members in formula.values():
  for a,b in zip(members,rng.permutation(members).tolist()):permutation[a]=b
 shuffled={name:([permutation[k] for k in ranking] if name!='anchor' else ranking) for name,ranking in rankings.items()}
 control=rank_councils(shuffled,mapping,keys,weights={'anchor':1.,'forward':1.})
 out={'key':rows[0]['key'],'cls':rows[0]['cls'],'gid':gid,'pool_size':len(keys),'truth_present':any(r['label']==1 for r in rows),
      'forward_informative_models':sum(bool(rankings[m]) for m in ('ice','gl'))}
 for arm,order in [('base',keys),('council',primary['ranking']),('flat',flat['ranking']),('shuffled',control['ranking'])]:
  assert set(order)==set(keys)
  rank=next((i for i,k in enumerate(order,1) if bykey[k]['label']==1),0)
  out[arm+'_rank']=rank;out[arm]=1/rank if 0<rank<=25 else 0.
 records.append(out)
keys=sorted({r['key'] for r in records});assert len(keys)==108
lookup={(r['key'],r['cls']):r for r in records};arms=['base','council','flat','shuffled']
values=np.array([[[lookup[(key,cls)][a] for a in arms] for cls in ('class2','class3')] for key in keys])
indices=np.random.default_rng(20261204).integers(0,len(keys),(10000,len(keys)))
result={'scope':__doc__,'input_sha256':sha,'identities':108,'groups':216,
        'primary':'council-minus-base MRR25, both classes; no quality promotion from this proxy alone',
        'class1':'not_measured','source_exposure':'raw-key nonMSG; not proof of alias/train exclusion',
        'metrics':{},'contrasts':{},'coverage_groups':dict(pl.DataFrame(records).group_by('forward_informative_models').len().iter_rows())}
for j,a in enumerate(arms):
 result['metrics'][a]={cls:{'mrr25':float(values[:,i,j].mean()),'top1_count':sum(lookup[(key,cls)][a+'_rank']==1 for key in keys),
     'outside25_count':sum(lookup[(key,cls)][a+'_rank']>25 for key in keys)} for i,cls in enumerate(('class2','class3'))}
for a,b in [('council','base'),('council','flat'),('council','shuffled')]:
 delta=values[:,:,arms.index(a)]-values[:,:,arms.index(b)];boot=delta[indices].mean(axis=1)
 entry={cls:{'delta':float(delta[:,i].mean()),'ci90':np.quantile(boot[:,i],[.05,.95]).tolist()} for i,cls in enumerate(('class2','class3'))}
 entry['W_COMP']={'delta':float((delta@np.array([.2,.55])).mean()),'ci90':np.quantile(boot@np.array([.2,.55]),[.05,.95]).tolist()}
 result['contrasts'][a+'_minus_'+b]=entry
Path('/kaggle/working/voting_replay.json').write_text(json.dumps(result,indent=2,allow_nan=False))
pl.DataFrame(records).write_parquet('/kaggle/working/voting_replay_rows.parquet')
print(json.dumps(result,indent=2,allow_nan=False))
