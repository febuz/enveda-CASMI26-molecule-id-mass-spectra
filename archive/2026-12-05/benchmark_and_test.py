from pathlib import Path
import sys,json,time,subprocess,resource,statistics
ROOT=Path(__file__).parent;sys.path.insert(0,str(ROOT/'src'))

def worker(kind):
 t=time.perf_counter();cols=['ingest_lib','ionization_mode','precursor_mz']
 f='/Users/develuse/Downloads/CASMI2026/train.parquet'
 if kind=='pandas':
  import pandas as pd
  d=pd.read_parquet(f,columns=cols);d=d[(d.ionization_mode=='positive')&d.precursor_mz.between(250,650)]
  result=d.groupby('ingest_lib').precursor_mz.agg(['size','mean']).reset_index().to_dict('records')
 else:
  import polars as pl
  result=(pl.scan_parquet(f).select(cols).filter((pl.col('ionization_mode')=='positive')&pl.col('precursor_mz').is_between(250,650))
    .group_by('ingest_lib').agg(pl.len().alias('size'),pl.col('precursor_mz').mean().alias('mean')).sort('ingest_lib').collect(engine='streaming')).to_dicts()
 print(json.dumps({'engine':kind,'seconds':time.perf_counter()-t,'rss':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'result':result}))

if __name__=='__main__':
 if len(sys.argv)>1:worker(sys.argv[1]);raise SystemExit()
 from pipeline import identity,neutral_mass,heavy_formula,spectral_matrix
 import numpy as np
 assert identity('OC[C@H]1OC(O)[C@H](O)[C@@H](O)[C@@H]1O')[0]==identity('OCC1OC(O)C(O)C(O)C1O')[0]
 assert identity('CC(=O)C')==identity('C=C(O)C')
 assert abs(neutral_mass(101.007276466621,'[M+H]+')-100)<1e-6
 assert abs(neutral_mass(198.992723533379,'[2M-H]-')-100)<1e-6
 assert np.isnan(neutral_mass(100,'unknown'))
 assert heavy_formula('C6H6O')==heavy_formula('C6H7O')
 mat=spectral_matrix([([50,70,101],[1,4,10],101)])
 assert mat.shape==(1,48006) and abs(mat.multiply(mat).sum()-1)<1e-6
 results=[]
 for i in range(3):
  for kind in ['pandas','polars']:
   p=subprocess.run([sys.executable,__file__,kind],capture_output=True,text=True,check=True);r=json.loads(p.stdout);r['iteration']=i;results.append(r)
 base=results[0]['result']
 for r in results:
  assert [(x['ingest_lib'],x['size']) for x in r['result']]==[(x['ingest_lib'],x['size']) for x in base]
  assert max(abs(x['mean']-y['mean']) for x,y in zip(r['result'],base))<1e-7
 report={'chemical_checks_passed':7,'equivalent_results':True,'measurements':results,'gpu':'unmeasured; requires Colab and Kaggle NVIDIA runs',
         'cache':'Repeated OS cache, includes imports; no cold-cache claim; no GPU speedup claim'}
 (ROOT/'reports/benchmarks.json').write_text(json.dumps(report,indent=2));print(json.dumps({k:statistics.median(r['seconds'] for r in results if r['engine']==k) for k in ['pandas','polars']}))
