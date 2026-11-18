"""Paired public-library score experiment; no hidden/fresh confirmation data.

Compare identical peak cleaning/alignment with cosine, squared amplitude
fidelity, unweighted entropy and entropy-weighted similarity. No model fit.
"""
from pathlib import Path
import argparse,collections,gc,hashlib,importlib.util,json,re,sys,time
assert importlib.util.find_spec('pandas') is None
from json_stream import iter_json_array
import numpy as np
import polars as pl
from public_library_probe import parse,key,clean,similarity,ALLOWED,digest

METHODS=['cosine','amplitude_fidelity','entropy','weighted_entropy']
NOISE=['mz_5ppm','intensity_sigma02','weak_peak_drop25']


def weighted(p):
    h=-float(np.sum(p*np.log(np.maximum(p,1e-300))))
    if h<3:
        p=p**(.25+.25*h);p=p/p.sum()
    return p


def entropy_match(mz_a,p,mz_b,q):
    i=j=0;score=0.
    while i<len(mz_a) and j<len(mz_b):
        delta=mz_a[i]-mz_b[j];tol=max(.005,20e-6*mz_a[i])
        if abs(delta)<=tol:
            a=float(p[i]);b=float(q[j]);both=a+b
            score+=.5*(both*np.log2(both)-a*np.log2(a)-b*np.log2(b));i+=1;j+=1
        elif delta<0:i+=1
        else:j+=1
    return float(np.clip(score,0,1))


def rank_all(row,by_adduct,exclude_accession,exclude_hash):
    result={name:{} for name in METHODS};mz,v=clean(row['mzs'],row['intensities'],row['precursor_mz'])
    if row['adduct'] not in by_adduct:return {name:[] for name in METHODS}
    p=v*v;pw=weighted(p);masses,records=by_adduct[row['adduct']]
    mass=row['precursor_mz'];tol=max(.003,10e-6*mass);lo=np.searchsorted(masses,mass-tol);hi=np.searchsorted(masses,mass+tol,'right')
    for r in records[int(lo):int(hi)]:
        if r['accession']==exclude_accession or r['peak_hash']==exclude_hash:continue
        cosine,matches=similarity((mz,v),r['peaks']);mz_b,v_b=r['peaks']
        values={'cosine':cosine,'amplitude_fidelity':cosine*cosine,
            'entropy':entropy_match(mz,p,mz_b,r['probabilities']),
            'weighted_entropy':entropy_match(mz,pw,mz_b,r['weighted_probabilities'])}
        for name,value in values.items():
            score=(value,matches,r['accession']);old=result[name].get(r['key'])
            if old is None or score>old:result[name][r['key']]=score
    ranks={name:[k for k,value in sorted(bucket.items(),key=lambda pair:(-pair[1][0],-pair[1][1],pair[0]))[:25]] for name,bucket in result.items()}
    assert ranks['cosine']==ranks['amplitude_fidelity'],'Monotone score transform unexpectedly changed the rank'
    return ranks


