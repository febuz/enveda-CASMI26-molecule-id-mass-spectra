"""PySpark/SynapseML ring-family classification, calibration and scaffold test."""
from pathlib import Path
import argparse,gc,hashlib,importlib.util,json,shutil,sys,time
assert importlib.util.find_spec('pandas') is None
import numpy as np
import polars as pl
import pyarrow as pa
import lightgbm as lgb
from sklearn.metrics import roc_auc_score

def calibrated(p,t):
    z=np.log(np.maximum(p,1e-12))/t;z-=z.max(1,keepdims=True);q=np.exp(z);return q/q.sum(1,keepdims=True)
def metrics(y,p,k):
    pred=p.argmax(1);correct=pred==y;confidence=p.max(1);per={};f=[];rec=[];aucs=[];ece=0.
    for c in range(k):
        tp=int(((y==c)&(pred==c)).sum());n=int((y==c).sum());called=int((pred==c).sum());precision=tp/max(called,1);recall=tp/max(n,1)
        per[str(c)]={'support':n,'precision':precision,'recall':recall}
        if n:f.append(2*precision*recall/max(precision+recall,1e-12));rec.append(recall)
        if 0<n<len(y):aucs.append(float(roc_auc_score(y==c,p[:,c])))
    for low in np.linspace(0,1,6)[:-1]:
        m=(confidence>=low)&((confidence<low+.2) if low<.8 else (confidence<=1.))
        if m.any():ece+=float(m.mean())*abs(float(correct[m].mean()-confidence[m].mean()))
    return {'accuracy':float(correct.mean()),'top2_accuracy':float(np.any(np.argsort(-p,axis=1)[:,:2]==y[:,None],axis=1).mean()),
        'macro_f1_present_classes':float(np.mean(f)),'balanced_accuracy_present_classes':float(np.mean(rec)),
        'log_loss':float(-np.log(np.maximum(p[np.arange(len(y)),y],1e-12)).mean()),
        'brier_multiclass':float(((p-np.eye(k)[y])**2).sum(1).mean()),'ece_5bins':ece,'macro_ovr_auc_supported_classes':float(np.mean(aucs)) if aucs else None,
        'identities':len(y),'per_class':per}

