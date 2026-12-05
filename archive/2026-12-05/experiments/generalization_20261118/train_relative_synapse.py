"""Source-transfer controls and OOF selection; no locked outcomes available."""
from pathlib import Path
import argparse,gc,hashlib,importlib.util,json,shutil,sys,time
assert importlib.util.find_spec('pandas') is None
import numpy as np
import polars as pl
import pyarrow as pa
import lightgbm as lgb

def save(p,v):p.write_text(json.dumps(v,indent=2,allow_nan=False))
def rr(order,t):return 1/(order.index(t)+1) if t in order[:25] else 0.
def orders(g,pred,base,k,w):
    idx=np.argsort(-pred,kind='stable');ranks=np.empty(len(pred));ranks[idx]=1/(10+np.arange(1,len(pred)+1))
    keys=g['candidate_key'].to_list();bm={v:1/(10+i) for i,v in enumerate(base,1)}
    score=(1-w)*np.array([bm.get(v,0.) for v in keys])+w*ranks
    out=base[:k];seen=set(out)
    for v in [keys[i] for i in np.argsort(-score,kind='stable')]+base:
        if v not in seen:out.append(v);seen.add(v)
        if len(out)==25:break
    return out

def main():
    p=argparse.ArgumentParser()
    for n in ['backend','ablation','out']:p.add_argument('--'+n,required=True,type=str if n=='backend' else Path)
    a=p.parse_args();a.out.mkdir(exist_ok=True);started=time.monotonic()
    prep=json.loads((a.ablation/'relative_preparation_report.json').read_text());frame=pl.read_parquet(a.ablation/'relative_full.parquet');base=json.loads((a.ablation/'baseline_key_orders.json').read_text())
    from pyspark.sql import SparkSession,functions as F
    from pyspark.ml.feature import VectorAssembler
    from synapse.ml.lightgbm import LightGBMRanker
    spark=(SparkSession.builder.master('local[2]').appName('CASMI-relative-evidence').config('spark.ui.enabled','false').config('spark.driver.memory','3g')
        .config('spark.driver.bindAddress','127.0.0.1').config('spark.driver.host','127.0.0.1').config('spark.sql.shuffle.partitions','2')
        .config('spark.jars.packages','com.microsoft.azure:synapseml-lightgbm_2.12:1.1.3').config('spark.jars.repositories','https://mmlspark.blob.core.windows.net/maven').getOrCreate())
    spark.sparkContext.setLogLevel('WARN');sf=spark.read.parquet(str(a.ablation/'relative_training.parquet'));groups=list(frame.partition_by('molecule_id',maintain_order=True));configurations=[];predictions={}
    def fit(features,fold=None,exclude_cohort=None):
        sub=sf
        if fold is not None:sub=sub.filter(F.col('fold_id')!=fold)
        if exclude_cohort is not None:sub=sub.filter(F.col('cohort')!=exclude_cohort)
        sub=sub.repartition(1).sortWithinPartitions('query_group_id','row_id');vectors=VectorAssembler(inputCols=features,outputCol='features').transform(sub)
        return LightGBMRanker(objective='lambdarank',featuresCol='features',labelCol='label',groupCol='query_group_id',weightCol='query_weight',
            numIterations=120,numLeaves=7,maxDepth=4,learningRate=.035,minDataInLeaf=80,numThreads=2,numTasks=1,baggingSeed=20261118,
            featureFraction=.9,lambdaL2=10.,executionMode='bulk',repartitionByGroupingColumn=False).fit(vectors)
    def native(model,name):
        folder=a.out/name;model.saveNativeModel(str(folder),overwrite=True);path=next(folder.glob('part-*'));return lgb.Booster(model_file=str(path)),path
    try:
        for variant,features in prep['variants'].items():
            oof=np.full(frame.height,np.nan);cross=np.full(frame.height,np.nan)
            for fold in range(3):
                model=fit(features,fold=fold);booster,_=native(model,variant+'_fold'+str(fold));v=frame.filter(pl.col('fold_id')==fold)
                oof[v['row_id'].to_numpy()]=booster.predict(v.select(features).to_numpy(),num_threads=2);del model,booster,v;gc.collect()
            for cohort in ['external332','consumed128']:
                model=fit(features,exclude_cohort=cohort);booster,_=native(model,variant+'_leave_'+cohort);v=frame.filter(pl.col('cohort')==cohort)
                cross[v['row_id'].to_numpy()]=booster.predict(v.select(features).to_numpy(),num_threads=2);del model,booster,v;gc.collect()
            assert np.isfinite(oof).all() and np.isfinite(cross).all();predictions[variant]=(oof,cross)
            for k in [0,1,3]:
                for w in [.1,.25,.5]:
                    results={};deltas=[];top1loss=[]
                    for mode,values in [('oof',oof),('leave_cohort_out',cross)]:
                        scores={'external332':[],'consumed128':[]};refs={c:[] for c in scores}
                        for g in groups:
                            mid=g['molecule_id'][0];cohort=g['cohort'][0];target=g['truth_key'][0]
                            ref=rr(base[mid],target);guess=orders(g,values[g['row_id'].to_numpy()],base[mid],k,w)
                            refs[cohort].append(ref);scores[cohort].append(rr(guess,target))
                        for cohort in scores:
                            v=np.array(scores[cohort]);ref=np.array(refs[cohort]);delta=float((v-ref).mean());deltas.append(delta);top1loss.append(int((ref==1).sum()-(v==1).sum()))
                            results[mode+'_'+cohort]={'mrr25':float(v.mean()),'baseline_mrr25':float(ref.mean()),'delta':delta,'top1':float((v==1).mean())}
                    configurations.append({'variant':variant,'protect':k,'weight':w,'worst_domain_delta':min(deltas),'max_top1_loss':max(top1loss),'results':results})
            print('Completed variant',variant,flush=True)
        eligible=[c for c in configurations if c['worst_domain_delta']>0 and c['max_top1_loss']<=1]
        chosen=max(eligible,key=lambda c:(c['worst_domain_delta'],-c['weight'],c['protect'])) if eligible else None
        if chosen:
            features=prep['variants'][chosen['variant']];model=fit(features);booster,path=native(model,'selected_native');shutil.copyfile(path,a.out/'relative_ranker.txt')
            fixture=pl.read_parquet(a.ablation/'relative_training.parquet').head(1024);fixture.write_parquet(a.out/'parity_input.parquet')
            pred=model.transform(VectorAssembler(inputCols=features,outputCol='features').transform(spark.read.parquet(str(a.out/'parity_input.parquet'))))
            pred.select('row_id','prediction').coalesce(1).write.mode('overwrite').parquet(str(a.out/'spark_parity'))
            expected=pl.read_parquet(str(a.out/'spark_parity/*.parquet')).sort('row_id')['prediction'].to_numpy()
            observed=booster.predict(fixture.sort('row_id').select(features).to_numpy(),num_threads=2);parity=float(np.max(abs(expected-observed)));assert parity<1e-7
            save(a.out/'frozen_relative_selection.json',{'chosen':chosen,'features':features,'model_sha256':hashlib.file_digest((a.out/'relative_ranker.txt').open('rb'),'sha256').hexdigest(),
                'native_parity_max_error':parity,'new_locked_labels_read':False,'production_promoted':False})
        report={'status':'selected_domain_guarded_candidate' if chosen else 'no_variant_passed_cross_domain_gate','chosen':chosen,'configurations':configurations,
            'selection':'Maximize worst delta across both cohorts and both OOF/source-transfer evaluations; require positive worst delta and at most1 top1 loss. Exploratory only.',
            'cohorts':'460 consumed identities, NOT independent confirmation','pandas_imported':'pandas' in sys.modules,'new_locked_labels_read':False,
            'seconds':time.monotonic()-started,'production_promoted':False}
        save(a.out/'relative_training_report.json',report);print(json.dumps({'status':report['status'],'chosen':chosen,'seconds':report['seconds']},indent=2),flush=True)
    finally:
        spark.catalog.clearCache();spark.stop();gc.collect();pa.default_memory_pool().release_unused()

if __name__=='__main__':main()
