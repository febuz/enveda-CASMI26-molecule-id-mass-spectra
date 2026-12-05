"""Two prespecified quality gates on cached development-only simulations."""
from pathlib import Path
import argparse,hashlib,importlib.util,json,gc,sys,time
assert importlib.util.find_spec('pandas') is None
import numpy as np
import polars as pl
from rdkit import Chem
from rdkit.Chem.MolStandardize import rdMolStandardize
TAUT=rdMolStandardize.TautomerEnumerator()
def key(s):
    m=Chem.MolFromSmiles(s);assert m is not None;Chem.RemoveStereochemistry(m);return Chem.MolToInchiKey(TAUT.Canonicalize(m))[:14]
def clean(row):
    m=np.array(row['ms2_mzs']);v=np.array(row['ms2_normalized_intensities']);ok=np.isfinite(m)&np.isfinite(v)&(m>0)&(v>0)&(abs(m-row['precursor_mz'])>1)&(m<row['precursor_mz']+1)
    m=m[ok];v=v[ok];o=np.argsort(-v,kind='stable')[:128];return m[o],v[o]
def cosine_count(m1,a,m2,b):
    i1=np.argsort(m1);i2=np.argsort(m2);m1=m1[i1];m2=m2[i2];a=np.sqrt(a[i1]);b=np.sqrt(b[i2]);a/=max(np.linalg.norm(a),1e-12);b/=max(np.linalg.norm(b),1e-12);i=j=0;s=0.;n=0
    while i<len(m1) and j<len(m2):
        d=m1[i]-m2[j]
        if abs(d)<=max(.005,20e-6*m1[i]):s+=a[i]*b[j];i+=1;j+=1;n+=1
        elif d<0:i+=1
        else:j+=1
    return min(float(s),1.),n
def ranked(base,scores,w,k=0):
    ids=np.flatnonzero(np.isfinite(scores));ranks=np.zeros(len(base));o=ids[np.argsort(-scores[ids],kind='stable')];ranks[o]=1/(10+np.arange(1,len(o)+1))
    fusion=(1-w)/(10+np.arange(1,len(base)+1))+w*ranks
    return base[:k]+[base[i] for i in np.argsort(-fusion,kind='stable') if base[i] not in base[:k]]
def rr(order,t):return 1/(order.index(t)+1) if t in order[:25] else 0.
GATES={'quality40':{'cosine':.4,'margin':.05,'matches':3},'quality60':{'cosine':.6,'margin':.1,'matches':4}}
def gate_weight(scores,counts,cfg):
    valid=np.flatnonzero(np.isfinite(scores))
    if len(valid)<2:return .1
    o=valid[np.argsort(-scores[valid],kind='stable')]
    return .5 if scores[o[0]]>=cfg['cosine'] and scores[o[0]]-scores[o[1]]>=cfg['margin'] and counts[o[0]]>=cfg['matches'] else .1

