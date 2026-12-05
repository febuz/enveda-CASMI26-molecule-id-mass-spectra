"""Remote Polars/Arrow -> SynapseML ranking; development labels only.

The fresh confirmation kernel is deliberately not an input of this job.
"""
from pathlib import Path
import argparse,gc,hashlib,importlib.util,json,sys,time,traceback,shutil
assert importlib.util.find_spec('pandas') is None
import numpy as np
import polars as pl
import pyarrow as pa
import lightgbm as lgb
from neural_fusion import configuration_grid,fused_scores,metrics,rrf

BASE_FEATURES=['analog','library','coconut','mass_error_ppm','log_candidate_count','mass','logp','tpsa','hbd','hba','rings','rotatable','sp3','heavy','fp_density',
    'cut_intensity_coverage','cut_peak_coverage','cut_top10_coverage','cut_log_hypotheses','cut_match_precision','loss_intensity_coverage','cut_applicable','cut_spectrum_count']
EXTRA=['frozen_fusion_score','mist_soft_tanimoto','mist_loglik_mean','mist_available','formula_intensity_fraction','formula_assigned_fragments','formula_mass_error_da']
FEATURES=BASE_FEATURES+EXTRA
SEED=20261118


def save(path,obj):path.write_text(json.dumps(obj,indent=2,allow_nan=False,default=str))
def sha(path):return hashlib.file_digest(path.open('rb'),'sha256').hexdigest()
def release():gc.collect();pa.default_memory_pool().release_unused()


def training_subset(frame):
    rows=[]
    for g in frame.partition_by('molecule_id',maintain_order=True):
        if not g['label'].sum():continue
        if g.height<=2048:rows.append(g);continue
        ids=set(np.flatnonzero(g['label'].to_numpy()))
        for feature in ['frozen_fusion_score','mist_soft_tanimoto','mist_loglik_mean']:
            v=g[feature].to_numpy();ids.update(np.argsort(-v,kind='stable')[:512].tolist())
        remaining=sorted(set(range(g.height))-ids,key=lambda i:hashlib.sha256(g['candidate_key'][i].encode()).digest())
        ids.update(remaining[:max(0,2048-len(ids))]);rows.append(g[sorted(ids)])
    assert rows
    return pl.concat(rows).sort('query_group_id','row_id')


def score_groups(frame,meta,config):
    result=[]
    for g in frame.partition_by('molecule_id',maintain_order=True):
        ids=g['row_id'].to_numpy();scores=fused_scores(g['frozen_fusion_score'].to_numpy(),
            g['mist_soft_tanimoto'].to_numpy(),g['mist_loglik_mean'].to_numpy(),g['mist_available'].to_numpy(),meta[ids],config)
        hit=np.flatnonzero(g['label'].to_numpy()[np.argsort(-scores,kind='stable')[:25]])
        result.append(1/(hit[0]+1) if len(hit) else 0.)
    return np.asarray(result)


