"""Remote 1536-config screen: no hidden/external labels, nested identity folds.

Prepare uses isolated pandas-free Polars/Arrow/LightGBM on host CPU. Evaluate
uses actual T4 CUDA for fusion/ranking. A configuration is not a new technique.
"""
from pathlib import Path
import argparse
import gc
import hashlib
import json
import os
import sys
import time
import numpy as np

FEATURES = ['analog','library','coconut','mass_error_ppm','log_candidate_count',
            'mass','logp','tpsa','hbd','hba','rings','rotatable','sp3','heavy','fp_density',
            'cut_intensity_coverage','cut_peak_coverage','cut_top10_coverage','cut_log_hypotheses',
            'cut_match_precision','loss_intensity_coverage','cut_applicable','cut_spectrum_count']
VARIANTS = [(7,80),(7,120),(15,80),(15,120),(31,80),(31,120)]
SHAPES = {'rrf':[1.,3.,5.,10.,20.,40.,80.,160.],
          'rank_power':[.25,.5,.75,1.,1.5,2.,3.,4.],
          'softmax':[.05,.1,.2,.4,.8,1.6,3.2,6.4],
          'clipped_z':[.25,.5,1.,1.5,2.,3.,4.,6.]}
ALPHAS = [0.,.0625,.125,.1875,.25,.375,.5,.625]
SEED = 20261117


def write(path, value):
    Path(path).write_text(json.dumps(value, indent=2, allow_nan=False))


def configs():
    return [{'id':i,'variant':v,'leaves':VARIANTS[v][0],'rounds':VARIANTS[v][1],
             'family':f,'shape':s,'alpha':a}
            for i,(v,f,s,a) in enumerate((v,f,s,a) for v in range(6)
                for f in SHAPES for s in SHAPES[f] for a in ALPHAS)]


