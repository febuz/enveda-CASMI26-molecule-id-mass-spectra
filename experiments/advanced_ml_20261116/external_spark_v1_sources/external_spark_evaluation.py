"""Score frozen Spark exports on the previously observed 332-identity panel.

No fitting or weight selection occurs here. Polars/Arrow/Parquet/Spark/H2O only.
The panel is independent of training identities, but is not a fresh holdout.
"""
from pathlib import Path
import argparse,gc,hashlib,importlib.util,json,sys,time,traceback
assert importlib.util.find_spec('pandas') is None,'Use the isolated no-pandas runtime'
import numpy as np
import polars as pl
import pyarrow as pa
import lightgbm as lgb

def sha(p):return hashlib.file_digest(Path(p).open('rb'),'sha256').hexdigest()
def save(p,r):Path(p).write_text(json.dumps(r,indent=2,allow_nan=False,default=str))
def release():gc.collect();pa.default_memory_pool().release_unused()
def rrf(v):
    order=np.argsort(-np.asarray(v),kind='stable');ranks=np.empty(len(order))
    ranks[order]=np.arange(1,len(order)+1);return 1/(10+ranks)
def stats(v):
    v=np.asarray(v);return {'mrr25':float(v.mean()),'top1':float((v==1).mean()),
        'top5':float((v>=.2).mean()),'top25':float((v>=.04).mean()),'molecules':len(v)}

