"""Controlled adaptations of public Kaggle ideas; never execute third-party code.

Network idea: ccuuuuy/akihirokkkkk public CASMI26 notebooks. Two-cut idea:
toasthink/casmi26-gs-egnn-analysis. Source hashes/URLs are in the preregistered
manifest. No third-party weights, pandas, new fitting or test data are used.
"""
from pathlib import Path
from functools import lru_cache
from itertools import combinations
import argparse,collections,gc,hashlib,importlib.util,json,math,sys,time
assert importlib.util.find_spec('pandas') is None
import numpy as np
import polars as pl
import pyarrow as pa
import rdkit
from rdkit import Chem,DataStructs,RDLogger
from rdkit.Chem import rdFingerprintGenerator,rdMolDescriptors
from rdkit.Chem.MolStandardize import rdMolStandardize
from fragment_contract import hypotheses,matches
from numeric_contract import adduct,clean_peaks,FEATURES
assert rdkit.__version__=='2026.03.3'
RDLogger.DisableLog('rdApp.*')
ELECTRON=.000548579909065;H=Chem.GetPeriodicTable().GetMostCommonIsotopeMass('H')
GEN=rdFingerprintGenerator.GetMorganGenerator(radius=2,fpSize=2048,includeChirality=False)
METHODS=['network025','network035','massgate5','singlecut025','twocut025','rarity025','electron_shift025','network_placebo025']
NOISE=['clean','mz_5ppm','intensity_sigma02','weak_peak_drop25']


