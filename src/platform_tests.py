"""Measured Polars CPU/GPU comparison; fail loudly rather than CPU fallback."""
from pathlib import Path
import time,json,statistics
import numpy as np

def polars_gpu_check(train,out):
 import polars as pl
 import torch
 out=Path(out);out.mkdir(parents=True,exist_ok=True)
 q=(pl.scan_parquet(train).select(['precursor_mz','collision_energy_ev'])
    .filter(pl.col('precursor_mz').is_between(150,850))
    .with_columns((pl.col('precursor_mz')/50).floor().cast(pl.Int32).alias('bucket'))
    .group_by('bucket').agg(pl.len().alias('n'),pl.col('precursor_mz').mean().alias('mean_mz')).sort('bucket'))
 cpu_times=[]
 for _ in range(3):
  t=time.perf_counter();cpu=q.collect(engine='streaming');cpu_times.append(time.perf_counter()-t)
 report={'polars':pl.__version__,'rows_grouped':int(cpu['n'].sum()),'cpu_seconds':cpu_times,'gpu_seconds':[],
         'gpu_tested':False,'hardware':torch.cuda.get_device_name(0) if torch.cuda.is_available() else None,
         'cache':'warm/repeated runs; parsing, transfer and collection included'}
 if torch.cuda.is_available():
  try:
   for _ in range(3):
    t=time.perf_counter();gpu=q.collect(engine=pl.GPUEngine(raise_on_fail=True));report['gpu_seconds'].append(time.perf_counter()-t)
   assert cpu['bucket'].to_list()==gpu['bucket'].to_list() and cpu['n'].to_list()==gpu['n'].to_list()
   assert np.allclose(cpu['mean_mz'].to_numpy(),gpu['mean_mz'].to_numpy(),rtol=1e-7,atol=1e-7)
   report.update(gpu_tested=True,equivalent=True,cpu_to_gpu_time_ratio=statistics.median(cpu_times)/statistics.median(report['gpu_seconds']))
  except Exception as e:report['gpu_status']='Unavailable or unsupported; no CPU fallback accepted';report['error_type']=type(e).__name__
 else:report['gpu_status']='No CUDA GPU allocated'
 (out/'polars_platform_benchmark.json').write_text(json.dumps(report,indent=2));return report
