"""Fixed exploratory quality screen; no fitting or hyperparameter search."""
import argparse,hashlib,json,sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'ultrams_bridge_20261206'))
import bridge


def sha(path):
    with Path(path).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()


def zscore(values):
    x=np.array([np.nan if v is None else v for v in values],dtype=float);ok=np.isfinite(x);out=np.zeros(len(x))
    if ok.sum()>=2:
        sd=x[ok].std()
        if sd>1e-12:out[ok]=(x[ok]-x[ok].mean())/sd
    return out


def rank_scores(scores,keys,head=None):
    order=np.lexsort((np.asarray(keys),-np.asarray(scores)))
    if head is not None:order=np.r_[head,[i for i in order if i not in set(head)]]
    return order.astype(int)


def rr(order,truth):
    return next((1./r for r,i in enumerate(order[:25],1) if truth[i]),0.)


def score_real_pairs():
    p=argparse.ArgumentParser();p.add_argument('--prepared',type=Path,required=True);p.add_argument('--encoded',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    assert sha(bridge.__file__)=='57898d3dcb1cea423704a53fb9ca6d4355064a7c225742be4c5d1d027cbda292'
    prep=json.loads((a.prepared/'preparation.json').read_text());enc=json.loads((a.encoded/'encoding.json').read_text())
    assert enc['status']=='complete' and sha(a.encoded/'embeddings.npz')==enc['embeddings_sha256']
    assert sha(a.prepared/'evaluation.json')==prep['evaluation_sha256']
    assert enc['fingerprint']['spectrum_input']==prep['spectra_sha256']
    items=json.loads((a.prepared/'evaluation.json').read_text())
    with np.load(a.encoded/'embeddings.npz',allow_pickle=False) as d:emb={str(k):v for k,v in zip(d['ids'],d['embeddings'])}
    assert len({it['identity'] for it in items})==len(items),'Metric aliases require a newly frozen cohort'
    query=[np.mean([emb[s] for s in it['query_ids']],axis=0) if it['query_ids'] else np.zeros(1024) for it in items]
    active=[i for i,it in enumerate(items) if it['query_ids']]
    perm=np.arange(len(items));perm[active]=np.random.default_rng(61206).permutation(active)
    kwargs={'query_sha':bridge.CHECKPOINT_SHA256,'ice_sha':bridge.CHECKPOINT_SHA256,'gl_sha':bridge.CHECKPOINT_SHA256};records=[]
    for qi,it in enumerate(items):
        cs=it['candidates'];keys=[c['key'] for c in cs];truth=np.array([c['truth'] for c in cs]);raw=np.array([c['base'] for c in cs]);assert np.isfinite(raw).all()
        iv=np.stack([np.mean([emb[s] for s in c['ice_ids']],axis=0) if c['ice_ids'] else np.zeros(1024) for c in cs])
        gv=np.stack([np.mean([emb[s] for s in c['gl_ids']],axis=0) if c['gl_ids'] else np.zeros(1024) for c in cs])
        real=bridge.candidate_embedding_features(query[qi],keys,iv,gv,**kwargs)
        control=bridge.candidate_embedding_features(query[perm[qi]],keys,iv,gv,**kwargs)
        assert np.array_equal(np.isfinite(real),np.isfinite(control)),'Shuffled control changed coverage'
        b0=zscore(raw);b1=b0+.5*zscore([c['ice_peak_cos'] for c in cs])+.5*zscore([c['gl_peak_cos'] for c in cs])
        base_order=rank_scores(b1,keys);head=base_order[:2]
        real_order=rank_scores(b1+.25*zscore(real[:,2]),keys,head)
        shuffled_order=rank_scores(b1+.25*zscore(control[:,2]),keys,head)
        standalone=rank_scores(real[:,2],keys) if np.isfinite(real[:,2]).all() else base_order
        assert np.array_equal(real_order[:2],head) and set(real_order)==set(base_order)
        def top25(order):return int(any(truth[i] for i in order[:25]))
        records.append({'identity':it['identity'],'mid':it['mid'],'instrument':it['instrument'],'candidates':len(cs),'truth_in_pool':bool(truth.any()),
            'raw_rr25':rr(rank_scores(b0,keys),truth),'base_rr25':rr(base_order,truth),'ultra_only_rr25':rr(standalone,truth),
            'primary_rr25':rr(real_order,truth),'control_rr25':rr(shuffled_order,truth),'top25_base':top25(base_order),'top25_primary':top25(real_order),
            'top1_base':bool(truth[base_order[0]]),'top1_primary':bool(truth[real_order[0]]),'changed':not np.array_equal(real_order,base_order),
            'candidate_ultra_coverage':int(np.isfinite(real[:,2]).sum()),'query_has_spectrum':bool(it['query_ids'])})
    delta=np.array([r['primary_rr25']-r['base_rr25'] for r in records]);control=np.array([r['control_rr25']-r['base_rr25'] for r in records])
    rng=np.random.default_rng(61207);boot=np.array([rng.choice(delta,len(delta),replace=True).mean() for _ in range(4000)]);ci=np.quantile(boot,[.025,.975])
    mean=lambda k:float(np.mean([r[k] for r in records]));recall=mean('truth_in_pool')
    green=delta.mean()>=.002 and ci[0]>0 and delta.mean()>control.mean()
    report={'scope':'Small reused non-MSG raw-key-filtered FRESHDEV pilot, aligned contexts; not production parity or fresh confirmation',
        'status':'eligible_for_fresh_confirmation' if green else 'no_promotion','queries':len(records),'identities':len(records),
        'raw_mrr25':mean('raw_rr25'),'raw_ice_gl_mrr25':mean('base_rr25'),'ultra_only_complete_coverage_else_baseline_mrr25':mean('ultra_only_rr25'),
        'primary_mrr25':mean('primary_rr25'),'primary_delta':float(delta.mean()),'primary_delta_ci95':ci.tolist(),'shuffled_delta':float(control.mean()),
        'selected_pool_recall':recall,'raw_generator_recall':None,'top25_base':mean('top25_base'),'top25_primary':mean('top25_primary'),
        'top1_base':mean('top1_base'),'top1_primary':mean('top1_primary'),'conditional_primary_mrr25':mean('primary_rr25')/recall if recall else None,
        'queries_changed':sum(r['changed'] for r in records),'top2_and_pool_preserved':True,'class_metrics':{'class1':None,'class2':None,'class3':None},
        'class_metrics_reason':'Pilot has no independent CASMI class labels; positive ion/adduct/instrument selection is not that classification',
        'model_fit':False,'holdout_evaluated':False,'official_gain_measured':False,'gpu_used':False,'encoding_sha256':sha(a.encoded/'encoding.json'),
        'preparation_sha256':sha(a.prepared/'preparation.json'),'source_sha256':sha(__file__),'bridge_sha256':sha(bridge.__file__),'records':records,
        'limitations':['Only aligned small positive-ion pilot','Measured CE not matched, cached20/35eV','Upstream UltraMS corpus exposure unknown','No production parity or official score inference','Unavailable query retains baseline; no threshold tuning']}
    a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))


if __name__=='__main__':score_real_pairs()