def digest(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()


def metric(s):
    mol=Chem.MolFromSmiles(s)
    if mol is None:return None
    Chem.RemoveStereochemistry(mol)
    return Chem.MolToInchiKey(rdMolStandardize.TautomerEnumerator().Canonicalize(mol))[:14]


def rrf(values):
    v=np.asarray(values,float);order=np.argsort(-v,kind='stable');result=np.empty(len(v))
    result[order]=1/(10+np.arange(1,len(v)+1));return result


def zscore(values):
    v=np.asarray(values,float);return (v-v.mean())/(v.std()+1e-9)


@lru_cache(maxsize=12000)
def two_cut(smiles):
    base,_=hypotheses(smiles);mol=Chem.MolFromSmiles(smiles)
    if mol is None or mol.GetNumAtoms()>60:return base
    n=mol.GetNumAtoms();pt=Chem.GetPeriodicTable()
    weights=np.array([(pt.GetMassForIsotope(a.GetAtomicNum(),a.GetIsotope()) if a.GetIsotope() else pt.GetMostCommonIsotopeMass(a.GetAtomicNum()))+a.GetTotalNumHs()*H for a in mol.GetAtoms()])
    bonds=list(mol.GetBonds());adj=[[] for _ in range(n)]
    for b in bonds:
        i,j=b.GetBeginAtomIdx(),b.GetEndAtomIdx();adj[i].append((j,b.GetIdx()));adj[j].append((i,b.GetIdx()))
    pairs=list(combinations(range(len(bonds)),2))
    pairs.sort(key=lambda p:(not(bonds[p[0]].IsInRing() and bonds[p[1]].IsInRing()),
        not any(mol.GetAtomWithIdx(i).GetAtomicNum() in (7,8,15,16) for k in p for i in (bonds[k].GetBeginAtomIdx(),bonds[k].GetEndAtomIdx())),p))
    masses=list(base);seen_components=set()
    for pair in pairs[:96]:
        removed=set(pair);seen=set()
        for start in range(n):
            if start in seen:continue
            component={start};seen.add(start);stack=[start]
            while stack:
                i=stack.pop()
                for j,bi in adj[i]:
                    if bi not in removed and j not in seen:seen.add(j);component.add(j);stack.append(j)
            token=tuple(sorted(component))
            if 2<=len(component)<n and token not in seen_components:
                masses.append(float(weights[list(component)].sum()));seen_components.add(token)
    return np.unique(masses)


def fragment_scores(strings,spectra,mode):
    rows=[]
    for q in spectra:
        mz,intensity=clean_peaks(q['ms2_mzs'],q['ms2_normalized_intensities'],q['precursor_mz'])
        parsed=adduct(q['adduct'])
        if parsed is None or abs(parsed[2])!=1 or not len(mz):continue
        _,delta,charge=parsed
        if mode=='electron_shift025' and charge>0:mz=mz-ELECTRON
        observed=[]
        for s in strings:
            masses=hypotheses(s)[0] if mode=='singlecut025' else two_cut(s)
            ions=np.unique(np.r_[masses-charge*ELECTRON,masses+charge*(H-ELECTRON),masses+delta-charge*ELECTRON])
            ions=ions[(ions>0)&(ions<float(q['precursor_mz'])-1)]
            observed.append(matches(mz,ions))
        hit=np.asarray(observed)
        weights=intensity/max(float(intensity.sum()),1e-12)
        if mode=='rarity025':
            idf=np.log((len(strings)+1)/(hit.sum(0)+1));weights=weights*idf
            weights=weights/max(float(weights.sum()),1e-12)
        rows.append(hit@weights)
    return np.mean(rows,axis=0) if rows else np.zeros(len(strings))


def pool_spectra(spectra):
    grouped=collections.defaultdict(list)
    for q in spectra:
        if q['adduct'] in ('[M+H]+','[M-H]-'):grouped[q['adduct']].append(q)
    result={}
    for tag,rows in grouped.items():
        prec=float(np.median([r['precursor_mz'] for r in rows]));mzs=[];ints=[]
        for r in rows:
            m=np.asarray(r['ms2_mzs'],float);v=np.asarray(r['ms2_normalized_intensities'],float)
            keep=np.isfinite(m)&np.isfinite(v)&(m>0)&(v>0)&(m<prec-1.5)
            mzs.extend(m[keep]);ints.extend(v[keep]/max(float(v.max()) if len(v) else 1.,1e-9))
        if not mzs:continue
        bins,inverse=np.unique(np.round(mzs,2),return_inverse=True);maximum=np.zeros(len(bins));np.maximum.at(maximum,inverse,ints)
        keep=np.argsort(-maximum,kind='stable')[:120];m=bins[keep];v=np.sqrt(maximum[keep]);v/=max(float(np.linalg.norm(v)),1e-12)
        order=np.argsort(m,kind='stable');result[tag]=(m[order],v[order],prec)
    return result


def modified_cosine(a,b):
    ma,va,pa_=a;mb,vb,pb_=b;difference=ma[:,None]-mb[None,:]
    mask=(abs(difference)<=.0101)|(abs(difference-(pa_-pb_))<=.0101)
    i,j=np.where(mask)
    if not len(i):return 0.,0
    weight=va[i]*vb[j];order=np.lexsort((-j,-i,-weight));used_a=set();used_b=set();score=0.;count=0
    for k in order:
        ia=int(i[k]);ib=int(j[k])
        if ia in used_a or ib in used_b:continue
        used_a.add(ia);used_b.add(ib);score+=float(weight[k]);count+=1
    return score,count


def graph_for(groups):
    pooled=[pool_spectra(g) for g in groups];edges=[]
    for i in range(len(groups)):
        for j in range(i+1,len(groups)):
            best=0.
            for tag in sorted(set(pooled[i])&set(pooled[j])):
                score,count=modified_cosine(pooled[i][tag],pooled[j][tag])
                if count>=6 and score>=.6:best=max(best,score)
            if best:edges.append((i,j,best))
    return edges


def graph_scores(edges,fingerprints):
    values=[np.zeros(len(fps)) for fps in fingerprints]
    for i,j,weight in edges:
        for left,right in [(i,j),(j,i)]:
            reference=fingerprints[right][:5];prob=1/np.arange(1,len(reference)+1);prob/=prob.sum()
            for k,fp in enumerate(fingerprints[left]):
                values[left][k]+=weight**4*float(np.dot(prob,DataStructs.BulkTanimotoSimilarity(fp,reference)))
    return values


def components(n,edges):
    parent=list(range(n))
    def find(x):
        while parent[x]!=x:parent[x]=parent[parent[x]];x=parent[x]
        return x
    for i,j,_ in edges:
        a,b=find(i),find(j)
        if a!=b:parent[b]=a
    groups=collections.defaultdict(list)
    for i in range(n):groups[find(i)].append(i)
    return list(groups.values())


def perturb(groups,kind):
    result=[]
    for index,rows in enumerate(groups):
        seed=int(hashlib.sha256(('20261118:'+str(index)+':'+kind).encode()).hexdigest()[:16],16);rng=np.random.default_rng(seed);out=[]
        for r in rows:
            m=np.asarray(r['ms2_mzs'],float).copy();v=np.asarray(r['ms2_normalized_intensities'],float).copy()
            if kind=='mz_5ppm':m*=1+rng.normal(0,5e-6,len(m))
            elif kind=='intensity_sigma02':v*=np.exp(rng.normal(0,.2,len(v)))
            elif kind=='weak_peak_drop25':
                keep=np.argsort(v,kind='stable')[len(v)//4:];m=m[keep];v=v[keep]
            out.append({**r,'ms2_mzs':m,'ms2_normalized_intensities':v})
        result.append(out)
    return result


def stats(v):
    v=np.asarray(v,float);return {'mrr25':float(v.mean()),'top1':float((v==1).mean()),'top5':float((v>=.2).mean()),'top25':float((v>=.04).mean())}


def main():
    p=argparse.ArgumentParser()
    for name in ['external','benchmark','out','plan']:p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args();a.out.mkdir(exist_ok=True);started=time.monotonic()
    plan=json.loads(a.plan.read_text());assert [x['name'] for x in plan['methods']]==METHODS
    (a.out/'preregistered_plan.json').write_text(json.dumps(plan,indent=2))
    source=json.loads((a.external/'external_evaluation.json').read_text());assert source['status']=='passed'
    csv_path=a.external/'inference/submission.csv';feature_path=a.external/'inference/inference_features.parquet'
    queries=pl.read_parquet(a.benchmark/'external_measured_queries.parquet')
    assert digest(a.benchmark/'external_measured_queries.parquet')==source['source_queries_sha256']
    old=pl.read_csv(csv_path).sort('molecule_id');assert old.height==332 and old['molecule_id'].n_unique()==332
    feature=pl.read_parquet(feature_path,columns=['molecule_id','candidate_key','mass_error_ppm','library','fusion_score'])
    audit=json.loads((a.external/'inference/submission_audit.json').read_text())
    assert audit['status']=='passed' and audit['metric_unique_candidates'] and audit['all_smiles_valid']
    assert audit['submission_sha256']==digest(csv_path)
    print(json.dumps({'stage':'loaded_frozen_inputs','seconds':time.monotonic()-started}),flush=True)
    grouped={g['molecule_id'][0]:g.to_dicts() for g in queries.partition_by('molecule_id',maintain_order=True)}
    strings=[s.split(';') for s in old['smiles']];ids=old['molecule_id'].to_list();groups=[grouped[m] for m in ids]
    feature_groups={g['molecule_id'][0]:g for g in feature.partition_by('molecule_id',maintain_order=True)}
    keys=[feature_groups[m].sort('fusion_score',descending=True,maintain_order=True)['candidate_key'].to_list()[:len(ss)] for m,ss in zip(ids,strings)]
    assert audit['uncached_official_metric_checks']==sum(map(len,strings))
    samples=sorted([(hashlib.sha256((m+':'+str(j)).encode()).hexdigest(),i,j) for i,(m,ss) in enumerate(zip(ids,strings)) for j in range(len(ss))])[:32]
    for _,i,j in samples:assert metric(strings[i][j])==keys[i][j],'Frozen ordered identity reuse failed independent spot check'
    assert all(None not in kk and len(set(kk))==len(kk) and 1<=len(kk)<=25 for kk in keys)
    print(json.dumps({'stage':'reused_verified_official_identities','independent_checks':len(samples),'seconds':time.monotonic()-started}),flush=True)
    fps=[[GEN.GetFingerprint(Chem.MolFromSmiles(s)) for s in ss] for ss in strings]
    fm={g['molecule_id'][0]:{r['candidate_key']:r for r in g.to_dicts()} for g in feature.partition_by('molecule_id',maintain_order=True)}
    for i,m in enumerate(ids):assert all(k in fm[m] for k in keys[i])
    predictions={};times={};graphs={};order_base=[list(range(len(s))) for s in strings]
    # Candidate and query information only; ground truth is still unopened.
    t=time.monotonic();massorders=[]
    for i,m in enumerate(ids):
        errors=np.array([abs(fm[m][k]['mass_error_ppm']) for k in keys[i]]);lib=max(r['library'] for r in fm[m].values())
        massorders.append(sorted(order_base[i],key=lambda j:(errors[j]>5,j)) if errors[0]>5 and lib<.9 else order_base[i])
    mass_seconds=time.monotonic()-t
    for kind in NOISE:
        observed=groups if kind=='clean' else perturb(groups,kind)
        t=time.monotonic();edges=graph_for(observed);network=graph_scores(edges,fps);graph_seconds=time.monotonic()-t
        graphs[kind]={'edges':len(edges),'components':[len(g) for g in components(len(ids),edges)]}
        for name,lam in [('network025',.25),('network035',.35)]:
            predictions[kind,name]=[np.argsort(-(zscore(-np.log(np.arange(1,len(ss)+1)))+lam*zscore(net)),kind='stable').tolist() for ss,net in zip(strings,network)]
            times[kind,name]=graph_seconds
        permutation=np.random.default_rng(20261118).permutation(len(ids))
        t=time.monotonic();fake=graph_scores([(int(permutation[i]),int(permutation[j]),w) for i,j,w in edges],fps)
        predictions[kind,'network_placebo025']=[np.argsort(-(zscore(-np.log(np.arange(1,len(ss)+1)))+.25*zscore(net)),kind='stable').tolist() for ss,net in zip(strings,fake)]
        times[kind,'network_placebo025']=time.monotonic()-t
        predictions[kind,'massgate5']=massorders;times[kind,'massgate5']=mass_seconds
        for name in ['singlecut025','twocut025','rarity025','electron_shift025']:
            t=time.monotonic();orders=[]
            for ss,spectra in zip(strings,observed):
                score=fragment_scores(ss,spectra,name);base=1/(10+np.arange(1,len(ss)+1))
                orders.append(np.argsort(-(.75*base+.25*rrf(score)),kind='stable').tolist())
            predictions[kind,name]=orders;times[kind,name]=time.monotonic()-t
            print(json.dumps({'condition':kind,'method':name,'predictions':len(orders),'labels_opened':False,'seconds':times[kind,name]}),flush=True)
        for name in METHODS:
            assert all(sorted(order)==order_base[i] for i,order in enumerate(predictions[kind,name]))
        print(json.dumps({'condition_complete':kind,'seconds':time.monotonic()-started,'graph':graphs[kind]}),flush=True)
    predictions_file=a.out/'frozen_prediction_orders.json'
    predictions_file.write_text(json.dumps({k+'__'+m:v for (k,m),v in predictions.items()}))
    labels=pl.read_parquet(a.benchmark/'external_labels.parquet');truth=dict(labels.select('molecule_id','truth_key').iter_rows());assert set(truth)==set(ids)
    rr=lambda kk,t:1/(kk.index(t)+1) if t in kk else 0.
    baseline=np.array([rr(kk,truth[m]) for kk,m in zip(keys,ids)])
    assert abs(baseline.mean()-plan['baseline_expected_mrr25'])<1e-12,'Frozen baseline parity failed'
    rows=[{'molecule_id':m,'baseline_rr':float(baseline[i])} for i,m in enumerate(ids)]
    rng=np.random.default_rng(20261118);bootstrap=rng.integers(len(ids),size=(4000,len(ids)));alpha=.05/len(METHODS);result={}
    cluster=components(len(ids),graph_for(groups));cluster_boot=None
    if len(cluster)>=10:cluster_boot=np.random.default_rng(20261118).integers(len(cluster),size=(4000,len(cluster)))
    for name in METHODS:
        condition_metrics={};values_by_condition={}
        for kind in NOISE:
            values=np.array([rr([keys[i][j] for j in order],truth[ids[i]]) for i,order in enumerate(predictions[kind,name])]);values_by_condition[kind]=values
            condition_metrics[kind]=stats(values)
            assert np.array_equal(values>0,baseline>0),'A pure rerank changed shortlist recall'
            for i,value in enumerate(values):rows[i][kind+'__'+name+'_rr']=float(value)
        delta=values_by_condition['clean']-baseline;boot=delta[bootstrap].mean(1)
        extra={}
        if name.startswith('network'):
            if cluster_boot is not None:
                actual_cluster=[[int(permutation[j]) for j in g] for g in cluster] if name=='network_placebo025' else cluster
                sums=np.array([delta[g].sum() for g in actual_cluster]);sizes=np.array([len(g) for g in actual_cluster]);draw=sums[cluster_boot].sum(1)/sizes[cluster_boot].sum(1)
                extra={'component_delta_ci95':np.quantile(draw,[.025,.975]).tolist(),'component_familywise_delta_ci':np.quantile(draw,[alpha/2,1-alpha/2]).tolist()}
            extra.update(graph_components=len(cluster),insufficient_graph_clusters=len(cluster)<10)
        result[name]={'metrics':condition_metrics,'absolute_mrr_delta':float(delta.mean()),'paired_identity_delta_ci95':np.quantile(boot,[.025,.975]).tolist(),
            'familywise_delta_ci':np.quantile(boot,[alpha/2,1-alpha/2]).tolist(),'improved':int((delta>0).sum()),'worsened':int((delta<0).sum()),
            'worst_postprocessor_noise_drop':max(float(values_by_condition['clean'].mean()-v.mean()) for k,v in values_by_condition.items() if k!='clean'),
            'seconds_by_condition':{kind:times[kind,name] for kind in NOISE},'production_promoted':False,**extra}
    pl.DataFrame(rows).write_csv(a.out/'per_identity.csv')
    report={'status':'passed_controlled_forum_ablation','molecules':len(ids),'baseline':stats(baseline),'methods':result,
        'protocol':plan['scope'],'robustness_limit':plan['robustness'],'fitting_performed':False,'source_plan_sha256':digest(a.plan),
        'frozen_prediction_orders_sha256':digest(predictions_file),'actual_test_data_attached':False,'fresh_confirmation_accessed':False,
        'baseline_parity':True,'top25_candidate_sets_unchanged':True,'graphs':graphs,'pandas_imported':'pandas' in sys.modules,
        'identity_reuse':'Original frozen CSV checksum and complete official metric audit; stable original feature ranks;32 hash-selected independent metric checks',
        'placebo_components_use_permuted_membership':True,
        'arrow_bytes_before_release':pa.total_allocated_bytes(),'seconds':time.monotonic()-started,'automatic_promotion':False}
    assert not report['pandas_imported'];del queries,feature,fps,groups,grouped,fm;hypotheses.cache_clear();two_cut.cache_clear();gc.collect();pa.default_memory_pool().release_unused()
    report['arrow_bytes_after_release']=pa.total_allocated_bytes();(a.out/'forum_ablation_report.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2),flush=True)


if __name__=='__main__':main()
