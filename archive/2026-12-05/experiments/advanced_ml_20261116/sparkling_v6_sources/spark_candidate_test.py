"""Real CASMI candidate tests via Polars/Arrow/Parquet/Spark. No pandas path."""
from pathlib import Path
import argparse, gc, hashlib, importlib.abc, json, os, resource, sys, time, traceback

import importlib.util
PANDAS_IMPORT_ATTEMPTS=[]
assert importlib.util.find_spec('pandas') is None, 'Use the isolated no-pandas runtime'

import numpy as np
import polars as pl
import pyarrow as pa
import lightgbm as lgb

SEED=20261115
MODEL_SHA='e82e37753b61d1fc5a9ac1da665a25eac44fb7a97449e93ec30d9f0659a3c5ff'

def digest(path):return hashlib.file_digest(Path(path).open('rb'),'sha256').hexdigest()
def dump(path,obj):Path(path).write_text(json.dumps(obj,indent=2,allow_nan=False,default=str))
def release():gc.collect();pa.default_memory_pool().release_unused()
def rrf(s):
    order=np.argsort(-np.asarray(s),kind='stable');ranks=np.empty(len(order));ranks[order]=np.arange(1,len(order)+1)
    return 1/(10+ranks)
def metric(groups,scores):
    values=[]
    for g in groups:
        y=g['label'].to_numpy();s=np.asarray(scores[g['row_id'].to_numpy()])
        hit=np.flatnonzero(y[np.argsort(-s,kind='stable')[:25]])
        values.append(float(1/(hit[0]+1)) if len(hit) else 0.)
    v=np.asarray(values)
    return {'mrr25':float(v.mean()),'top1':float((v==1).mean()),'top5':float((v>=.2).mean()),
            'top25':float((v>=.04).mean()),'molecules':len(v)},v

def native_fit(frame,features):
    groups=frame.sort('molecule_id','row_id').partition_by('molecule_id',maintain_order=True)
    x=np.concatenate([g.select(features).to_numpy().astype(np.float32) for g in groups])
    y=np.concatenate([g['label'].to_numpy() for g in groups])
    model=lgb.train({'objective':'lambdarank','num_leaves':15,'max_depth':5,'learning_rate':.035,
                     'min_data_in_leaf':40,'feature_fraction':.9,'num_threads':2,'seed':SEED,'verbosity':-1},
                    lgb.Dataset(x,label=y,group=[g.height for g in groups],feature_name=features),num_boost_round=120)
    del groups,x,y;release();return model

