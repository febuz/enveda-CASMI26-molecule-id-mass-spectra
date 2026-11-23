"""Remote persistent Spark session; no pandas, no ML fit, no competition data."""
import argparse
import gc
import importlib.util
import json
import sys
import time
import traceback
from pathlib import Path

assert importlib.util.find_spec('pandas') is None, 'Worker environment must exclude pandas'
import polars as pl
import pyarrow as pa
import pyarrow.parquet as pq
from pyspark.sql import SparkSession, functions as F, Window


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--all',action='store_true')
    args=parser.parse_args(); args.out.mkdir(parents=True,exist_ok=True)
    spark=None; started=time.monotonic()
    report={'status':'initializing','gpu_used':False,'models_trained':0,'competition_data_read':False,
            'pandas_importable':False,'steps':{},'scope':'Functional generated-data session check, not predictive validation'}

    def save():
        report.update(seconds=time.monotonic()-started,pandas_imported='pandas' in sys.modules)
        (args.out/'spark_session_report.json').write_text(json.dumps(report,indent=2))

    def execute(command):
        nonlocal spark
        op=command['op']; t=time.monotonic()
        if op=='start':
            if spark is None:
                spark=(SparkSession.builder.master('local[2]').appName('CASMI26-PandasFree-Session')
                       .config('spark.ui.enabled','false').config('spark.driver.memory','2g')
                       .config('spark.driver.host','127.0.0.1').config('spark.driver.bindAddress','127.0.0.1')
                       .config('spark.sql.shuffle.partitions','2').config('spark.default.parallelism','2')
                       .config('spark.sql.execution.arrow.pyspark.enabled','true').getOrCreate())
                spark.sparkContext.setLogLevel('WARN')
            assert spark.range(7).count()==7
            result={'spark_version':spark.version,'application_id':spark.sparkContext.applicationId,
                    'master':spark.sparkContext.master,'parallelism':spark.sparkContext.defaultParallelism,
                    'java_version':spark.sparkContext._jvm.java.lang.System.getProperty('java.version'),
                    'session_live':not spark.sparkContext._jsc.sc().isStopped()}
        elif op=='sql_check':
            assert spark is not None
            frame=spark.range(10000).withColumn('bucket',F.col('id')%37).withColumn('value',F.col('id')*.125)
            frame.createOrReplaceTempView('casmi_fixture')
            rows=spark.sql('SELECT bucket, COUNT(*) AS n, SUM(value) AS total FROM casmi_fixture GROUP BY bucket').collect()
            assert len(rows)==37 and sum(row['n'] for row in rows)==10000
            ranked=frame.withColumn('rank',F.row_number().over(Window.partitionBy('bucket').orderBy(F.desc('value'))))
            assert ranked.filter('rank = 1').count()==37
            result={'rows':10000,'groups':37,'window_winners':37,'table':'casmi_fixture','schema':frame.schema.simpleString()}
        elif op=='arrow_parquet_check':
            assert spark is not None
            bridge=args.out/'spark_bridge'
            spark.table('casmi_fixture').write.mode('overwrite').parquet(str(bridge))
            files=sorted(bridge.glob('*.parquet')); assert files
            table=pa.concat_tables([pq.read_table(p) for p in files])
            frame=pl.from_arrow(table).sort('id')
            assert frame.height==10000 and frame['id'].sum()==49995000
            roundtrip=pl.from_arrow(frame.to_arrow()); assert frame.equals(roundtrip)
            output=args.out/'polars_bridge.parquet'; frame.write_parquet(output)
            back=spark.read.parquet(str(output))
            assert back.count()==10000
            result={'rows':10000,'id_sum':49995000,'polars_arrow_values_equal':True,
                    'spark_polars_spark_rows_equal':True,'arrow_bytes':table.nbytes,
                    'bridge':'Spark → Parquet → PyArrow/Polars → Parquet → Spark; not zero-copy Spark IPC'}
            del table,frame,roundtrip,back; gc.collect(); pa.default_memory_pool().release_unused()
        elif op=='sql':
            assert spark is not None
            query=command['query']
            if not query.lstrip().upper().startswith(('SELECT','WITH','SHOW','DESCRIBE')):
                raise ValueError('This demo accepts read-only SQL')
            frame=spark.sql(query); rows=frame.limit(21).collect()
            result={'schema':frame.schema.simpleString(),'rows':[r.asDict() for r in rows[:20]],'truncated':len(rows)>20}
        elif op=='status':
            result={'session_live':spark is not None and not spark.sparkContext._jsc.sc().isStopped(),
                    'application_id':spark.sparkContext.applicationId if spark else None}
        elif op=='stop':
            if spark is not None:
                spark.catalog.clearCache(); spark.stop(); spark=None
            result={'session_live':False,'stopped_cleanly':True}
        else:
            raise ValueError('Unknown operation '+op)
        assert 'pandas' not in sys.modules
        report['steps'][op]={'status':'passed','seconds':time.monotonic()-t,**result}
        if all(x in report['steps'] for x in ('start','sql_check','arrow_parquet_check')):
            report['status']='passed_functional_session'
        save(); return {'ok':True,'op':op,**report['steps'][op]}

    try:
        if args.all:
            for op in ['start','sql_check','arrow_parquet_check','stop']:
                print(json.dumps(execute({'op':op})),flush=True)
        else:
            for line in sys.stdin:
                try:
                    cmd=json.loads(line); result=execute(cmd)
                except Exception as error:
                    result={'ok':False,'error':str(error),'traceback':traceback.format_exc()[-4000:]}
                    report['status']='failed'; report['last_error']=result;save()
                print(json.dumps(result),flush=True)
                if result.get('op')=='stop': break
    except Exception as error:
        report.update(status='failed',error=str(error),traceback=traceback.format_exc()[-6000:]);save();raise
    finally:
        if spark is not None:
            spark.catalog.clearCache();spark.stop()
        report['session_live_at_process_exit']=False;save()


if __name__=='__main__':main()
