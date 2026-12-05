"""Small actual SynapseML/Sparkling tests using synthetic contract data, no pandas."""
from pathlib import Path
import argparse,gc,importlib.util,json,sys,time
assert importlib.util.find_spec('pandas') is None
import numpy as np
import polars as pl
import pyarrow as pa
def main():
    p=argparse.ArgumentParser();p.add_argument('--backend',required=True);p.add_argument('--ablation');p.add_argument('--out',required=True,type=Path)
    a=p.parse_args();a.out.mkdir(exist_ok=True);spark=None;hc=None;started=time.monotonic()
    checks={};report={'status':'failed','backend':a.backend,'data_origin':'synthetic contract fixture','identification_accuracy_measured':False,'gpu_used':False}
    try:
        frame=pl.DataFrame({'row_id':np.arange(200),'query':np.arange(200)//5,'label':(np.arange(200)%5==0).astype(float),
            'f1':(np.arange(200)%5).astype(float),'f2':np.sin(np.arange(200)).astype(float),'fold_id':(np.arange(200)//5)%2})
        frame=frame.with_columns(pl.col('query').cast(pl.Int32),pl.col('fold_id').cast(pl.Int32),pl.col('row_id').cast(pl.Int64))
        arrow=frame.to_arrow();assert pl.from_arrow(arrow).equals(frame);del arrow
        bridge=a.out/'tiny_bridge.parquet';frame.write_parquet(bridge)
        from pyspark.sql import SparkSession,functions as F
        builder=(SparkSession.builder.master('local[2]').appName('CASMI26-module-'+a.backend)
            .config('spark.ui.enabled','false').config('spark.driver.memory','3g')
            .config('spark.driver.bindAddress','127.0.0.1').config('spark.driver.host','127.0.0.1')
            .config('spark.sql.shuffle.partitions','2'))
        artifact='com.microsoft.azure:synapseml-lightgbm_2.12:1.1.3' if a.backend=='synapse' else 'ai.h2o:sparkling-water-package_2.12:3.46.0.6-1-3.5'
        spark=builder.config('spark.jars.packages',artifact).getOrCreate();spark.sparkContext.setLogLevel('WARN')
        sf=spark.read.parquet(str(bridge));assert sf.count()==frame.height;checks['polars_arrow_parquet_spark']=True
        if a.backend=='synapse':
            from pyspark.ml.feature import VectorAssembler
            from synapse.ml.lightgbm import LightGBMRanker
            import lightgbm as lgb
            assembled=VectorAssembler(inputCols=['f1','f2'],outputCol='features').transform(sf.repartition(1).sortWithinPartitions('query','row_id'))
            model=LightGBMRanker(groupCol='query',labelCol='label',numIterations=8,minDataInLeaf=2,numThreads=2,numTasks=1,
                executionMode='bulk',repartitionByGroupingColumn=False).fit(assembled)
            destination=a.out/'scores';model.transform(assembled).select('row_id','prediction').write.parquet(str(destination))
            values=pl.read_parquet(str(destination/'*.parquet')).sort('row_id');assert values.height==frame.height
            model.saveNativeModel(str(a.out/'native_model'),overwrite=True)
            native=lgb.Booster(model_file=str(next((a.out/'native_model').glob('part-*'))))
            expected=native.predict(frame.select('f1','f2').to_numpy(),num_threads=2)
            error=float(np.abs(expected-values['prediction'].to_numpy()).max());assert error<1e-7
            checks.update(actual_grouped_ranker_fit=True,native_export_prediction_parity=True);report['max_abs_export_error']=error
        else:
            from pysparkling import H2OContext
            import h2o
            from h2o.automl import H2OAutoML
            hc=H2OContext.getOrCreate();hf=hc.asH2OFrame(sf);hf['label']=hf['label'].asfactor()
            aml=H2OAutoML(max_models=2,max_runtime_secs=60,nfolds=2,seed=20261116,include_algos=['GLM','GBM'])
            aml.train(x=['f1','f2'],y='label',training_frame=hf,fold_column='fold_id')
            before=aml.leader.predict(hf);mojo=aml.leader.download_mojo(path=str(a.out),get_genmodel_jar=False)
            restored=h2o.import_mojo(mojo);after=restored.predict(hf)
            h2o.export_file(before['p1'].cbind(after['p1']),str(a.out/'mojo_parity.csv'),force=True)
            values=pl.read_csv(a.out/'mojo_parity.csv');error=float(np.abs(values[:,0].to_numpy()-values[:,1].to_numpy()).max());assert error<2e-6
            checks.update(actual_spark_h2o_bridge=True,actual_automl_fit=True,mojo_prediction_parity=True);report['max_abs_export_error']=error
            h2o.remove_all()
        report.update(status='passed_elementary_checks',checks=checks,pandas_imported='pandas' in sys.modules,seconds=time.monotonic()-started)
        assert not report['pandas_imported']
    finally:
        if hc is not None:
            try:hc.stop(stopSparkContext=False)
            except Exception:pass
        if spark is not None:
            try:spark.catalog.clearCache();spark.stop()
            except Exception:pass
        gc.collect();pa.default_memory_pool().release_unused();report['arrow_bytes_at_exit']=pa.total_allocated_bytes()
        (a.out/'module_report.json').write_text(json.dumps(report,indent=2))
    print(json.dumps(report,indent=2))
if __name__=='__main__':main()