def main():
    p=argparse.ArgumentParser()
    for name in ['source','out']:p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args();a.out.mkdir(exist_ok=True);started=time.monotonic()
    fixture=a.out/'json_reader_fixture.json'
    expected=[{'nested':[1,2,{'text':'a, ] and \\" escapes'}]},12345,-1.2e-4,True,None,'abc']
    fixture.write_text(json.dumps(expected))
    for chunk_size in [1,3,65536]:
        assert list(iter_json_array(fixture,chunk_size))==expected
    for invalid in ['[1,]','[','[{}','[] null']:
        fixture.write_text(invalid)
        try:list(iter_json_array(fixture,3))
        except ValueError:pass
        else:raise AssertionError('Invalid JSON accepted')
    fixture.unlink()
    plan={'selection_seed':20261116,'identities':128,'fitting':False,'methods':METHODS,
        'hypothesis':'Different entropy weighting can change retrieval; squared nonnegative amplitude overlap alone cannot change these ranks.',
        'cleaning':'Same existing5e-3 intensity threshold,128 peaks, precursor+/-1Da removal in all methods',
        'alignment':'Existing greedy20ppm/.005Da; same adduct and precursor10ppm/.003Da',
        'scope':'Previously observed public known-library identities; exact accession and identical peak arrays excluded; same compound intentionally present in reference.',
        'noise':NOISE,'hidden_or_fresh_test_access':False,'production_promotion':False,
        'entropy_limit':'Published score equations with shared existing cleaning/alignment; not a full reproduction of the publishers cleaning/search pipeline.'}
    (a.out/'predeclared_entropy_plan.json').write_text(json.dumps(plan,indent=2))
    jsonpath=a.source/'MassBank_2026_11.json';msp=a.source/'MassBank_2026_11.msp'
    assert digest(jsonpath)=='293e4738173558c3c344b7eb9ecb05187ada8e99922c65d216060f7b981e472d'
    assert digest(msp)=='436efa9197ba7e255f6da0822fe2172f47422c3529d63df5afc607cdb012d236'
    permitted=set()
    for obj in iter_json_array(jsonpath):
        if obj.get('@type')=='Dataset' and re.search(r'creativecommons.org/(?:licenses/(?:by|by-sa)/|publicdomain/zero/)',str(obj.get('license',''))):permitted.add(obj['identifier'])
    records=[];cache={}
    for meta,peaks in parse(msp):
        accession=meta.get('db');adduct=meta.get('precursortype')
        if accession not in permitted or adduct not in ALLOWED or meta.get('spectrumtype')!='MS2' or 'ESI' not in meta.get('instrumenttype',''):continue
        try:mass=float(meta['precursormz']);smiles=meta['smiles']
        except (KeyError,ValueError):continue
        if smiles not in cache:
            try:cache[smiles]=key(smiles)
            except Exception:cache[smiles]=None
        metric=cache[smiles]
        if metric is None or len(peaks)<3:continue
        values=np.asarray(peaks,float);mz,v=clean(values[:,0],values[:,1],mass)
        if len(mz)<3:continue
        prob=v*v
        records.append({'accession':accession,'adduct':adduct,'precursor_mz':mass,'key':metric,'smiles':smiles,
            'peaks':(mz,v),'probabilities':prob,'weighted_probabilities':weighted(prob),
            'mzs':values[:,0].tolist(),'intensities':values[:,1].tolist(),
            'peak_hash':hashlib.sha256(np.column_stack((mz,v)).tobytes()).hexdigest()})
    by_adduct={}
    for adduct in ALLOWED:
        group=sorted([r for r in records if r['adduct']==adduct],key=lambda r:(r['precursor_mz'],r['accession']))
        by_adduct[adduct]=(np.array([r['precursor_mz'] for r in group]),group)
    identities={}
    for r in records:identities.setdefault(r['key'],[]).append(r)
    eligible={k:[r for r in group if len({s['peak_hash'] for s in group if s['adduct']==r['adduct']})>=2] for k,group in identities.items()}
    ids=sorted([k for k,group in eligible.items() if group],key=lambda k:hashlib.sha256(('20261116'+k).encode()).hexdigest())[:128]
    rows=[]
    for number,target in enumerate(ids,1):
        query=sorted(eligible[target],key=lambda r:r['accession'])[0]
        conditions={'clean':query};rng=np.random.default_rng(int(hashlib.sha256(target.encode()).hexdigest()[:8],16))
        for kind in NOISE:
            mz=np.array(query['mzs']);v=np.array(query['intensities'])
            if kind=='mz_5ppm':mz*=1+rng.normal(0,5e-6,len(mz))
            elif kind=='intensity_sigma02':v*=np.exp(rng.normal(0,.2,len(v)))
            else:
                keep=np.argsort(v,kind='stable')[len(v)//4:];mz=mz[keep];v=v[keep]
            conditions[kind]={**query,'mzs':mz,'intensities':v}
        row={'metric_key':target}
        for kind,q in conditions.items():
            ranks=rank_all(q,by_adduct,query['accession'],query['peak_hash'])
            for method,guesses in ranks.items():row[kind+'_'+method+'_rr']=1/(guesses.index(target)+1) if target in guesses else 0.
        rows.append(row)
        if number%32==0:print(json.dumps({'evaluated_identities':number,'seconds':time.monotonic()-started}),flush=True)
    data=pl.DataFrame(rows);data.write_csv(a.out/'entropy_per_identity.csv');base=data['clean_cosine_rr'].to_numpy()
    assert len(rows)==128 and abs(base.mean()-.9192708333333334)<1e-12,'Existing cosine benchmark failed exact baseline parity'
    bootstrap=np.random.default_rng(20261118).integers(len(base),size=(4000,len(base)));comparisons={}
    for method in METHODS:
        scores=data['clean_'+method+'_rr'].to_numpy();delta=scores-base
        comparisons[method]={'mrr25':float(scores.mean()),'top1':float((scores==1).mean()),'mrr_delta_vs_cosine':float(delta.mean()),
            'paired_identity_delta_ci95':np.quantile(delta[bootstrap].mean(1),[.025,.975]).tolist(),
            'noise':{kind:{'mrr25':float(data[kind+'_'+method+'_rr'].mean()),
                'drop_from_clean':float(scores.mean()-data[kind+'_'+method+'_rr'].mean())} for kind in NOISE}}
    report={'status':'passed_paired_entropy_and_fidelity_probe','identities':128,'reference_spectra':len(records),
        'metrics':comparisons,'baseline_parity':True,'cosine_fidelity_rank_lists_identical_for_all_queries_and_noise':True,
        'actual_quantum_hardware_used':False,'quantum_advantage_claimed':False,'pandas_imported':'pandas' in sys.modules,'stream_reader_fixtures_passed':True,
        'hidden_or_fresh_confirmation_accessed':False,'production_promoted':False,'seconds':time.monotonic()-started,
        'scope':plan['scope'],'entropy_limit':plan['entropy_limit']}
    assert not report['pandas_imported'];(a.out/'entropy_probe_report.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2),flush=True)


if __name__=='__main__':main()