def blend(frame,base,candidate,weight):
    out=np.zeros(len(base),float)
    for g in frame.partition_by('molecule_id',maintain_order=True):
        ids=g['row_id'].to_numpy();out[ids]=(1-weight)*rrf(base[ids])+weight*rrf(candidate[ids])
    return out

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--backend',choices=['synapse','sparkling'],required=True)
    parser.add_argument('--ablation',type=Path,required=True);parser.add_argument('--out',type=Path,required=True)
    a=parser.parse_args();a.out.mkdir(parents=True,exist_ok=True);started=time.monotonic();spark=None;hc=None
    report={'backend':a.backend,'status':'running','gpu_used':False,'azure_cluster_provisioned':False,
            'data_path':'Polars -> Arrow roundtrip -> Parquet -> Spark native -> engine; predictions -> Parquet/CSV -> Polars',
            'test_scope':'real candidate features; grouped development selection; reused 120-identity audit, not a new holdout or official score'}
    dump(a.out/'progress.json',report)
    try:
        selection=json.loads((a.ablation/'frozen_selection.json').read_text());features=selection['features']
        model_path=a.ablation/'experimental_ranker.txt';assert digest(model_path)==MODEL_SHA
        data=(pl.scan_parquet(a.ablation/'pairs.parquet').collect(engine='streaming')
              .with_row_index('row_id').with_columns(pl.col('row_id').cast(pl.Int64),
                  *[pl.col(c).cast(pl.Float32).cast(pl.Float64) for c in features]))
        identities=data.filter(pl.col('split')=='dev')['truth_key'].unique().to_list()
        folds={key:int(hashlib.sha256(key.encode()).hexdigest()[8:16],16)%3 for key in identities}
        data=data.with_columns(pl.col('truth_key').replace_strict(folds,default=-1).cast(pl.Int32).alias('fold_id'))
        query_ids={key:i for i,key in enumerate(sorted(data['molecule_id'].unique().to_list()))}
        data=data.with_columns(pl.col('molecule_id').replace_strict(query_ids).cast(pl.Int32).alias('query_group_id'))
        assert data.filter(pl.col('split')=='dev')['molecule_id'].n_unique()==156
        assert data.filter(pl.col('split')=='audit')['molecule_id'].n_unique()==120
        dev_keys=set(identities);assert not dev_keys & set(data.filter(pl.col('split')=='audit')['truth_key'].unique())
        arrow=data.to_arrow();roundtrip=pl.from_arrow(arrow);assert roundtrip.equals(data)
        del arrow,roundtrip;release()
        bridge=a.out/'feature_bridge.parquet';data.write_parquet(bridge,row_group_size=4096,compression='zstd')
        report.update(candidate_rows=data.height,features=features,polars_arrow_roundtrip=True,
                      input_pairs_sha256=digest(a.ablation/'pairs.parquet'))
        dump(a.out/'progress.json',report);print('Feature bridge ready:',data.height,'candidate rows',flush=True)
        from pyspark.sql import SparkSession,functions as F
        builder=(SparkSession.builder.master('local[2]').appName('CASMI26-'+a.backend)
                 .config('spark.ui.enabled','false').config('spark.driver.memory','3g')
                 .config('spark.sql.shuffle.partitions','2').config('spark.default.parallelism','2')
                 .config('spark.driver.bindAddress','127.0.0.1').config('spark.driver.host','127.0.0.1')
                 .config('spark.dynamicAllocation.enabled','false').config('spark.sql.execution.arrow.pyspark.enabled','false'))
        if a.backend=='synapse':
            builder=(builder.config('spark.jars.packages','com.microsoft.azure:synapseml-lightgbm_2.12:1.1.3')
                     .config('spark.jars.repositories','https://mmlspark.blob.core.windows.net/maven'))
        else:
            builder=builder.config('spark.jars.packages','ai.h2o:sparkling-water-package_2.12:3.46.0.6-1-3.5')
        spark=builder.getOrCreate();spark.sparkContext.setLogLevel('WARN')
        sf=spark.read.parquet(str(bridge));assert sf.count()==data.height
        report.update(spark_version=spark.version,java_version=spark._jvm.java.lang.System.getProperty('java.version'))
        dev=data.filter(pl.col('split')=='dev');audit=data.filter(pl.col('split')=='audit')
        n=data.height;baseline_oof_raw=np.zeros(n,float);candidate_oof=np.full(n,np.nan)
        for f in range(3):
            train=dev.filter(pl.col('fold_id')!=f);valid=dev.filter(pl.col('fold_id')==f)
            model=native_fit(train,features)
            baseline_oof_raw[valid['row_id'].to_numpy()]=model.predict(valid.select(features).to_numpy().astype(np.float32),num_threads=2)
            del model,train,valid;release()
        baseline_oof=np.zeros(n,float)
        for g in dev.partition_by('molecule_id',maintain_order=True):
            ids=g['row_id'].to_numpy();baseline_oof[ids]=.25*rrf(g['analog'].to_numpy())+.75*rrf(baseline_oof_raw[ids])
        candidate_all=np.full(n,np.nan);training_start=time.monotonic()
        if a.backend=='synapse':
            from pyspark.ml.feature import VectorAssembler
            from synapse.ml.lightgbm import LightGBMRanker
            def fit(train):
                group_check=train.groupBy('query_group_id').count().agg(F.count('*').alias('groups'),F.max('count').alias('max_candidates')).first()
                assert group_check.groups>1 and group_check.max_candidates<10000, 'Ranking queries collapsed or an actual oversized group exists'
                print('Synapse query groups:',group_check.asDict(),flush=True)
                assembled=VectorAssembler(inputCols=features,outputCol='features').transform(train.repartition(1).sortWithinPartitions('query_group_id','row_id'))
                result=LightGBMRanker(objective='lambdarank',featuresCol='features',labelCol='label',groupCol='query_group_id',
                    numIterations=120,numLeaves=15,maxDepth=5,learningRate=.035,minDataInLeaf=40,numThreads=2,
                    numTasks=1,baggingSeed=SEED,featureFraction=.9,executionMode='bulk',repartitionByGroupingColumn=False).fit(assembled)
                del assembled;release();return result
            def score(model,frame,name):
                assembled=VectorAssembler(inputCols=features,outputCol='features').transform(frame)
                prediction=model.transform(assembled).select('row_id',F.col('prediction').alias('candidate_score'))
                target=a.out/name;prediction.coalesce(1).write.mode('overwrite').parquet(str(target))
                values=pl.read_parquet(str(target/'*.parquet')).sort('row_id')
                del assembled,prediction;spark.catalog.clearCache();release();return values
            for f in range(3):
                model=fit(sf.filter((F.col('split')=='dev')&(F.col('fold_id')!=f)))
                values=score(model,sf.filter((F.col('split')=='dev')&(F.col('fold_id')==f)),'synapse_oof_'+str(f))
                candidate_oof[values['row_id'].to_numpy()]=values['candidate_score'].to_numpy()
                del model,values;release();print('Synapse grouped OOF fold complete:',f,flush=True)
            model=fit(sf.filter(F.col('split')=='dev'));values=score(model,sf,'synapse_all_scores')
            candidate_all[values['row_id'].to_numpy()]=values['candidate_score'].to_numpy()
            model.saveNativeModel(str(a.out/'synapse_native_model'),overwrite=True)
            report['export']='synapse_native_model';report['native_inference_parity']='not yet evaluated'
            del model,values;release()
        else:
            from pysparkling import H2OContext
            import h2o
            from h2o.automl import H2OAutoML
            hc=H2OContext.getOrCreate()
            train_h2o=hc.asH2OFrame(sf.filter(F.col('split')=='dev').select(*features,'row_id','fold_id','label'))
            train_h2o['label']=train_h2o['label'].asfactor()
            report['spark_h2o_bridge_verified']=int(train_h2o.nrows)==dev.height
            assert report['spark_h2o_bridge_verified']
            aml=H2OAutoML(max_models=4,max_runtime_secs=240,seed=SEED,sort_metric='AUC',nfolds=3,
                          include_algos=['GLM','GBM','DRF','XGBoost'],keep_cross_validation_predictions=True,
                          keep_cross_validation_models=False,verbosity='info')
            aml.train(x=features,y='label',training_frame=train_h2o,fold_column='fold_id')
            cv=aml.leader.cross_validation_holdout_predictions();assert cv is not None
            cv_export=train_h2o['row_id'].cbind(cv['p1'])
            h2o.export_file(cv_export,str(a.out/'h2o_oof.csv'),force=True)
            values=pl.read_csv(a.out/'h2o_oof.csv').with_columns(pl.col('row_id').cast(pl.Int64))
            candidate_oof[values['row_id'].to_numpy()]=values['p1'].to_numpy()
            scoring=hc.asH2OFrame(sf.select(*features,'row_id'));predictions=aml.leader.predict(scoring)
            scores=scoring['row_id'].cbind(predictions['p1']);h2o.export_file(scores,str(a.out/'h2o_scores.csv'),force=True)
            values=pl.read_csv(a.out/'h2o_scores.csv').with_columns(pl.col('row_id').cast(pl.Int64))
            candidate_all[values['row_id'].to_numpy()]=values['p1'].to_numpy()
            mojo=aml.leader.download_mojo(path=str(a.out),get_genmodel_jar=False)
            report.update(leader=aml.leader.model_id,mojo=Path(mojo).name,h2o_version=h2o.__version__,
                          automl_selection='identity-fold CV AUC; ensemble weight selected by development OOF MRR',
                          gpu_tested=False)
            h2o.export_file(aml.leaderboard,str(a.out/'automl_leaderboard.csv'),force=True)
            h2o.remove_all();del aml,train_h2o,scoring,predictions,cv,cv_export,scores,values;release()
        report['training_seconds']=time.monotonic()-training_start
        assert np.isfinite(candidate_oof[dev['row_id'].to_numpy()]).all() and np.isfinite(candidate_all).all()
        dev_groups=dev.sort('molecule_id','row_id').partition_by('molecule_id',maintain_order=True)
        grid=[]
        for w in [0.,.125,.25,.5]:
            scores=blend(dev,baseline_oof,candidate_oof,w);m,_=metric(dev_groups,scores);grid.append({'weight':w,**m})
        chosen=max(grid,key=lambda r:(r['mrr25'],-r['weight']))
        frozen={'backend':a.backend,'selected':chosen,'grid':grid,'selected_only_on':'156 identity-grouped development OOF',
                'features':features,'audit_used_for_selection':False,'production_promoted':False}
        dump(a.out/'frozen_selection.json',frozen)
        print('Selection frozen:',chosen,flush=True)
        baseline_model=lgb.Booster(model_file=str(model_path))
        raw=baseline_model.predict(data.select(features).to_numpy().astype(np.float32),num_threads=2)
        baseline=np.zeros(n,float)
        for g in data.partition_by('molecule_id',maintain_order=True):
            ids=g['row_id'].to_numpy();baseline[ids]=.25*rrf(g['analog'].to_numpy())+.75*rrf(raw[ids])
        fused=blend(audit,baseline,candidate_all,chosen['weight'])
        groups=audit.sort('molecule_id','row_id').partition_by('molecule_id',maintain_order=True)
        baseline_metrics,b=metric(groups,baseline);candidate_metrics,c=metric(groups,candidate_all);fused_metrics,v=metric(groups,fused)
        from sklearn.metrics import roc_auc_score,average_precision_score
        ids=audit['row_id'].to_numpy();auc=float(roc_auc_score(audit['label'].to_numpy(),candidate_all[ids]))
        ap=float(average_precision_score(audit['label'].to_numpy(),candidate_all[ids]))
        delta=v-b;rng=np.random.default_rng(20261116)
        interval=np.quantile(delta[rng.integers(len(delta),size=(2000,len(delta)))].mean(1),[.025,.975]).tolist()
        pl.DataFrame({'molecule_id':[g['molecule_id'][0] for g in groups],'baseline_rr':b,'candidate_rr':c,'fused_rr':v}).write_csv(a.out/'audit_per_molecule.csv')
        report.update(status='passed',metrics={'frozen_baseline':baseline_metrics,'new_model':candidate_metrics,'selected_fusion':fused_metrics},
                      candidate_pair_auc=auc,candidate_pair_average_precision=ap,absolute_mrr_delta=float(delta.mean()),paired_bootstrap_delta95=interval,
                      selected_weight=chosen['weight'],development_grid=grid,production_promoted=False,
                      pandas_imported='pandas' in sys.modules,blocked_optional_pandas_imports=len(PANDAS_IMPORT_ATTEMPTS),
                      seconds=time.monotonic()-started,python_peak_rss_bytes=int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)*1024)
        assert not report['pandas_imported']
    except Exception as error:
        report.update(status='failed',error_type=type(error).__name__,error=str(error)[-3000:],traceback=traceback.format_exc()[-7000:])
        raise
    finally:
        if spark is not None:
            try:spark.catalog.clearCache()
            except Exception:pass
        if hc is not None:
            try:hc.stop(stopSparkContext=False)
            except Exception:pass
        if spark is not None:
            try:spark.stop()
            except Exception:pass
        release();report['arrow_bytes_at_exit']=pa.total_allocated_bytes()
        report['cleanup']='Spark cache clear and stop requested; caller also terminates the isolated worker process group.'
        dump(a.out/'backend_report.json',report)
    print(json.dumps(report,indent=2),flush=True)

if __name__=='__main__':main()