def main():
    p=argparse.ArgumentParser()
    for n in ['cache','external','expanded','consumed','out']:p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args();a.out.mkdir(exist_ok=True);start=time.monotonic();old=json.loads((a.cache/'fiora_rerank_report.json').read_text())
    cache={}
    for r in pl.read_parquet(a.cache/'structure_only_forward_cache.parquet').iter_rows(named=True):cache[(r['smiles'],r['adduct'],r['native_HCD_CE'])]=(np.array(r['ms2_mzs']),np.array(r['ms2_normalized_intensities']))
    bad={(r['cohort'],r['molecule_id'],r['candidate_rank']) for r in old['failures']};frozen=pl.read_csv(a.cache/'forward_rerank_per_identity.csv');out=[];details=[]
    for cohort,queryfile,basefile,labelfile in [('external332',a.external/'external_measured_queries.parquet',a.expanded/'baseline_submission.csv',a.external/'external_labels.parquet'),
        ('consumed128',a.consumed/'fresh_queries.parquet',a.consumed/'clean/baseline_submission.csv',a.consumed/'sealed_fresh_labels.parquet')]:
        queries=pl.read_parquet(queryfile);baseline=dict(pl.read_csv(basefile).select('molecule_id','smiles').iter_rows());truth=dict(pl.read_parquet(labelfile).select('molecule_id','truth_key').iter_rows())
        mids=frozen.filter(pl.col('cohort')==cohort)['molecule_id'].to_list()
        for mid in mids:
            strings=baseline[mid].split(';');keys=[key(s) for s in strings];target=truth[mid];scores=np.full(len(keys),np.nan);counts=np.zeros(len(keys));spectra=queries.filter(pl.col('molecule_id')==mid).to_dicts()
            for i,s in enumerate(strings[:20]):
                if (cohort,mid,i+1) in bad:continue
                values=[];matches=[];complete=True
                for row in spectra:
                    qm,qv=clean(row)
                    if not len(qm):continue
                    vals=[]
                    for energy in [10,20,40]:
                        item=cache.get((s,row['adduct'],energy))
                        if item is None:complete=False;break
                        pm,pv=item;keep=(abs(pm-row['precursor_mz'])>1)&(pm<row['precursor_mz']+1)
                        vals.append(cosine_count(qm,qv,pm[keep],pv[keep]) if keep.any() else (0.,0))
                    if not complete:break
                    best=max(range(len(vals)),key=lambda j:vals[j][0]);values.append(vals[best][0]);matches.append(vals[best][1])
                if complete and values:scores[i]=np.mean(values);counts[i]=min(matches)
            oldrow=frozen.filter((pl.col('cohort')==cohort)&(pl.col('molecule_id')==mid)).row(0,named=True)
            for k in [0,1,3]:
                for w in [.1,.25,.5]:assert abs(rr(ranked(keys,scores,w,k),target)-oldrow[f'protect{k}_w{w}'])<1e-12
            row={'cohort':cohort,'molecule_id':mid,'baseline':rr(keys,target)};rng=np.random.default_rng(int(hashlib.sha256(mid.encode()).hexdigest()[:8],16));ids=np.flatnonzero(np.isfinite(scores));perm=rng.permutation(ids);ps=scores.copy();pc=counts.copy();ps[ids]=scores[perm];pc[ids]=counts[perm]
            for name,cfg in GATES.items():
                w=gate_weight(scores,counts,cfg);row[name]=rr(ranked(keys,scores,w),target);row[name+'_placebo']=rr(ranked(keys,ps,gate_weight(ps,pc,cfg)),target)
                details.append({'cohort':cohort,'molecule_id':mid,'gate':name,'weight':w})
            out.append(row)
    frame=pl.DataFrame(out);frame.write_csv(a.out/'gate_per_identity.csv');summary={}
    for cohort in ['external332','consumed128']:
        g=frame.filter(pl.col('cohort')==cohort);b=g['baseline'].to_numpy();summary[cohort]={}
        for name in ['quality40','quality60','quality40_placebo','quality60_placebo']:
            v=g[name].to_numpy();d=v-b;rng=np.random.default_rng(20261118);bs=d[rng.integers(0,len(d),(4000,len(d)))].mean(1)
            summary[cohort][name]={'mrr25':float(v.mean()),'baseline_mrr25':float(b.mean()),'delta':float(d.mean()),'top1':float((v==1).mean()),'exploratory_ci95':np.quantile(bs,[.025,.975]).tolist()}
    eligible=[name for name in GATES if all(summary[c][name]['delta']>=0 for c in summary) and any(summary[c][name]['delta']>0 for c in summary)]
    chosen=max(eligible,key=lambda name:(min(summary[c][name]['delta'] for c in summary),sum(summary[c][name]['delta'] for c in summary),name=='quality60')) if eligible else None
    report={'status':'completed_development_quality_gates','cohorts':summary,'chosen':chosen,'frozen_gate':GATES[chosen] if chosen else None,
        'low_weight':.1,'high_weight':.5,'top_candidates':20,'native_CE':[10,20,40],'preserve_prefix':0,
        'exact_previous_prediction_parity':True,'gate_details':details,'scope':'Two fixed gates on48 already consumed development identities, not new confirmation',
        'new_locked_inputs_mounted':False,'pandas_imported':'pandas' in sys.modules,'seconds':time.monotonic()-start,'production_promoted':False}
    (a.out/'forward_gate_report.json').write_text(json.dumps(report,indent=2,allow_nan=False));print(json.dumps({k:v for k,v in report.items() if k!='gate_details'},indent=2),flush=True)

if __name__=='__main__':main()
