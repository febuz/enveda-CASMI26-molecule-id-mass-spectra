"""Bounded real-feature backend tests, reused DEV only. Never promote from this test."""
from pathlib import Path
import argparse, gc, hashlib, importlib.util, json, sys, time, traceback
assert importlib.util.find_spec('pandas') is None
import numpy as np
import polars as pl
import pyarrow as pa
import lightgbm as lgb
from analyze_v3 import with_gid
from analyze_v4 import load
from theory_ranker_dev import add_fp
SEED=20261123


def ordered_keys(frame,n):
    return sorted(frame['key'].unique(),key=lambda x:hashlib.sha256(('framework23'+x).encode()).digest())[:n]


def metrics(frame,raw,pop):
    # Common fixed scoring: per-query z(raw) + .15 documentation prior.
    f=frame.with_columns(pl.Series('_raw',raw),pl.Series('_pop',pop))
    f=f.with_columns(_score=(pl.col('_raw')-pl.col('_raw').mean().over('gid'))/
                    (pl.col('_raw').std(ddof=0).over('gid')+1e-9)+.15*pl.col('_pop'))
    results=[]
    for g in f.partition_by('gid',maintain_order=True):
        score=g['_score'].to_numpy();y=g['label'].to_numpy().astype(float)
        order=np.argsort(-score,kind='stable');hit=np.flatnonzero(y[order[:25]]>0)
        rank=1/(int(hit[0])+1) if len(hit) else 0.
        ex=np.exp(np.clip(score-score.max(),-60,0));p=ex/ex.sum()
        results.append({'key':g['key'][0],'cls':g['cls'][0],'cond':g['cond'][0],
                        'rr':rank,'top1':float(rank==1.),'covered':bool(y.sum()),
                        'binary_mse':float(np.mean((p-y)**2))})
    table=pl.DataFrame(results);cells={}
    for (cls,cond),g in table.group_by('cls','cond'):
        cells[cls+'|'+cond]={'queries':g.height,'identities':g['key'].n_unique(),
                             'mrr25':g['rr'].mean(),'top1':g['top1'].mean(),
                             'candidate_recall':g['covered'].mean(),
                             'candidate_binary_rmse':float(np.sqrt(g['binary_mse'].mean()))}
    return table,cells


