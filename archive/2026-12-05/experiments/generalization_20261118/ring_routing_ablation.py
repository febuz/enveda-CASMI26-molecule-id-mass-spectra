"""Query-MS probabilities versus CANDIDATE ring classes; development MRR only."""
from pathlib import Path
from functools import lru_cache
import argparse,gc,hashlib,importlib.util,json,sys,time
assert importlib.util.find_spec('pandas') is None
import numpy as np
import polars as pl
import lightgbm as lgb
from scipy.stats import rankdata
from ring_ontology import describe
from prepare_ring_router import features,FEATURES
from numeric_contract import identity
from polars_catalogue_inference import official_key,load_structure_cache

def softmax(p,t):
    z=np.log(np.maximum(p,1e-12))/t;z-=z.max(1,keepdims=True);v=np.exp(z);return v/v.sum(1,keepdims=True)
def order(base,signal,weight,protect):
    good=np.isfinite(signal)
    if good.sum()<2 or len(set(signal[good]))<2 or weight<=0:return base
    extra=np.zeros(len(base));extra[good]=1/(10+rankdata(-signal[good],method='average'))
    fusion=(1-weight)/(10+np.arange(1,len(base)+1))+weight*extra
    return base[:protect]+[base[i] for i in np.argsort(-fusion,kind='stable') if base[i] not in base[:protect]]
def metric(v):
    v=np.asarray(v);return {'mrr25':float(v.mean()),'top1':float((v==1).mean()),'top25':float((v>0).mean()),'molecules':len(v)}