def main():
    p=argparse.ArgumentParser();p.add_argument('--backend');p.add_argument('--ablation',type=Path);p.add_argument('--out',type=Path);a=p.parse_args();a.out.mkdir(exist_ok=True);start=time.monotonic()
    prep=json.loads((a.ablation/'ring_data_report.json').read_text());frame=pl.read_parquet(a.ablation/'ring_router_features.parquet');k=len(prep['families'])
    from pyspark.sql import SparkSession,functions as F
    from pyspark.ml.feature import VectorAssembler
    from synapse.ml.lightgbm import LightGBMClassifier
    spark=(SparkSession.builder.master('local[2]').appName('CASMI-ring-family-router').config('spark.ui.enabled','false').config('spark.driver.memory','3g')
        .config('spark.driver.bindAddress','127.0.0.1').config('spark.driver.host','127.0.0.1').config('spark.sql.shuffle.partitions','2')
        .config('spark.jars.packages','com.microsoft.azure:synapseml-lightgbm_2.12:1.1.3').config('spark.jars.repositories','https://mmlspark.blob.core.windows.net/maven').getOrCreate())
    spark.sparkContext.setLogLevel('WARN');sf=spark.read.parquet(str(a.ablation/'ring_router_features.parquet'));sf=sf.withColumn('label',F.col('label').cast('double'))
    training=sf.filter(F.col('role')=='train').repartition(1).sortWithinPartitions('row_id')
    development=frame.filter((pl.col('role')=='development')&(pl.col('variant')=='real')).sort('row_id')
    validation=frame.filter((pl.col('role')=='validation')&(pl.col('variant')=='real')).sort('row_id')
    noisy=frame.filter((pl.col('role')=='validation')&(pl.col('variant')=='noise_validation')).sort('metric_key')
    assert len(development)>20 and len(validation)>20
    variants={'metadata_shape':prep['metadata_features'],'spectral_histograms':prep['features']};results={};models={};dev_predictions={};test_predictions={};temperatures={}
    try:
        for name,features in variants.items():
            assert not set(features)&{'label','ring_family','metric_key','scaffold_group','source','normalized_smiles'}
            assembler=VectorAssembler(inputCols=features,outputCol='features')
            model=LightGBMClassifier(objective='multiclass',featuresCol='features',labelCol='label',weightCol='weight',numIterations=100,numLeaves=15,maxDepth=5,
                learningRate=.04,minDataInLeaf=30,numThreads=2,numTasks=1,lambdaL2=10.,baggingSeed=20261118,executionMode='bulk',
                passThroughArgs=f'num_class={k} deterministic=true force_row_wise=true').fit(assembler.transform(training))
            folder=a.out/(name+'_native');model.saveNativeModel(str(folder),overwrite=True);path=next(folder.glob('part-*'));booster=lgb.Booster(model_file=str(path));models[name]=(booster,path)
            fixture=frame.filter((pl.col('role')=='train')&(pl.col('variant')=='real')).head(64);fixture.write_parquet(a.out/'parity_input.parquet')
            scored=model.transform(assembler.transform(spark.read.parquet(str(a.out/'parity_input.parquet')).withColumn('label',F.col('label').cast('double'))))
            # Importing pyspark.ml.functions eagerly imports pandas in Spark3.5.
            # Preserve native VectorUDT through Parquet and decode it in Polars.
            parity_folder=a.out/(name+'_spark_parity');scored.select('row_id','probability').coalesce(1).write.mode('overwrite').parquet(str(parity_folder))
            vectors=pl.read_parquet(str(parity_folder/'*.parquet')).sort('row_id')['probability'].to_list();decoded=[]
            for v in vectors:
                if v['type']==1:decoded.append(np.asarray(v['values'],float))
                else:
                    dense=np.zeros(v['size']);dense[v['indices']]=v['values'];decoded.append(dense)
            expected=np.stack(decoded);observed=booster.predict(fixture.sort('row_id').select(features).to_numpy(),num_threads=2)
            parity=float(np.max(abs(expected-observed)));assert parity<1e-7,parity
            dev_raw=booster.predict(development.select(features).to_numpy(),num_threads=2);y=development['label'].to_numpy().astype(int)
            t=min([.7,1.,1.5,2.,3.],key=lambda t:metrics(y,calibrated(dev_raw,t),k)['log_loss']);temperatures[name]=t;dev_predictions[name]=calibrated(dev_raw,t)
            pv=calibrated(booster.predict(validation.select(features).to_numpy(),num_threads=2),t);test_predictions[name]=pv
            pn=calibrated(booster.predict(noisy.select(features).to_numpy(),num_threads=2),t)
            results[name]={'temperature_selected_on_development':t,'development':metrics(y,dev_predictions[name],k),
                'scaffold_validation':metrics(validation['label'].to_numpy().astype(int),pv,k),
                'noise_validation':metrics(noisy['label'].to_numpy().astype(int),pn,k),'native_jvm_parity_max_error':parity}
            print(json.dumps({'variant':name,'development_logloss':results[name]['development']['log_loss'],'seconds':time.monotonic()-start}),flush=True)
            del model;gc.collect()
        chosen=min(results,key=lambda n:results[n]['development']['log_loss']);booster,path=models[chosen];shutil.copyfile(path,a.out/'ring_router.txt')
        # This is a one-time classification validation, not an MRR model choice.
        y=validation['label'].to_numpy().astype(int);prior=np.bincount(frame.filter((pl.col('role')=='train')&(pl.col('variant')=='real'))['label'].to_numpy().astype(int),minlength=k).astype(float);prior/=prior.sum()
        base=np.tile(prior,(len(y),1));baseline=metrics(y,base,k);improvement=(test_predictions['spectral_histograms'].argmax(1)==y).astype(float)-(test_predictions['metadata_shape'].argmax(1)==y).astype(float)
        groups=validation['scaffold_group'].to_list();sums={}
        for g,d in zip(groups,improvement):sums.setdefault(g,[]).append(d)
        totals=np.array([sum(v) for v in sums.values()]);sizes=np.array([len(v) for v in sums.values()]);rng=np.random.default_rng(20261118);draw=rng.integers(0,len(totals),(4000,len(totals)));bs=totals[draw].sum(1)/sizes[draw].sum(1)
        frozen={'chosen':chosen,'families':prep['families'],'features':variants[chosen],'temperature':temperatures[chosen],'training_prior':prior.tolist(),
            'model_sha256':hashlib.file_digest((a.out/'ring_router.txt').open('rb'),'sha256').hexdigest(),'query_input':'Observed spectra/metadata only',
            'routing':'Soft probabilities; no hard candidate deletion. Low confidence/unsupported domains retain global model. Exact ranking weights and experts still need development MRR tests.',
            'ranking_gain_validated':False,'production_promoted':False,'positive_mode_pilot_only':True}
        (a.out/'frozen_ring_router.json').write_text(json.dumps(frozen,indent=2))
        report={'status':'completed_ring_family_classification_pilot','chosen_by_development':chosen,'variants':results,'class_prior_validation':baseline,
            'spectral_minus_metadata_validation_accuracy':float(improvement.mean()),'scaffold_cluster_bootstrap_ci95':np.quantile(bs,[.025,.975]).tolist(),
            'validation_scaffold_groups':len(totals),'parents':prep['parents'],'role_family_counts':prep['role_family_counts'],
            'identity_overlap':0,'scaffold_group_overlap':0,'query_structure_used_for_prediction':False,'old_locked_panels_opened':False,
            'new_strict256_outcomes_used':False,'ranking_mrr_measured':False,'production_promoted':False,'gpu_used':False,'colab_tested':False,
            'calibration_scope':'Scaffold-separated class-capped pilot; not the unknown competition class prevalence or universal confidence.',
            'pandas_imported':'pandas' in sys.modules,'seconds':time.monotonic()-start}
        (a.out/'ring_router_report.json').write_text(json.dumps(report,indent=2,allow_nan=False));print(json.dumps(report,indent=2),flush=True)
    finally:spark.catalog.clearCache();spark.stop();gc.collect();pa.default_memory_pool().release_unused()
if __name__=='__main__':main()