def paired(table,reference):
    merged=table.join(reference.select('key','cls','cond','rr'),on=['key','cls','cond'],suffix='_base')
    out={};rng=np.random.default_rng(SEED)
    for (cond,),g in merged.group_by('cond'):
        # Cluster repeated class panels by canonical identity.
        x=g.with_columns(delta=pl.col('rr')-pl.col('rr_base')).group_by('key').agg(pl.col('delta').mean())['delta'].to_numpy()
        boot=x[rng.integers(len(x),size=(1000,len(x)))].mean(1)
        out[cond]={'identities':len(x),'mean_delta':float(x.mean()),'ci95':np.quantile(boot,[.025,.975]).tolist()}
    return out


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--backend',choices=['spark','synapse','sparkling'],required=True)
    for n in ['eval','train','fp','rankers','pop','out']:ap.add_argument('--'+n,type=Path,required=True)
    a=ap.parse_args();a.out.mkdir(parents=True,exist_ok=True);started=time.monotonic();spark=None;hc=None
    report={'status':'running','backend':a.backend,'gpu_used':False,'colab_tested':False,'production_promoted':False,
            'scope':'Reused NP DEV diagnostic only. Encoder/metadata upstream exposure not re-audited. No competition labels, HOLDOUT or CONFIRM.',
            'rmse_definition':'sqrt(mean over query groups of mean candidate (softmax(final_score)-binary_correct_label)^2); not fingerprint RMSE; not calibrated probability proof',
            'candidate_pools':'Full evaluation candidate panels; training capped deterministically per query only',
            'hardware':'CPU local[2]; native in-memory scoring and Spark bridge timings reported separately, not equal-cost backend speed proof'}
    def save():
        report.update(seconds=time.monotonic()-started,pandas_imported='pandas' in sys.modules)
        (a.out/'backend_report.json').write_text(json.dumps(report,indent=2,default=str))
    save()
    try:
        tr=add_fp(with_gid(load(a.train,['TRAIN'])),a.fp,'train')
        ev=add_fp(with_gid(load(a.eval,['DEV'])),a.fp,'eval').filter(pl.col('subset')=='NP')
        rdir=next(p.parent for p in a.rankers.rglob('features.json') if p.parent.name=='Rplusfp')
        feats=json.loads((rdir/'features.json').read_text())
        assert not set(tr['key'].unique())&set(ev['key'].unique()),'TRAIN/DEV identity overlap'
        trainkeys=ordered_keys(tr,240);evkeys=ordered_keys(ev,60)
        calkeys=set(trainkeys[-40:]);fitkeys=set(trainkeys[:-40])
        tr=tr.filter(pl.col('key').is_in(trainkeys)&pl.col('label').any().over('gid'))
        tr=tr.with_columns(_cap=pl.col('cand_key').rank('ordinal').over('gid'))
        tr=tr.filter(pl.col('label')|(pl.col('_cap')<=255)).drop('_cap')
        ev=ev.filter(pl.col('key').is_in(evkeys))
        assert calkeys and fitkeys and not calkeys&fitkeys
        # Shared, explicit nonfinite repair for all tested backends.
        clean=[pl.when(pl.col(c).cast(pl.Float64).is_finite()).then(pl.col(c).cast(pl.Float64)).otherwise(0.).alias(c) for c in feats]
        tr=tr.with_columns(clean).with_row_index('rid').with_columns(pl.col('rid').cast(pl.Int64))
        ev=ev.with_columns(clean).with_row_index('rid').with_columns(pl.col('rid').cast(pl.Int64))
        gids={g:i for i,g in enumerate(sorted(set(tr['gid'])|set(ev['gid'])))}
        for name,f in [('tr',tr),('ev',ev)]:
            value=f.with_columns(pl.col('gid').replace_strict(gids).cast(pl.Int32).alias('group_id'),
                                  pl.col('label').cast(pl.Float64),
                                  (1/pl.len().over('gid')).cast(pl.Float64).alias('query_weight'))
            if name=='tr':tr=value
            else:ev=value
        fit=tr.filter(pl.col('key').is_in(fitkeys)).sort('group_id','rid')
        cal=tr.filter(pl.col('key').is_in(calkeys))
        assert fit.height and cal.height and ev.height
        popframe=pl.read_csv(a.pop,columns=['inchikey14','pop']).drop_nulls().group_by('inchikey14').agg(pl.col('pop').max())
        pops=dict(popframe.iter_rows());pop=np.asarray([pops.get(k,0.) for k in ev['cand_key']])
        X=ev.select(feats).to_numpy().astype(np.float32)
        reference=[lgb.Booster(model_file=str(p)) for p in sorted(rdir.glob('classmixed_ranker_seed*.txt'))];assert len(reference)==3
        cpu_times=[]
        for _ in range(6):
            t=time.monotonic();base=np.mean([m.predict(X,num_threads=2) for m in reference],axis=0);cpu_times.append(time.monotonic()-t)
        base_table,base_cells=metrics(ev,base,pop)
        report.update(train_identities=len(fitkeys),calibration_identities=len(calkeys),eval_identities=len(evkeys),
                      fit_rows=fit.height,eval_rows=ev.height,feature_count=len(feats),features=feats,
                      baseline=base_cells,native_reference_seconds_warm=cpu_times[1:],
                      frozen_model_hashes=[hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(rdir.glob('classmixed_ranker_seed*.txt'))])
        for name,frame in [('fit',fit),('cal',cal),('eval',ev)]:
            cols=feats+['rid','group_id','label','query_weight']
            frame.select(cols).write_parquet(a.out/(name+'.parquet'))
        save();print(json.dumps({'stage':'prepared','backend':a.backend,'fit_rows':fit.height,'eval_rows':ev.height}),flush=True)
        from pyspark.sql import SparkSession,functions as F
        from pyspark.ml.feature import VectorAssembler
        builder=(SparkSession.builder.master('local[2]').appName('CASMI26-backend-'+a.backend)
                 .config('spark.ui.enabled','false').config('spark.driver.memory','3g')
                 .config('spark.driver.host','127.0.0.1').config('spark.driver.bindAddress','127.0.0.1')
                 .config('spark.sql.shuffle.partitions','2').config('spark.default.parallelism','2'))
        if a.backend=='synapse':
            builder=builder.config('spark.jars.packages','com.microsoft.azure:synapseml-lightgbm_2.12:1.1.3').config('spark.jars.repositories','https://mmlspark.blob.core.windows.net/maven')
        elif a.backend=='sparkling':
            builder=builder.config('spark.jars.packages','ai.h2o:sparkling-water-package_2.12:3.46.0.6-1-3.5')
        t=time.monotonic();spark=builder.getOrCreate();spark.sparkContext.setLogLevel('WARN')
        report['spark_start_seconds']=time.monotonic()-t
        sf=spark.read.parquet(str(a.out/'fit.parquet'));se=spark.read.parquet(str(a.out/'eval.parquet'))
        assembler=VectorAssembler(inputCols=feats,outputCol='features')
        train=assembler.transform(sf.repartition(1).sortWithinPartitions('group_id','rid'))
        query=assembler.transform(se)
        t=time.monotonic();warm=[]
        if a.backend in ['spark','synapse']:
            if a.backend=='spark':
                from pyspark.ml.classification import GBTClassifier
                estimator=GBTClassifier(featuresCol='features',labelCol='label',weightCol='query_weight',
                                        maxIter=50,maxDepth=4,maxBins=63,seed=SEED)
            else:
                from synapse.ml.lightgbm import LightGBMRanker
                estimator=LightGBMRanker(objective='lambdarank',featuresCol='features',labelCol='label',groupCol='group_id',
                                        numIterations=80,numLeaves=15,maxDepth=5,learningRate=.05,minDataInLeaf=40,
                                        numThreads=2,numTasks=1,baggingSeed=SEED,executionMode='bulk',repartitionByGroupingColumn=False)
            model=estimator.fit(train);report['train_seconds']=time.monotonic()-t
            for i in range(6):
                t=time.monotonic();pred=model.transform(query)
                if a.backend=='spark':
                    # Spark3.5.3's Python ml.functions imports pandas at module level.
                    # Call the identical Scala function directly; no Python UDF or pandas bridge.
                    from pyspark.sql.column import Column, _to_java_column
                    probability=Column(spark.sparkContext._jvm.org.apache.spark.ml.functions.vector_to_array(
                        _to_java_column('probability'),'float64'))
                    pred=pred.withColumn('_score',probability[1])
                else:pred=pred.withColumn('_score',F.col('prediction'))
                path=a.out/'spark_predictions'
                pred.select('rid','_score').coalesce(1).write.mode('overwrite').parquet(str(path))
                values=pl.read_parquet(str(path/'*.parquet')).sort('rid')
                assert values['rid'].to_list()==list(range(ev.height));candidate=values['_score'].to_numpy()
                warm.append(time.monotonic()-t)
            if a.backend=='synapse':
                target=a.out/'synapse_native';model.saveNativeModel(str(target),overwrite=True)
                native=lgb.Booster(model_file=str(next(target.glob('part-*'))))
                native_values=native.predict(X,num_threads=2)
                error=float(np.max(np.abs(native_values-candidate)));report['native_export_max_abs_error']=error
                assert error<1e-7,'Synapse export changes predictions'
        else:
            from pysparkling import H2OContext
            import h2o
            from h2o.automl import H2OAutoML
            hc=H2OContext.getOrCreate()
            trainh=hc.asH2OFrame(sf.select(*feats,'label','query_weight'))
            calh=hc.asH2OFrame(spark.read.parquet(str(a.out/'cal.parquet')).select(*feats,'label','query_weight'))
            trainh['label']=trainh['label'].asfactor();calh['label']=calh['label'].asfactor()
            aml=H2OAutoML(max_models=3,max_runtime_secs=180,seed=SEED,nfolds=0,sort_metric='AUC',
                          include_algos=['GLM','GBM','DRF'],verbosity='info')
            aml.train(x=feats,y='label',training_frame=trainh,validation_frame=calh,leaderboard_frame=calh,
                      weights_column='query_weight')
            report.update(train_seconds=time.monotonic()-t,selected_model=aml.leader.model_id,
                          selection_scope='TRAIN-derived calibration only; DEV never passed to AutoML',
                          reproducibility_note='Time-budgeted AutoML can fit different models on different hardware')
            eh=hc.asH2OFrame(se.select(*feats,'rid'))
            for i in range(6):
                t=time.monotonic();p=aml.leader.predict(eh);dest=a.out/'h2o_predictions.csv'
                h2o.export_file(eh['rid'].cbind(p['p1']),str(dest),force=True)
                values=pl.read_csv(dest).sort('rid');assert values['rid'].cast(pl.Int64).to_list()==list(range(ev.height))
                candidate=values['p1'].to_numpy();warm.append(time.monotonic()-t)
                h2o.remove(p)
            report['h2o_version']=h2o.__version__
            aml.leader.download_mojo(path=str(a.out),get_genmodel_jar=False)
        report['candidate_inference_bridge_seconds_warm']=warm[1:]
        table,cells=metrics(ev,candidate,pop)
        # Fixed blend defined before any result; never select a weight on DEV.
        z=lambda x:(x-x.mean())/(x.std()+1e-9)
        blend=np.zeros(len(base))
        for g in ev.partition_by('gid',maintain_order=True):
            idx=g['rid'].to_numpy();blend[idx]=.8*z(base[idx])+.2*z(candidate[idx])
        bt,bcells=metrics(ev,blend,pop)
        report.update(status='passed_diagnostic',candidate=cells,fixed_80_20_blend=bcells,
                      candidate_delta=paired(table,base_table),blend_delta=paired(bt,base_table),
                      accuracy_scope='Same reused DEV query panels, not official score or fresh generalization proof')
        table.write_parquet(a.out/'candidate_identity_metrics.parquet');base_table.write_parquet(a.out/'baseline_identity_metrics.parquet')
        assert 'pandas' not in sys.modules
    except Exception as error:
        report.update(status='failed',error=type(error).__name__+': '+str(error),traceback=traceback.format_exc()[-6000:]);raise
    finally:
        if hc is not None:
            try:hc.stop(stopSparkContext=False)
            except Exception:pass
        if spark is not None:
            try:spark.catalog.clearCache();spark.stop()
            except Exception:pass
        gc.collect();pa.default_memory_pool().release_unused();save()
    print(json.dumps({'backend':a.backend,'status':report['status'],'seconds':report['seconds']}),flush=True)


if __name__=='__main__':main()