def main():
    p=argparse.ArgumentParser()
    for n in ['model','parents','cache','external','expanded','consumed','out']:p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args();a.out.mkdir(exist_ok=True);start=time.monotonic();cfg=json.loads((a.model/'frozen_ring_router.json').read_text())
    modelpath=a.model/'ring_router.txt';assert hashlib.file_digest(modelpath.open('rb'),'sha256').hexdigest()==cfg['model_sha256']
    load_structure_cache(a.cache);model=lgb.Booster(model_file=str(modelpath));indices=[FEATURES.index(f) for f in cfg['features']]
    prior=np.maximum(cfg['training_prior'],1e-3);families=cfg['families'];describe_cached=lru_cache(maxsize=16000)(describe)
    configurations=[(kind,w,protect) for kind in ['raw','prior_corrected'] for w in [.25,.5] for protect in [0,1]]
    inputs=[('external332',a.external/'external_measured_queries.parquet',a.expanded/'baseline_submission.csv',a.external/'external_labels.parquet'),
        ('consumed128',a.consumed/'fresh_queries.parquet',a.consumed/'clean/baseline_submission.csv',a.consumed/'sealed_fresh_labels.parquet')]
    predictions=[];checks=0;supported=0
    for cohort,qf,bf,lf in inputs:
        queries=pl.read_parquet(qf);byid={g['molecule_id'][0]:g.to_dicts() for g in queries.partition_by('molecule_id',maintain_order=True)}
        for mid,smiles in pl.read_csv(bf).select('molecule_id','smiles').iter_rows():
            strings=smiles.split(';');base=[identity(s)[0] for s in strings];assert len(base)==len(set(base));rows=byid[mid];prob=np.array(cfg['training_prior']);confidence=0.
            if all(r['adduct']=='[M+H]+' for r in rows):
                x=np.vstack([features(r) for r in rows]);prob=softmax(model.predict(x[:,indices],num_threads=2),cfg['temperature']).mean(0)
                confidence=max(0.,1.+float((prob*np.log(np.maximum(prob,1e-12))).sum())/np.log(len(prob)));supported+=1
            types=[]
            for s in strings:
                d=describe_cached(s);types.append(families.index(d['ring_family']) if d else -1)
                if checks<32:assert identity(s)[0]==official_key(s);checks+=1
            types=np.array(types);valid=types>=0;permuted=prob[np.random.default_rng(int(hashlib.sha256(mid.encode()).hexdigest()[:8],16)).permutation(len(prob))]
            orders={'baseline':base}
            for kind,w,k in configurations:
                name=f'{kind}_w{w}_protect{k}'
                for placebo,pr in [(False,prob),(True,permuted)]:
                    signal=np.full(len(base),np.nan);signal[valid]=np.log(np.maximum(pr[types[valid]],1e-12))
                    if kind=='prior_corrected':signal[valid]-=np.log(prior[types[valid]])
                    orders[name+('_placebo' if placebo else '')]=order(base,signal,w*confidence,k)
            predictions.append({'cohort':cohort,'molecule_id':mid,'orders':orders,'confidence_weight':confidence})
        gc.collect()
    # Freeze every real/placebo prediction before opening consumed score labels.
    (a.out/'frozen_development_routing_predictions.json').write_text(json.dumps(predictions))
    trainkeys=set(pl.read_parquet(a.parents/'ring_router_measured_parents.parquet').filter(pl.col('role')=='train')['metric_key']);records=[];truth={}
    for cohort,qf,bf,lf in inputs:
        labels=dict(pl.read_parquet(lf).select('molecule_id','truth_key').iter_rows());assert not trainkeys&set(labels.values());truth[cohort]=labels
    for item in predictions:
        target=truth[item['cohort']][item['molecule_id']];row={'cohort':item['cohort'],'molecule_id':item['molecule_id']}
        for name,values in item['orders'].items():row[name]=1/(values.index(target)+1) if target in values[:25] else 0.
        records.append(row)
    frame=pl.DataFrame(records);frame.write_csv(a.out/'ring_routing_per_identity.csv');summary={};names=[c for c in frame.columns[2:] if c!='baseline' and not c.endswith('_placebo')]
    for cohort in truth:
        g=frame.filter(pl.col('cohort')==cohort);b=g['baseline'].to_numpy();summary[cohort]={'baseline':metric(b),'variants':{}}
        for name in names:
            v=g[name].to_numpy();d=v-b;rng=np.random.default_rng(20261118);boot=d[rng.integers(0,len(d),(4000,len(d)))].mean(1)
            summary[cohort]['variants'][name]={**metric(v),'mrr_delta':float(d.mean()),'exploratory_ci95':np.quantile(boot,[.025,.975]).tolist(),
                'placebo_mrr25':float(g[name+'_placebo'].mean()),'top1_losses_net':int((b==1).sum()-(v==1).sum())}
    eligible=[n for n in names if all(summary[c]['variants'][n]['mrr_delta']>=0 and summary[c]['variants'][n]['top1_losses_net']<=1 and summary[c]['variants'][n]['mrr25']>=summary[c]['variants'][n]['placebo_mrr25'] for c in summary)
        and min(summary[c]['variants'][n]['mrr_delta'] for c in summary)>0]
    chosen=max(eligible,key=lambda n:min(summary[c]['variants'][n]['mrr_delta'] for c in summary)) if eligible else None
    report={'status':'completed_ring_routing_development_ablation','cohorts':summary,'chosen':chosen,'supported_positive_queries':supported,
        'training_identity_overlap':0,'independent_metric_spot_checks':checks,'class_ties_use_average_rank':True,'query_true_family_used':False,
        'new_strict256_inputs_mounted':False,'model_or_expert_fitted_on_evaluation':False,'production_promoted':False,
        'scope':'8 fixed soft consistency variants plus paired family-probability placebos on460 consumed development identities. Not new confirmation or trained per-family ranking experts.',
        'pandas_imported':'pandas' in sys.modules,'seconds':time.monotonic()-start}
    (a.out/'ring_routing_report.json').write_text(json.dumps(report,indent=2,allow_nan=False));print(json.dumps(report,indent=2),flush=True)
if __name__=='__main__':main()