def main():
    parser=argparse.ArgumentParser()
    for name in ['backend','ablation','out','external','benchmark','synapse','sparkling']:
        parser.add_argument('--'+name,required=True,type=str if name=='backend' else Path)
    a=parser.parse_args();a.out.mkdir(parents=True,exist_ok=True);started=time.monotonic();spark=None;hc=None
    report={'status':'running','protocol':'frozen_spark_exports_reused_external_v1','training_performed':False,
        'tuned_on_external':False,'production_promoted':False,'colab_tested':False,'gpu_used':False}
    try:
        sr=json.loads((a.synapse/'backend_report.json').read_text());hr=json.loads((a.sparkling/'backend_report.json').read_text())
        ss=json.loads((a.synapse/'frozen_selection.json').read_text());hs=json.loads((a.sparkling/'frozen_selection.json').read_text())
        assert sr['status']==hr['status']=='passed'
        features=sr['features'];assert features==hr['features']==ss['features']==hs['features']
        native_files=sorted((a.synapse/'synapse_native_model').rglob('part-*'))
        assert len(native_files)==1,'Expected one exported native LightGBM model shard'
        native=lgb.Booster(model_file=str(native_files[0]));assert native.num_feature()==len(features)
        mojo=a.sparkling/hr['mojo'];assert mojo.exists()
        plan={'models':{'synapse_native_sha256':sha(native_files[0]),'h2o_mojo_sha256':sha(mojo)},
            'selected_weights':{'synapse':ss['selected']['weight'],'h2o':hs['selected']['weight']},
            'selection_sha256':{'synapse':sha(a.synapse/'frozen_selection.json'),'h2o':sha(a.sparkling/'frozen_selection.json')},
            'features':features,'external_labels_read':False,'fit_calls':0,'new_selection_performed':False,
            'scope':'Previously observed identity-disjoint external panel. Candidate catalogue unchanged; no target injection.'}
        save(a.out/'frozen_external_plan.json',plan)
        # Verify the JVM-exported ranker agrees with native LightGBM before using it.
        original=pl.read_parquet(a.ablation/'pairs.parquet').with_row_index('row_id')
        original=original.with_columns(pl.col('row_id').cast(pl.Int64),*[pl.col(c).cast(pl.Float32).cast(pl.Float64) for c in features])
        expected=pl.read_parquet(str(a.synapse/'synapse_all_scores/*.parquet')).sort('row_id')
        assert np.array_equal(expected['row_id'].to_numpy(),original['row_id'].to_numpy())
        observed=native.predict(original.select(features).to_numpy(),num_threads=2)
        delta=float(np.abs(observed-expected['candidate_score'].to_numpy()).max())
        assert delta<1e-7,'Native portability parity failed'
        portability_rows=original.height
        original_bridge=a.out/'portability_input.parquet';original.select(*features,'row_id').write_parquet(original_bridge,compression='zstd')
        dev_keys=set(original.filter(pl.col('split')=='dev')['truth_key'].unique())
        del original,expected,observed;release()
        frame=pl.read_parquet(a.external/'inference/inference_features.parquet').with_row_index('row_id')
        frame=frame.with_columns(pl.col('row_id').cast(pl.Int64),*[pl.col(c).cast(pl.Float32).cast(pl.Float64) for c in features])
        assert frame['molecule_id'].n_unique()==332
        synapse_scores=native.predict(frame.select(features).to_numpy(),num_threads=2)
        bridge=a.out/'external_feature_bridge.parquet';frame.select(*features,'row_id').write_parquet(bridge,compression='zstd')
        from pyspark.sql import SparkSession
        from pysparkling import H2OContext
        import h2o
        spark=(SparkSession.builder.master('local[2]').appName('CASMI26-external-frozen-exports')
            .config('spark.ui.enabled','false').config('spark.driver.memory','3g')
            .config('spark.driver.bindAddress','127.0.0.1').config('spark.driver.host','127.0.0.1')
            .config('spark.sql.shuffle.partitions','2')
            .config('spark.jars.packages','ai.h2o:sparkling-water-package_2.12:3.46.0.6-1-3.5').getOrCreate())
        spark.sparkContext.setLogLevel('WARN');hc=H2OContext.getOrCreate()
        imported=h2o.import_mojo(str(mojo))
        original_hf=hc.asH2OFrame(spark.read.parquet(str(original_bridge)))
        original_pred=imported.predict(original_hf)
        original_scored=original_hf['row_id'].cbind(original_pred['p1'])
        h2o.export_file(original_scored,str(a.out/'mojo_portability_scores.csv'),force=True)
        mojo_observed=pl.read_csv(a.out/'mojo_portability_scores.csv').sort('row_id')
        mojo_expected=pl.read_csv(a.sparkling/'h2o_scores.csv').sort('row_id')
        assert np.array_equal(mojo_observed['row_id'].to_numpy(),mojo_expected['row_id'].to_numpy())
        mojo_delta=float(np.abs(mojo_observed['p1'].to_numpy()-mojo_expected['p1'].to_numpy()).max())
        assert mojo_delta<2e-6,'H2O MOJO portability parity failed'
        h2o.remove(original_hf);h2o.remove(original_pred);h2o.remove(original_scored)
        del mojo_observed,mojo_expected;release()
        hf=hc.asH2OFrame(spark.read.parquet(str(bridge)))
        pred=imported.predict(hf);scored=hf['row_id'].cbind(pred['p1'])
        h2o.export_file(scored,str(a.out/'external_native_h2o_scores.csv'),force=True)
        values=pl.read_csv(a.out/'external_native_h2o_scores.csv').with_columns(pl.col('row_id').cast(pl.Int64)).sort('row_id')
        assert np.array_equal(values['row_id'].to_numpy(),frame['row_id'].to_numpy())
        h2o_scores=values['p1'].to_numpy();assert np.isfinite(h2o_scores).all()
        predictions=[]
        for group in frame.partition_by('molecule_id',maintain_order=True):
            ids=group['row_id'].to_numpy();keys=group['candidate_key'].to_numpy();base=group['fusion_score'].to_numpy()
            row={'molecule_id':str(group['molecule_id'][0]),'all_keys':set(keys),
                'baseline_keys':keys[np.argsort(-base,kind='stable')[:25]].tolist()}
            for tag,scores,weight in [('synapse',synapse_scores,ss['selected']['weight']),('h2o',h2o_scores,hs['selected']['weight'])]:
                fused=(1-weight)*rrf(base)+weight*rrf(scores[ids])
                row[tag+'_keys']=keys[np.argsort(-fused,kind='stable')[:25]].tolist()
            predictions.append(row)
        # Predictions and all weights are frozen before ground truth is opened.
        source=json.loads((a.benchmark/'benchmark_report.json').read_text())
        assert source['canonical_training_overlap']==0
        labels=pl.read_parquet(a.benchmark/'external_labels.parquet')
        truth=dict(labels.select('molecule_id','truth_key').iter_rows());assert not dev_keys&set(truth.values())
        assert set(truth)=={p['molecule_id'] for p in predictions}
        rows=[]
        for p in predictions:
            target=truth[p['molecule_id']];row={'molecule_id':p['molecule_id'],'candidate_recall':target in p['all_keys']}
            for tag in ['baseline','synapse','h2o']:
                keys=p[tag+'_keys'];row[tag+'_rr']=float(1/(keys.index(target)+1)) if target in keys else 0.
            rows.append(row)
        results=pl.DataFrame(rows);results.write_csv(a.out/'external_per_molecule.csv')
        baseline=results['baseline_rr'].to_numpy()
        assert abs(float(baseline.mean())-.283400790140248)<1e-7,'Frozen external baseline drift'
        comparisons={};rng=np.random.default_rng(20261116);bootstrap=rng.integers(len(rows),size=(4000,len(rows)))
        for tag in ['synapse','h2o']:
            values=results[tag+'_rr'].to_numpy();difference=values-baseline
            comparisons[tag]={'metrics':stats(values),'absolute_mrr_delta':float(difference.mean()),
                'paired_identity_bootstrap_delta95':np.quantile(difference[bootstrap].mean(1),[.025,.975]).tolist()}
        report.update(status='passed',baseline=stats(baseline),comparisons=comparisons,
            candidate_recall=float(results['candidate_recall'].mean()),native_lightgbm_portability_max_abs=delta,
            native_lightgbm_portability_rows=portability_rows,h2o_mojo_portability_rows=portability_rows,
            h2o_mojo_portability_max_abs=mojo_delta,h2o_mojo_prediction_rows=len(h2o_scores),
            external_feature_sha256=sha(a.external/'inference/inference_features.parquet'),
            labels_opened_after_predictions=True,development_identity_overlap=0,
            frozen_plan_sha256=sha(a.out/'frozen_external_plan.json'),pandas_imported='pandas' in sys.modules,
            seconds=time.monotonic()-started)
        assert not report['pandas_imported']
        h2o.remove_all()
    except Exception as error:
        report.update(status='failed',error_type=type(error).__name__,error=str(error)[-2000:],traceback=traceback.format_exc()[-5000:]);raise
    finally:
        if hc is not None:
            try:hc.stop(stopSparkContext=False)
            except Exception:pass
        if spark is not None:
            try:spark.catalog.clearCache();spark.stop()
            except Exception:pass
        release();report['arrow_bytes_at_exit']=pa.total_allocated_bytes()
        save(a.out/'external_spark_report.json',report)
    print(json.dumps(report,indent=2),flush=True)

if __name__=='__main__':main()
