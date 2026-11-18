"""Actual predicted-regime-weighted ranking experts, grouped/source-transfer tests."""
from pathlib import Path
import argparse,gc,hashlib,importlib.util,json,shutil,sys,time
assert importlib.util.find_spec('pandas') is None
import numpy as np
import polars as pl
import pyarrow as pa
import lightgbm as lgb
from scipy.stats import rankdata

def rrf(v):return 1/(10+rankdata(-np.asarray(v),method='average'))
def guess(keys,model_scores,base,weight,protect):
    reference={k:1/(10+i) for i,k in enumerate(base,1)}
    fused=(1-weight)*np.array([reference.get(k,0.) for k in keys])+weight*rrf(model_scores)
    out=base[:protect];seen=set(out)
    for key in [keys[i] for i in np.argsort(-fused,kind='stable')]+base:
        if key not in seen:out.append(key);seen.add(key)
        if len(out)==25:break
    return out
def rr(order,target):return 1/(order.index(target)+1) if target in order[:25] else 0.

def main():
    p=argparse.ArgumentParser();p.add_argument('--backend');p.add_argument('--ablation',type=Path);p.add_argument('--out',type=Path);a=p.parse_args();a.out.mkdir(exist_ok=True);start=time.monotonic()
    root=a.ablation;relative=next(root.rglob('relative_preparation_report.json')).parent;classroot=next(root.rglob('frozen_physics_classifiers.json')).parent
    frame=pl.read_parquet(relative/'relative_full.parquet').sort('row_id');train=pl.read_parquet(relative/'relative_training.parquet');prep=json.loads((relative/'relative_preparation_report.json').read_text())
    features=prep['variants']['relative_mass_bin5'];base=json.loads((relative/'baseline_key_orders.json').read_text());routing=pl.read_parquet(classroot/'routing_probabilities.parquet')
    parentfile=next(root.rglob('ring_router_measured_parents.parquet'));parentkeys=set(pl.read_parquet(parentfile,columns=['metric_key','role']).filter(pl.col('role')=='train')['metric_key'])
    assert not parentkeys&set(frame['truth_key']),'Classifier parents overlap ranking queries'
    gatecols=[f'{name}_{i}' for name in ['physics','ring'] for i in range(4)]
    assert routing['molecule_id'].n_unique()==routing.height
    for name in ['physics','ring']:assert np.allclose(routing.select([f'{name}_{i}' for i in range(4)]).to_numpy().sum(1),1.)
    support=dict(routing.select('molecule_id','supported').iter_rows());gates={r['molecule_id']:r for r in routing.to_dicts()}
    for c in gatecols:
        mapping={r['molecule_id']:r[c] for r in routing.to_dicts()};train=train.with_columns(pl.col('molecule_id').replace_strict(mapping,default=.25).cast(pl.Float64).alias(c))
    trainpath=a.out/'expert_training.parquet';train.write_parquet(trainpath,compression='zstd')
    from pyspark.sql import SparkSession,functions as F
    from pyspark.ml.feature import VectorAssembler
    from synapse.ml.lightgbm import LightGBMRanker
    spark=(SparkSession.builder.master('local[2]').appName('CASMI-electronic-regime-experts').config('spark.ui.enabled','false').config('spark.driver.memory','3g')
        .config('spark.driver.bindAddress','127.0.0.1').config('spark.driver.host','127.0.0.1').config('spark.sql.shuffle.partitions','2')
        .config('spark.jars.packages','com.microsoft.azure:synapseml-lightgbm_2.12:1.1.3').config('spark.jars.repositories','https://mmlspark.blob.core.windows.net/maven').getOrCreate())
    spark.sparkContext.setLogLevel('WARN');sf=VectorAssembler(inputCols=features,outputCol='features').transform(spark.read.parquet(str(trainpath))).cache();sf.count()
    names=['global']+[f'{k}_{i}' for k in ['physics','ring'] for i in range(4)];fold_predictions={m:{n:np.full(frame.height,np.nan) for n in names} for m in ['oof','source_transfer']};fits=[]
    def fit(name,fold=None,cohort=None,tag=''):
        sub=sf
        if fold is not None:sub=sub.filter(F.col('fold_id')!=fold)
        if cohort is not None:sub=sub.filter(F.col('cohort')!=cohort)
        # Preserve total query weight, and hence its scale relative to lambdaL2.
        # Count queries once: candidate-rich groups must not dominate this scale.
        local=train
        if fold is not None:local=local.filter(pl.col('fold_id')!=fold)
        if cohort is not None:local=local.filter(pl.col('cohort')!=cohort)
        unique=local.unique(subset=['query_group_id'],maintain_order=True)
        base_weights=unique['query_weight'].to_numpy().astype(float)
        raw_weights=base_weights if name=='global' else base_weights*(.02+.98*unique[name].to_numpy())
        scale=float(base_weights.sum()/raw_weights.sum())
        normalized=raw_weights*scale
        assert np.isfinite(normalized).all() and (normalized>0).all()
        assert np.isclose(normalized.sum(),base_weights.sum(),rtol=1e-12)
        # Uniform gates are exactly the global loss weights, not fourfold regularization.
        uniform=base_weights*(.02+.98*.25)
        uniform*=base_weights.sum()/uniform.sum()
        assert np.allclose(uniform,base_weights,rtol=1e-12,atol=1e-12)
        weighting={'normalization_scale':scale,'query_count':len(base_weights),
            'total_base_weight':float(base_weights.sum()),'total_expert_weight':float(normalized.sum()),
            'effective_queries':float(normalized.sum()**2/(normalized@normalized)),
            'uniform_gate_matches_global':True}
        expression=F.col('query_weight') if name=='global' else F.col('query_weight')*(F.lit(.02)+F.lit(.98)*F.col(name))*F.lit(scale)
        sub=sub.withColumn('expert_weight',expression)
        sub=sub.repartition(1).sortWithinPartitions('query_group_id','row_id');t=time.monotonic()
        model=LightGBMRanker(objective='lambdarank',featuresCol='features',labelCol='label',groupCol='query_group_id',weightCol='expert_weight',
            numIterations=120,numLeaves=7,maxDepth=4,learningRate=.035,minDataInLeaf=80,numThreads=2,numTasks=1,baggingSeed=20261118,featureFraction=.9,
            lambdaL2=10.,executionMode='bulk',repartitionByGroupingColumn=False).fit(sub)
        folder=a.out/('native_'+tag+'_'+name);model.saveNativeModel(str(folder),overwrite=True);path=next(folder.glob('part-*'));booster=lgb.Booster(model_file=str(path))
        fits.append({'tag':tag,'expert':name,'seconds':time.monotonic()-t,**weighting});return model,booster,path
    try:
        conditions=[('oof',fold,None,frame.filter(pl.col('fold_id')==fold)) for fold in range(3)]+[('source_transfer',None,c,frame.filter(pl.col('cohort')==c)) for c in ['external332','consumed128']]
        for mode,fold,cohort,evaluation in conditions:
            evaluation=evaluation.sort('row_id');idx=evaluation['row_id'].to_numpy();x=evaluation.select(features).to_numpy();tag=mode+'_'+str(fold if fold is not None else cohort)
            for name in names:
                model,booster,_=fit(name,fold,cohort,tag);fold_predictions[mode][name][idx]=booster.predict(x,num_threads=2);del model,booster;gc.collect()
            print(json.dumps({'completed':tag,'seconds':time.monotonic()-start}),flush=True)
        assert all(np.isfinite(v).all() for d in fold_predictions.values() for v in d.values())
        groups=list(frame.partition_by('molecule_id',maintain_order=True));permuted={}
        for cohort in ['external332','consumed128']:
            mids=sorted(g['molecule_id'][0] for g in groups if g['cohort'][0]==cohort and support.get(g['molecule_id'][0],False));rng=np.random.default_rng(20261118);other=rng.permutation(mids)
            permuted.update(dict(zip(mids,other)))
        records=[];channels=['global','physics','ring','uniform_physics','permuted_physics']
        for mode,values in fold_predictions.items():
            for g in groups:
                mid=g['molecule_id'][0];idx=g['row_id'].to_numpy();keys=g['candidate_key'].to_list();target=g['truth_key'][0];cohort=g['cohort'][0];baseline=base[mid]
                scores={'global':values['global'][idx]};physical=np.stack([rrf(values[f'physics_{i}'][idx]) for i in range(4)])
                ring=np.stack([rrf(values[f'ring_{i}'][idx]) for i in range(4)]);route=gates.get(mid,{c:.25 for c in gatecols})
                pp=np.array([route[f'physics_{i}'] for i in range(4)]);rp=np.array([route[f'ring_{i}'] for i in range(4)])
                wrong=gates.get(permuted.get(mid,''),{c:.25 for c in gatecols});wp=np.array([wrong[f'physics_{i}'] for i in range(4)])
                scores.update(physics=pp@physical,ring=rp@ring,uniform_physics=physical.mean(0),permuted_physics=wp@physical)
                row={'mode':mode,'cohort':cohort,'molecule_id':mid,'baseline':rr(baseline,target)}
                for channel in channels:
                    for weight in [.1,.25,.5]:
                        for protect in [0,1]:
                            name=f'{channel}_w{weight}_protect{protect}'
                            order=baseline if channel!='global' and not support.get(mid,False) else guess(keys,scores[channel],baseline,weight,protect)
                            row[name]=rr(order,target)
                records.append(row)
        per=pl.DataFrame(records);per.write_csv(a.out/'experts_development_per_identity.csv');summary={};variants=[c for c in per.columns[4:] if not c.startswith('permuted_physics')]
        candidates=[]
        for variant in variants:
            result={};deltas=[];loss=[]
            for mode in ['oof','source_transfer']:
                for cohort in ['external332','consumed128']:
                    g=per.filter((pl.col('mode')==mode)&(pl.col('cohort')==cohort));b=g['baseline'].to_numpy();v=g[variant].to_numpy();delta=float((v-b).mean())
                    result[mode+'_'+cohort]={'mrr25':float(v.mean()),'baseline_mrr25':float(b.mean()),'delta':delta,'top1':float((v==1).mean()),'molecules':len(v)}
                    deltas.append(delta);loss.append(int((b==1).sum()-(v==1).sum()))
            item={'name':variant,'worst_domain_delta':min(deltas),'max_top1_loss':max(loss),'results':result};candidates.append(item)
        eligible=[v for v in candidates if v['worst_domain_delta']>0 and v['max_top1_loss']<=0];chosen=max(eligible,key=lambda x:x['worst_domain_delta']) if eligible else None
        quantum_advantage=[]
        for w in [.1,.25,.5]:
            for k in [0,1]:
                name=f'physics_w{w}_protect{k}';controls=[f'{c}_w{w}_protect{k}' for c in ['global','ring','uniform_physics','permuted_physics']]
                advantage=min(float((g[name]-g[c]).mean()) for mode in ['oof','source_transfer'] for cohort in ['external332','consumed128']
                    for g in [per.filter((pl.col('mode')==mode)&(pl.col('cohort')==cohort))] for c in controls)
                quantum_advantage.append({'name':name,'worst_delta_vs_all_matched_controls':advantage})
        exports={}
        if chosen:
            channel=chosen['name'].split('_w')[0];needed=['global'] if channel=='global' else [f'{"physics" if channel in ["physics","uniform_physics"] else "ring"}_{i}' for i in range(4)]
            for name in needed:
                model,booster,path=fit(name,tag='full');destination=a.out/(name+'.txt');shutil.copyfile(path,destination)
                fixture=train.head(64);fpath=a.out/'parity_input.parquet';fixture.write_parquet(fpath);native=model.transform(VectorAssembler(inputCols=features,outputCol='features').transform(spark.read.parquet(str(fpath))))
                paritydir=a.out/('full_parity_'+name);native.select('row_id','prediction').coalesce(1).write.mode('overwrite').parquet(str(paritydir))
                expected=pl.read_parquet(str(paritydir/'*.parquet')).sort('row_id')['prediction'].to_numpy();actual=booster.predict(fixture.sort('row_id').select(features).to_numpy(),num_threads=2);error=float(abs(expected-actual).max());assert error<1e-7
                exports[name]={'file':destination.name,'sha256':hashlib.file_digest(destination.open('rb'),'sha256').hexdigest(),'native_jvm_parity_max_error':error};del model,booster;gc.collect()
            (a.out/'frozen_experts_selection.json').write_text(json.dumps({'chosen':chosen,'models':exports,'features':features,'classifier_selection_sha256':hashlib.file_digest((classroot/'frozen_physics_classifiers.json').open('rb'),'sha256').hexdigest(),
                'new_confirmation_labels_read':False,'production_promoted':False,'unsupported_regime_policy':'Exact legacy list retained'},indent=2))
        report={'status':'selected_domain_guarded_experts' if chosen else 'no_expert_passed_domain_gate','chosen':chosen,'candidates':candidates,'quantum_specific_controls':quantum_advantage,
            'ranking_queries':len(groups),'candidate_rows':frame.height,'fits':fits,'classifier_training_identity_overlap':0,'query_weight_scale_preserved':True,'query_true_quantum_regime_used':False,
            'selection':'Loss-scale-normalized follow-up fixed before results; consumed exploratory development only. Positive worst delta across identity OOF and both source-transfer directions; no net top1 loss. This is consumed development, not confirmation.',
            'new_confirmation_labels_read':False,'pandas_imported':'pandas' in sys.modules,'seconds':time.monotonic()-start,'production_promoted':False,'colab_tested':False}
        (a.out/'physics_experts_report.json').write_text(json.dumps(report,indent=2,allow_nan=False));print(json.dumps({'status':report['status'],'chosen':chosen,'seconds':report['seconds']},indent=2),flush=True)
    finally:sf.unpersist();spark.catalog.clearCache();spark.stop();gc.collect();pa.default_memory_pool().release_unused()
if __name__=='__main__':main()
