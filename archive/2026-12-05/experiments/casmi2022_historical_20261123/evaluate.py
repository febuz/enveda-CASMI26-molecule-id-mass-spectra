"""Historical scoring from frozen prediction files. Does not perform model selection.
Input lists: targets [{challenge_id,track,truth_key}], predictions [{challenge_id,keys:[metric_key,...]}].
Metric keys must already be produced under the separately recorded historical or CASMI26 identity convention.
"""
import json,math,random,hashlib,argparse
from pathlib import Path
EXCLUDE={81,282,432,476}
def score(targets,predictions,comparator,seed=20261123):
 def mapping(rows):
  result={}
  for r in rows:
   k=int(r['challenge_id'])
   if k in result:raise ValueError('Duplicate challenge ID')
   keys=r.get('keys',[])
   if len(keys)>25 or len(keys)!=len(set(keys)):raise ValueError('Invalid candidate list')
   if any(not isinstance(x,str) or len(x)!=14 or not x.isalpha() or not x.isupper() for x in keys):raise ValueError('Require precomputed InChIKey14')
   result[k]=keys
  return result
 a,b=mapping(predictions),mapping(comparator);seen=set();bytrack={}
 for r in targets:
  k=int(r['challenge_id'])
  if k in seen:raise ValueError('Duplicate target ID')
  seen.add(k)
  if k in EXCLUDE:continue
  truth=r['truth_key'];track=r['track']
  if track not in ['priority','bonus']:raise ValueError('Track must be priority or bonus')
  if len(truth)!=14:raise ValueError('Missing truth metric key')
  aa=a.get(k,[]);bb=b.get(k,[])
  rr=lambda x:1/(x.index(truth)+1) if truth in x else 0.
  bytrack.setdefault(track,[]).append({'id':k,'a':int(bool(aa) and aa[0]==truth),'b':int(bool(bb) and bb[0]==truth),'rr':rr(aa),'joint':bool(aa and bb)})
 if (set(a)|set(b))-seen:raise ValueError('Predictions outside target manifest')
 out={}
 for track,rows in bytrack.items():
  out[track]={}
  for tag,sub in [('all_valid',rows),('joint_attempted',[r for r in rows if r['joint']])]:
   n=len(sub)
   if not n:out[track][tag]={'n':0,'value':None,'reason':'no jointly attempted queries'};continue
   wins=sum(r['a']>r['b'] for r in sub);losses=sum(r['a']<r['b'] for r in sub);d=[r['a']-r['b'] for r in sub];rng=random.Random(seed);bs=sorted(sum(rng.choices(d,k=n))/n for _ in range(2000));m=wins+losses
   p=min(1.,2*sum(math.comb(m,i) for i in range(min(wins,losses)+1))/2**m) if m else 1.
   out[track][tag]={'n':n,'new_correct':sum(r['a'] for r in sub),'historical_correct':sum(r['b'] for r in sub),'new_top1_accuracy':sum(r['a'] for r in sub)/n,'historical_top1_accuracy':sum(r['b'] for r in sub)/n,'top1_delta':sum(d)/n,'paired_bootstrap_ci95':[bs[49],bs[1949]],'discordant_wins':wins,'discordant_losses':losses,'mcnemar_exact_two_sided':p,'supplementary_new_mrr25':sum(r['rr'] for r in sub)/n}
 return {'protocol':'historical top1 first-block exact match; missing answer incorrect; priority/bonus separate','excluded_ids':sorted(EXCLUDE),'results':out,'claim_limit':'A retrospective task comparison does not establish general superiority or training independence.'}
if __name__=='__main__':
 ap=argparse.ArgumentParser()
 for n in ['targets','predictions','comparator','out']:ap.add_argument('--'+n,type=Path,required=True)
 a=ap.parse_args();r=score(*[json.loads(p.read_text()) for p in [a.targets,a.predictions,a.comparator]])
 r['input_sha256']={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in [a.targets,a.predictions,a.comparator]};a.out.write_text(json.dumps(r,indent=2))