def main():
    p=argparse.ArgumentParser()
    for name in ['backend','ablation','out','panels','scores','labels']:
        p.add_argument('--'+name,required=True,type=str if name=='backend' else Path)
    a=p.parse_args();a.out.mkdir(exist_ok=True);started=time.monotonic();spark=None
    report={'status':'running','selection_data':'332 reused external identities, grouped development OOF',
        'confirmation_access':False,'gpu_used':False,'colab_tested':False,'official_score':None}
    save(a.out/'predeclared_grid.json',{'grid':configuration_grid(),'features':FEATURES,
        'train_group_cap':2048,'folds':3,'rounds':120,'leaves':15,'max_depth':5,'seed':SEED,
        'selection':'Maximum grouped OOF MRR; ties prefer lower new-model weight',
        'confirmation_labels_available':False})
    try:
        labels=pl.read_parquet(a.labels).select('molecule_id','truth_key')
        truth=dict(labels.iter_rows());assert len(truth)==332
        panels=[]
        for path in sorted(a.panels.glob('*.parquet')):
            g=pl.read_parquet(path);s=pl.read_parquet(a.scores/path.name)
            assert g.height==s.height and g['candidate_key'].equals(s['candidate_key'])
            g=g.join(s.select('candidate_key',*[c for c in EXTRA if c!='frozen_fusion_score']),on='candidate_key',how='left',maintain_order='left')
            mid=path.stem;assert g['molecule_id'].unique().to_list()==[mid]
            g=g.with_columns((pl.col('candidate_key')==truth[mid]).cast(pl.Int32).alias('label'),
                pl.lit(truth[mid]).alias('truth_key'))
            panels.append(g)
        frame=pl.concat(panels).with_row_index('row_id');del panels
        frame=frame.with_columns(pl.col('row_id').cast(pl.Int64),
            *[pl.col(c).cast(pl.Float32).fill_nan(0).fill_null(0).cast(pl.Float64) for c in FEATURES])
        mids=sorted(frame['molecule_id'].unique().to_list());assert set(mids)==set(truth)
        folds={mid:int(hashlib.sha256(truth[mid].encode()).hexdigest()[:8],16)%3 for mid in mids}
        groups={mid:i for i,mid in enumerate(mids)}
        frame=frame.with_columns(pl.col('molecule_id').replace_strict(folds).cast(pl.Int32).alias('fold_id'),
            pl.col('molecule_id').replace_strict(groups).cast(pl.Int32).alias('query_group_id'))
        assert pl.from_arrow(frame.to_arrow()).equals(frame)
        train=training_subset(frame);bridge=a.out/'training_bridge.parquet'
        train.select(*FEATURES,'row_id','label','fold_id','query_group_id').write_parquet(bridge,compression='zstd')
        report.update(candidate_rows=frame.height,training_rows=train.height,features=FEATURES,
            candidate_recall=float(frame.group_by('molecule_id').agg(pl.col('label').max())['label'].mean()),
            polars_arrow_roundtrip=True)
        save(a.out/'progress.json',report);print(json.dumps(report),flush=True)
        from pyspark.sql import SparkSession,functions as F
        from pyspark.ml.feature import VectorAssembler
        from synapse.ml.lightgbm import LightGBMRanker
        spark=(SparkSession.builder.master('local[2]').appName('CASMI26-MIST-Synapse')
            .config('spark.ui.enabled','false').config('spark.driver.memory','3g')
            .config('spark.driver.bindAddress','127.0.0.1').config('spark.driver.host','127.0.0.1')
            .config('spark.sql.shuffle.partitions','2').config('spark.default.parallelism','2')
            .config('spark.jars.packages','com.microsoft.azure:synapseml-lightgbm_2.12:1.1.3')
            .config('spark.jars.repositories','https://mmlspark.blob.core.windows.net/maven').getOrCreate())
        spark.sparkContext.setLogLevel('WARN');sf=spark.read.parquet(str(bridge))
        def fit(fold):
            subset=sf if fold is None else sf.filter(F.col('fold_id')!=fold)
            subset=subset.repartition(1).sortWithinPartitions('query_group_id','row_id')
            assembled=VectorAssembler(inputCols=FEATURES,outputCol='features').transform(subset)
            return LightGBMRanker(objective='lambdarank',featuresCol='features',labelCol='label',groupCol='query_group_id',
                numIterations=120,numLeaves=15,maxDepth=5,learningRate=.035,minDataInLeaf=60,numThreads=2,
                numTasks=1,baggingSeed=SEED,featureFraction=.9,lambdaL2=5.,executionMode='bulk',repartitionByGroupingColumn=False).fit(assembled)
        def native(model,name):
            target=a.out/name;model.saveNativeModel(str(target),overwrite=True)
            files=list(target.glob('part-*'));assert len(files)==1
            return lgb.Booster(model_file=str(files[0])),files[0]
        oof=np.full(frame.height,np.nan)
        for fold in range(3):
            model=fit(fold);booster,_=native(model,'fold_'+str(fold))
            valid=frame.filter(pl.col('fold_id')==fold);ids=valid['row_id'].to_numpy()
            oof[ids]=booster.predict(valid.select(FEATURES).to_numpy(),num_threads=2)
            del model,booster,valid;release();print('OOF fold complete',fold,flush=True)
        assert np.isfinite(oof).all()
        grid=[]
        for config in configuration_grid():grid.append({**config,**metrics(score_groups(frame,oof,config))})
        selected=max(grid,key=lambda r:(r['mrr25'],-r['synapse_weight'],-r['mist_weight']))
        model=fit(None);booster,path=native(model,'synapse_native_model');export=a.out/'neural_ranker.txt';shutil.copyfile(path,export)
        fixture=train.head(2048);fixture_path=a.out/'parity_fixture.parquet';fixture.select(*FEATURES,'row_id').write_parquet(fixture_path)
        fs=spark.read.parquet(str(fixture_path));pred=model.transform(VectorAssembler(inputCols=FEATURES,outputCol='features').transform(fs))
        dest=a.out/'spark_parity_predictions';pred.select('row_id','prediction').coalesce(1).write.mode('overwrite').parquet(str(dest))
        expected=pl.read_parquet(str(dest/'*.parquet')).sort('row_id')
        actual=booster.predict(fixture.sort('row_id').select(FEATURES).to_numpy(),num_threads=2)
        parity=float(np.max(np.abs(actual-expected['prediction'].to_numpy())));assert parity<1e-7
        selection={'selected':{k:selected[k] for k in ['mist_metric','mist_weight','synapse_weight']},
            'grid':grid,'features':FEATURES,'model_sha256':sha(export),'development_identities':332,
            'selected_only_on':'Identity grouped 3-fold development OOF MRR@25',
            'confirmation_labels_read':False,'native_parity_max_abs':parity,
            'fusion_module_sha256':sha(Path(__file__).parent/'neural_fusion.py'),
            'production_promoted':False,'official_score':None}
        save(a.out/'frozen_selection.json',selection)
        baseline=score_groups(frame,oof,configuration_grid()[0]);chosen=score_groups(frame,oof,selection['selected'])
        delta=chosen-baseline;rng=np.random.default_rng(SEED);idx=rng.integers(len(delta),size=(4000,len(delta)))
        frame.select('molecule_id','candidate_key','row_id','label').with_columns(pl.Series('meta_oof_score',oof)).write_parquet(a.out/'development_oof.parquet')
        report.update(status='passed_frozen_development_selection',selected=selected,baseline_expanded=metrics(baseline),
            selection_inclusive_delta_ci95=np.quantile(delta[idx].mean(1),[.025,.975]).tolist(),
            ci_note='Exploratory development interval includes weight selection; fresh confirmation is the primary evaluation.',
            native_parity_max_abs=parity,model_sha256=sha(export),seconds=time.monotonic()-started,
            pandas_imported='pandas' in sys.modules,confirmation_labels_read=False)
        assert not report['pandas_imported']
    except Exception as error:
        report.update(status='failed',error=str(error),traceback=traceback.format_exc()[-6000:]);raise
    finally:
        if spark is not None:
            try:spark.catalog.clearCache();spark.stop()
            except Exception:pass
        release();report['arrow_bytes_at_exit']=pa.total_allocated_bytes();save(a.out/'selection_report.json',report)
    print(json.dumps(report,indent=2),flush=True)


if __name__=='__main__':main()