def plan():
    return {'seed':SEED,'configs':configs(),'configuration_count':1536,
            'distinct_ranker_settings':6,'fusion_families':list(SHAPES),
            'not_1536_distinct_techniques':True,'outer_folds':3,'inner_folds':3,
            'selection':'For each outer fold choose only from its inner identity-OOF predictions.',
            'primary':'Nested outer MRR@25 and top1 versus same-fold default global ranker.',
            'secondary':'All-development OOF grid is exploratory; winning row is optimistically selected.',
            'heldout_external_or_test_read':False,'cohort':'156 existing development identities; conditional candidate catalogue',
            'upstream_features':'Precomputed analogue/library and chemical features remain frozen; nested claim applies to this downstream screen, not a full rebuild of upstream source features.',
            'fresh_confirmation_required':True,'production_promotion':False,'official_submission':False,
            'cpu_fit_upper_bound':288,'gpu_scoring':'Actual T4 CUDA; host CPU fits LightGBM.',
            'runtime_budget_seconds':2700,'source_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}


def spectrum_vector(row):
    mz=np.asarray(row['ms2_mzs'],float);v=np.asarray(row['ms2_normalized_intensities'],float)
    precursor=float(row['precursor_mz'])
    ok=np.isfinite(mz)&np.isfinite(v)&(v>0)&(mz>0)&(np.abs(mz-precursor)>1)
    mz,v=mz[ok],v[ok]
    if len(v):
        ok=v>=.005*v.max();mz,v=mz[ok],v[ok]
    if not len(v):mz,v=np.array([precursor]),np.array([1.])
    v=v/v.sum();rel=mz/max(precursor,1);adduct=str(row.get('adduct',''))
    loss=precursor-mz
    return np.asarray([np.log1p(precursor),float(str(row.get('ionization_mode','')).casefold().startswith('neg')),
        float(adduct=='[M+H]+'),float(adduct=='[M-H]-'),float('Na' in adduct or 'K]' in adduct),
        np.log1p(len(v)),float(-(v*np.log(np.maximum(v,1e-20))).sum()/max(np.log(len(v)),1)),
        float(v.max()),float(v[rel<.25].sum()),float(v[rel>.75].sum()),float(v@rel),
        float(np.sqrt(v@(rel-v@rel)**2)),float(v[np.abs(loss-18.010565)<.01].sum()),
        float(v[np.abs(loss-43.989829)<.01].sum())])


def prepare(args):
    import importlib.util
    assert importlib.util.find_spec('pandas') is None,'Use isolated no-pandas environment'
    import polars as pl
    import pyarrow as pa
    import pyarrow.parquet as pq
    import lightgbm as lgb
    from sklearn.cluster import KMeans
    from sklearn.preprocessing import StandardScaler
    started=time.monotonic();out=args.out;out.mkdir(exist_ok=True,parents=True)
    frozen=plan();assert len(frozen['configs'])==1536
    write(out/'frozen_plan.json',frozen)
    pairs=pl.read_parquet(args.ablation/'pairs.parquet').filter(pl.col('split')=='dev')
    meta=pl.read_parquet(args.ablation/'manifest.parquet').filter(pl.col('split')=='dev')
    groups=[]
    for frame in pairs.partition_by('molecule_id',maintain_order=True):
        key=str(frame['truth_key'][0]);mid=str(frame['molecule_id'][0]);digest=hashlib.sha256(key.encode()).hexdigest()
        groups.append({'id':mid,'truth':key,'x':frame.select(FEATURES).to_numpy().astype(np.float32),
                       'y':frame['label'].to_numpy().astype(np.int8),'outer':int(digest[:8],16)%3,
                       'inner':int(digest[8:16],16)%3,'analog':frame['analog'].to_numpy().astype(float)})
    groups.sort(key=lambda g:g['id'])
    assert len(groups)==156 and len({g['truth'] for g in groups})==156
    assert all(g['y'].sum()<=1 and not np.isinf(g['x']).any() for g in groups)
    wanted={int(row['row_id']):row for row in meta.to_dicts()};q={g['id']:[] for g in groups};offset=0
    for batch in pq.ParquetFile(args.train).iter_batches(batch_size=8192,columns=['ms2_mzs','ms2_normalized_intensities','precursor_mz']):
        indexes=[rid-offset for rid in wanted if offset<=rid<offset+len(batch)]
        if not indexes:
            offset+=len(batch);continue
        for rid,row in zip([offset+i for i in indexes],batch.take(np.asarray(indexes,dtype=np.int64)).to_pylist()):
            merged={**wanted[rid],**row};q[str(merged['molecule_id'])].append(spectrum_vector(merged))
        offset+=len(batch)
    q={key:np.vstack(value) for key,value in q.items()};assert all(np.isfinite(v).all() for v in q.values())
    del pairs,meta;gc.collect();pa.default_memory_pool().release_unused()
    contexts=[];fit_count=0
    def fit(train,variant):
        nonlocal fit_count
        leaves,rounds=VARIANTS[variant]
        data=lgb.Dataset(np.concatenate([g['x'] for g in train]),label=np.concatenate([g['y'] for g in train]),
                         group=[len(g['y']) for g in train],feature_name=FEATURES)
        model=lgb.train({'objective':'lambdarank','num_leaves':leaves,'max_depth':5,
            'learning_rate':.035,'min_data_in_leaf':40,'feature_fraction':.9,'num_threads':2,
            'seed':20261115,'verbosity':-1},data,num_boost_round=rounds)
        fit_count+=1;return model
    for outer in range(3):
        train_outer=[g for g in groups if g['outer']!=outer]
        for inner in list(range(3))+[None]:
            train=[g for g in train_outer if inner is None or g['inner']!=inner]
            valid=[g for g in (groups if inner is None else train_outer) if (g['outer']==outer if inner is None else g['inner']==inner)]
            assert not {g['truth'] for g in train}&{g['truth'] for g in valid}
            name=f'o{outer}_'+('eval' if inner is None else f'i{inner}')
            spectra=np.vstack([q[g['id']] for g in train]);weights=np.concatenate([np.full(len(q[g['id']]),1/len(q[g['id']])) for g in train])
            scaler=StandardScaler().fit(spectra,sample_weight=weights);z=np.clip(scaler.transform(spectra),-4,4)
            cluster=KMeans(n_clusters=3,n_init=10,random_state=20261116).fit(z,sample_weight=weights)
            temperature=max(float(np.average((cluster.transform(z)**2).min(1),weights=weights)),1.)
            def gate(group):
                logits=-cluster.transform(np.clip(scaler.transform(q[group['id']]),-4,4))**2/temperature
                exp=np.exp(logits-logits.max(1,keepdims=True));return (exp/exp.sum(1,keepdims=True)).mean(0)
            assignment=[int(gate(g).argmax()) for g in train];support=[assignment.count(i) for i in range(3)]
            payload={};entries=[];fit_seconds=[]
            for j,g in enumerate(valid):
                payload[f'y{j}']=g['y'];payload[f'a{j}']=g['analog'];payload[f'g{j}']=gate(g)
                payload[f'p{j}']=np.zeros((6,4,len(g['y'])),dtype=np.float64)
                entries.append({'index':j,'id':g['id'],'truth':g['truth'],'outer':outer})
            for variant in range(6):
                then=time.monotonic();global_model=fit(train,variant)
                models=[global_model]+[fit([g for g,c in zip(train,assignment) if c==i],variant) if support[i]>=20 else global_model for i in range(3)]
                for j,g in enumerate(valid):
                    payload[f'p{j}'][variant]=np.vstack([model.predict(g['x'],num_threads=2) for model in models])
                fit_seconds.append(time.monotonic()-then);del models,global_model;gc.collect()
            np.savez_compressed(out/(name+'.npz'),**payload)
            contexts.append({'name':name,'outer':outer,'inner':inner,'validation':entries,'expert_support':support,
                             'ranker_fit_seconds_by_variant':fit_seconds,'train_identities':len(train)})
            print(json.dumps({'cache_complete':name,'groups':len(valid),'fits':fit_count,'seconds':time.monotonic()-started}),flush=True)
            del payload;gc.collect()
    write(out/'contexts.json',contexts)
    report={'status':'passed_prepare_only','fit_count':fit_count,'contexts':len(contexts),'development_identities':156,
            'maximum_candidates':max(len(g['y']) for g in groups),'cpu_fitting_seconds':time.monotonic()-started,
            'pandas_imported':'pandas' in sys.modules,'gpu_used':False,'external_or_test_labels_read':False,
            'arrow_bytes_at_exit':pa.total_allocated_bytes()}
    assert not report['pandas_imported'];write(out/'prepare_report.json',report)


def evaluate(args):
    import csv
    import torch
    assert torch.cuda.is_available(),'Real T4 runtime required'
    device_name=torch.cuda.get_device_name(0);assert 'T4' in device_name,device_name
    torch.set_num_threads(2);started=time.monotonic();out=args.out
    frozen=json.loads((out/'frozen_plan.json').read_text());grid=frozen['configs'];contexts=json.loads((out/'contexts.json').read_text())
    prepare_report=json.loads((out/'prepare_report.json').read_text());assert prepare_report['status']=='passed_prepare_only'
    default=next(i for i,c in enumerate(grid) if c['variant']==3 and c['family']=='rrf' and c['shape']==10 and c['alpha']==0.)
    rr_by_context={};group_ids={};context_seconds={};numeric_deltas=[]
    alphas=torch.tensor(ALPHAS,dtype=torch.float64,device='cuda')[:,None]
    def transform(x,family,shape):
        n=x.shape[-1]
        if family in ['rrf','rank_power']:
            order=torch.argsort(x,dim=-1,descending=True,stable=True)
            ranks=torch.argsort(order,dim=-1,stable=True).to(torch.float64)+1
            return 1/(shape+ranks) if family=='rrf' else ((n+1-ranks)/n)**shape
        centered=x-x[...,:1]
        z=(centered-centered.mean(-1,keepdim=True))/centered.std(-1,keepdim=True,correction=0).clamp_min(1e-12)
        return torch.softmax(z/shape,dim=-1) if family=='softmax' else z.clamp(-shape,shape)/shape
    def compute(data,j,validate_numpy=False):
        labels=np.asarray(data[f'y{j}']);a=np.asarray(data[f'a{j}']);p=np.asarray(data[f'p{j}']);g=np.asarray(data[f'g{j}'])
        a_t=torch.from_numpy(a).to('cuda');p_t=torch.from_numpy(p).to('cuda');gate=torch.from_numpy(g).to('cuda')
        truth=np.flatnonzero(labels);truth_index=int(truth[0]) if len(truth) else None
        all_rr=[];max_error=0.
        for variant in range(6):
            x=torch.cat([a_t[None,:],p_t[variant]],dim=0)
            for family in SHAPES:
                for shape in SHAPES[family]:
                    t=transform(x,family,shape);expert=(gate[:,None]*t[2:]).sum(0)
                    scores=.25*t[0][None,:]+(.75-alphas)*t[1][None,:]+alphas*expert[None,:]
                    if validate_numpy and family=='rrf':
                        order=np.argsort(-np.concatenate([a[None,:],p[variant]],axis=0),axis=-1,kind='stable')
                        ranks=np.argsort(order,axis=-1,kind='stable')+1;nt=1/(shape+ranks)
                        expected=.25*nt[0]+(.75-np.asarray(ALPHAS)[:,None])*nt[1]+np.asarray(ALPHAS)[:,None]*(g[:,None]*nt[2:]).sum(0)
                        error=float(np.abs(scores.cpu().numpy()-expected).max());max_error=max(max_error,error)
                    # Fixed numerical tie resolution, chosen without accuracy labels.
                    scores=torch.round(scores*1e12)/1e12
                    if truth_index is None:values=torch.zeros(8,dtype=torch.float64,device='cuda')
                    else:
                        threshold=scores[:,truth_index][:,None]
                        before=(scores>threshold)|((scores==threshold)&(torch.arange(len(a),device='cuda')[None,:]<truth_index))
                        rank=before.sum(1)+1;values=torch.where(rank<=25,1/rank.to(torch.float64),0.)
                    all_rr.append(values)
        result=torch.cat(all_rr).cpu().numpy()
        del a_t,p_t,gate,x,t,expert,scores,all_rr
        return result,max_error
    # Independent RRF score-formula check on real features, not local fixtures.
    for context in contexts:
        then=time.monotonic();name=context['name'];matrix=np.zeros((1536,len(context['validation'])))
        with np.load(out/(name+'.npz'),allow_pickle=False) as data:
            for j,entry in enumerate(context['validation']):
                matrix[:,j],error=compute(data,j,validate_numpy=(j==0))
                if j==0:numeric_deltas.append(error)
        torch.cuda.synchronize();context_seconds[name]=time.monotonic()-then
        assert np.isfinite(matrix).all() and np.max(numeric_deltas)<1e-12
        rr_by_context[name]=matrix;group_ids[name]=[e['id'] for e in context['validation']]
        print(json.dumps({'gpu_context_complete':name,'seconds':context_seconds[name]}),flush=True)
    outer_results=[];selected=[];all_oof=[]
    for outer in range(3):
        inner=np.concatenate([rr_by_context[f'o{outer}_i{i}'] for i in range(3)],axis=1)
        means=inner.mean(1)
        # Fixed .005 improvement threshold and low-complexity tie handling.
        chosen=int(np.argmax(means))
        if means[chosen]<means[default]+.005:chosen=default
        validation=rr_by_context[f'o{outer}_eval'];all_oof.append(validation)
        selected.append({'outer':outer,'config':grid[chosen],'inner_mrr25':float(means[chosen]),'inner_reference_mrr25':float(means[default])})
        for mid,base,value in zip(group_ids[f'o{outer}_eval'],validation[default],validation[chosen]):
            outer_results.append({'molecule_id':mid,'outer':outer,'baseline_rr':float(base),'selected_rr':float(value),'selected_config_id':chosen})
    baseline=np.asarray([r['baseline_rr'] for r in outer_results]);chosen=np.asarray([r['selected_rr'] for r in outer_results]);difference=chosen-baseline
    assert len(outer_results)==156 and len(set(r['molecule_id'] for r in outer_results))==156
    rng=np.random.default_rng(SEED);boot=rng.integers(156,size=(4000,156))
    oof=np.concatenate(all_oof,axis=1);winner=int(np.argmax(oof.mean(1)))
    with (out/'screening_results.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(grid[0])+['development_oof_mrr25','development_oof_top1','selected_outer_count','selection_bias_warning']);writer.writeheader()
        for i,c in enumerate(grid):writer.writerow({**c,'development_oof_mrr25':float(oof[i].mean()),'development_oof_top1':float((oof[i]==1).mean()),'selected_outer_count':sum(s['config']['id']==i for s in selected),'selection_bias_warning':'exploratory_only_not_final_holdout'})
    with (out/'nested_per_identity.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(outer_results[0]));writer.writeheader();writer.writerows(outer_results)
    stats=lambda v:{'mrr25':float(v.mean()),'top1':float((v==1).mean()),'molecules':len(v)}
    report={'status':'passed_nested_screen_only','configuration_count':1536,'configurations_completed':len(grid),
        'ranker_settings':6,'fusion_families':4,'not_distinct_novel_techniques':True,
        'distinct_rr_outcome_vectors':len({hashlib.sha256(row.tobytes()).hexdigest() for row in oof}),
        'nested_outer_baseline':stats(baseline),'nested_outer_selected':stats(chosen),'absolute_mrr_delta':float(difference.mean()),
        'paired_identity_bootstrap_delta95':np.quantile(difference[boot].mean(1),[.025,.975]).tolist(),
        'selected_by_fold':selected,'exploratory_all_oof_winner':grid[winner],'exploratory_winner_mrr':float(oof[winner].mean()),
        'winner_requires_fresh_confirmation':True,'frozen_upstream_features_limit':frozen['upstream_features'],
        'gpu_name':device_name,'actual_cuda_scoring':True,'maximum_cpu_gpu_score_error':max(numeric_deltas),
        'gpu_evaluation_seconds':time.monotonic()-started,'gpu_context_seconds':context_seconds,
        'peak_cuda_allocated_bytes':int(torch.cuda.max_memory_allocated()),'prepare':prepare_report,
        'hardware_scope':'T4 CUDA fusion/ranking; LightGBM fits use CPU inside the T4 host.',
        'efficiency_scope':'Shared feature/model caches and vectorized fusion; amortized timing is not 1536 independent full-pipeline runtimes.',
        'robustness_scope':'Nested identity generalization and numerical CPU/GPU parity, not an end-to-end spectral-stress improvement.',
        'evaluation_source_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'numeric_stability':'center before standardization; quantize fused float64 scores to 12 decimals; stable original candidate index breaks ties',
        'rmse_improvement':None,'external_or_test_read':False,'production_promoted':False,'official_submission':False,
        'colab_tested':False,'pandas_imported':'pandas' in sys.modules}
    assert not report['pandas_imported'];write(out/'nested_screen_report.json',report)
    del rr_by_context,oof,all_oof,alphas;gc.collect();torch.cuda.empty_cache()
    write(out/'gpu_cleanup.json',{'remaining_allocated_bytes':int(torch.cuda.memory_allocated()),'worker_exits_after_receipt':True})
    print(json.dumps(report,indent=2),flush=True)


def main():
    p=argparse.ArgumentParser();p.add_argument('--stage',choices=['prepare','evaluate'],required=True)
    p.add_argument('--ablation',type=Path);p.add_argument('--train',type=Path);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    assert Path('/kaggle/working').exists() or Path('/content').exists(),'Remote execution only'
    (prepare if a.stage=='prepare' else evaluate)(a)


if __name__=='__main__':main()
