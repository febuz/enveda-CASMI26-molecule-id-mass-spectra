"""Calibrated MS-only surrogates of quantum descriptors and ring-family controls."""
from pathlib import Path
import argparse,gc,hashlib,importlib.util,json,shutil,sys,time
assert importlib.util.find_spec('pandas') is None
import numpy as np
import polars as pl
import pyarrow as pa
import lightgbm as lgb
from train_ring_router import calibrated,metrics

def decode_vectors(path):
    rows=pl.read_parquet(str(path/'*.parquet')).sort('row_id')['probability'].to_list();out=[]
    for v in rows:
        if v['type']==1:out.append(np.asarray(v['values'],float))
        else:
            x=np.zeros(v['size']);x[v['indices']]=v['values'];out.append(x)
    return np.stack(out)

def main():
    p=argparse.ArgumentParser();p.add_argument('--backend');p.add_argument('--ablation',type=Path);p.add_argument('--out',type=Path);a=p.parse_args();a.out.mkdir(exist_ok=True);started=time.monotonic()
    root=a.ablation;embroot=next(root.rglob('physics_embeddings_report.json')).parent;qroot=next(root.rglob('quantum_labels_report.json')).parent
    emb=pl.read_parquet(embroot/'physics_training_embeddings.parquet');q=pl.read_parquet(qroot/'quantum_regime_labels.parquet');metadata=json.loads((embroot/'physics_embeddings_report.json').read_text());qreport=json.loads((qroot/'quantum_labels_report.json').read_text())
    targets=qreport['targets'];q=q.with_columns((2*pl.col('label_'+targets[0])+pl.col('label_'+targets[1])).alias('ion_regime'),pl.col('label_'+targets[2]).alias('raw_curvature'))
    joined=emb.join(q.select('metric_key',pl.col('role').alias('quantum_role'),'ion_regime','raw_curvature'),on='metric_key',how='inner',maintain_order='left')
    assert (joined['role']==joined['quantum_role']).all();joined=joined.drop('quantum_role')
    from pyspark.sql import SparkSession,functions as F
    from pyspark.ml.feature import VectorAssembler
    from synapse.ml.lightgbm import LightGBMClassifier
    spark=(SparkSession.builder.master('local[2]').appName('CASMI-ion-physics-classifiers').config('spark.ui.enabled','false').config('spark.driver.memory','3g')
        .config('spark.driver.bindAddress','127.0.0.1').config('spark.driver.host','127.0.0.1').config('spark.sql.shuffle.partitions','2')
        .config('spark.jars.packages','com.microsoft.azure:synapseml-lightgbm_2.12:1.1.3').config('spark.jars.repositories','https://mmlspark.blob.core.windows.net/maven').getOrCreate())
    spark.sparkContext.setLogLevel('WARN');results={};frozen={};all_models={};predictions=[]
    variants={k:metadata['feature_sets'][k] for k in ['histogram','dreams','hybrid']}
    try:
        for task,k,frame,target in [('ring_family',9,emb,'label'),('ion_regime',4,joined,'ion_regime'),('raw_curvature',2,joined,'raw_curvature')]:
            data=frame.with_columns(pl.col(target).cast(pl.Float64).alias('target_label'));path=a.out/(task+'_training.parquet');data.write_parquet(path)
            sf=spark.read.parquet(str(path));training=sf.filter(F.col('role')=='train').repartition(1).sortWithinPartitions('row_id')
            dev=data.filter((pl.col('role')=='development')&(pl.col('variant')=='real')).sort('row_id');val=data.filter((pl.col('role')=='validation')&(pl.col('variant')=='real')).sort('row_id')
            assert dev.height>=32 and val.height>=32;results[task]={};all_models[task]={};testprob={}
            for variant,features in variants.items():
                assert not set(features)&{'label','target_label','ion_regime','raw_curvature','metric_key','role','scaffold_group','source'}
                assembler=VectorAssembler(inputCols=features,outputCol='features')
                model=LightGBMClassifier(objective='multiclass',featuresCol='features',labelCol='target_label',weightCol='weight',numIterations=100,numLeaves=15,maxDepth=5,
                    learningRate=.04,minDataInLeaf=30,numThreads=2,numTasks=1,lambdaL2=10.,baggingSeed=20261118,executionMode='bulk',
                    passThroughArgs=f'num_class={k} deterministic=true force_row_wise=true').fit(assembler.transform(training))
                folder=a.out/(task+'_'+variant+'_native');model.saveNativeModel(str(folder),overwrite=True);native=next(folder.glob('part-*'));booster=lgb.Booster(model_file=str(native))
                fixture=data.filter((pl.col('role')=='train')&(pl.col('variant')=='real')).head(32);fpath=a.out/'parity_input.parquet';fixture.write_parquet(fpath)
                scored=model.transform(assembler.transform(spark.read.parquet(str(fpath))));paritydir=a.out/(task+'_'+variant+'_parity')
                scored.select('row_id','probability').coalesce(1).write.mode('overwrite').parquet(str(paritydir))
                expected=decode_vectors(paritydir);actual=booster.predict(fixture.sort('row_id').select(features).to_numpy(),num_threads=2)
                error=float(abs(expected-actual).max());assert error<1e-7
                dp=booster.predict(dev.select(features).to_numpy(),num_threads=2);dy=dev['target_label'].to_numpy().astype(int)
                temperature=min([.7,1.,1.5,2.,3.],key=lambda t:metrics(dy,calibrated(dp,t),k)['log_loss'])
                vp=calibrated(booster.predict(val.select(features).to_numpy(),num_threads=2),temperature);testprob[variant]=vp
                results[task][variant]={'development':metrics(dy,calibrated(dp,temperature),k),'reused_scaffold_validation':metrics(val['target_label'].to_numpy().astype(int),vp,k),
                    'temperature':temperature,'native_jvm_max_error':error,'validation_scope':'Reused molecular scaffold panel; quantum descriptor classes newly calculated; not untouched identification confirmation'}
                all_models[task][variant]=(booster,native,features,temperature)
                print(json.dumps({'task':task,'variant':variant,'dev_logloss':results[task][variant]['development']['log_loss'],'seconds':time.monotonic()-started}),flush=True)
                del model;gc.collect()
            chosen=min(variants,key=lambda v:results[task][v]['development']['log_loss']);booster,native,features,temp=all_models[task][chosen];destination=a.out/(task+'.txt');shutil.copyfile(native,destination)
            selected=results[task][chosen]['reused_scaffold_validation'];control=results[task]['histogram']['reused_scaffold_validation']
            frozen[task]={'variant':chosen,'features':features,'temperature':temp,'classes':k,'model_file':destination.name,'model_sha256':hashlib.file_digest(destination.open('rb'),'sha256').hexdigest(),
                'selected_validation':selected,'histogram_control_validation':control}
            for i,mid in enumerate(val['metric_key']):predictions.append({'task':task,'metric_key':mid,'scaffold_group':val['scaffold_group'][i],
                'selected_correct':int(testprob[chosen][i].argmax()==int(val['target_label'][i])),'histogram_correct':int(testprob['histogram'][i].argmax()==int(val['target_label'][i]))})
        query=pl.read_parquet(embroot/'development_query_embeddings.parquet');probabilities={}
        for task in ['ion_regime','ring_family']:
            spec=frozen[task];model=lgb.Booster(model_file=str(a.out/spec['model_file']));raw=calibrated(model.predict(query.select(spec['features']).to_numpy(),num_threads=2),spec['temperature'])
            probabilities[task]=raw
        routing=[]
        for g in query.with_row_index('prediction_row').partition_by('molecule_id',maintain_order=True):
            idx=g['prediction_row'].to_numpy();physical=probabilities['ion_regime'][idx].mean(0);ring=probabilities['ring_family'][idx].mean(0)
            ring4=np.array([ring[0],ring[5:8].sum(),ring[[2,3,4]].sum(),ring[[1,8]].sum()]);assert abs(physical.sum()-1)<1e-6 and abs(ring4.sum()-1)<1e-6
            routing.append({'molecule_id':g['molecule_id'][0],'cohort':g['cohort'][0],'supported':True,**{f'physics_{i}':float(v) for i,v in enumerate(physical)},**{f'ring_{i}':float(v) for i,v in enumerate(ring4)}})
        pl.DataFrame(routing).write_parquet(a.out/'routing_probabilities.parquet',compression='zstd');pl.DataFrame(predictions).write_csv(a.out/'classifier_validation_per_identity.csv')
        config={'models':frozen,'quantum_thresholds':qreport['thresholds_from_training_only'],'quantum_regime':'2*high_positive_participation + high_protonation_bond_order_response',
            'query_inputs':'Measured MS and metadata only; quantum calculation is offline supervision, no unknown query structure used','new_confirmation_labels_used':False,'production_promoted':False}
        (a.out/'frozen_physics_classifiers.json').write_text(json.dumps(config,indent=2))
        report={'status':'completed_physics_preclassification','models':frozen,'all_variants':results,'quantum_coverage':qreport['roles'],
            'available_development_query_probabilities':len(routing),'new_identification_confirmation_performed':False,'ranking_gain_measured':False,
            'physical_label_scope':'Approximate GFN2 descriptor classes at classical geometries; not lab-proven fragmentation mechanisms',
            'foundation_overlap':'Unknown; no fresh-generalization or medal claim from this reused scaffold validation','pandas_imported':'pandas' in sys.modules,
            'seconds':time.monotonic()-started,'colab_tested':False,'production_promoted':False}
        (a.out/'physics_classifiers_report.json').write_text(json.dumps(report,indent=2,allow_nan=False));print(json.dumps({'status':report['status'],'selected':{k:v['variant'] for k,v in frozen.items()},'seconds':report['seconds']}),flush=True)
    finally:spark.catalog.clearCache();spark.stop();gc.collect();pa.default_memory_pool().release_unused()
if __name__=='__main__':main()
