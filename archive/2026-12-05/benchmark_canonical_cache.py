"""Measure exact preprocessing/caching on public training and external molecules."""
from pathlib import Path
import sys,time,json
import pandas as pd,numpy as np
ROOT=Path(__file__).parent;sys.path.insert(0,str(ROOT/'src'))
from pipeline import identity,KNOWN_IDENTITIES

def retained_size(value,seen=None):
 seen=seen if seen is not None else set()
 if id(value) in seen:return 0
 seen.add(id(value));size=sys.getsizeof(value)
 if isinstance(value,dict):size+=sum(retained_size(k,seen)+retained_size(v,seen) for k,v in value.items())
 elif isinstance(value,(list,tuple)):size+=sum(retained_size(v,seen) for v in value)
 return size

parts=[]
for name in ['training_candidate_catalog.parquet','coconut_catalog.parquet']:
 parts.append(pd.read_parquet(ROOT/'assets'/name).sample(64,random_state=20261115))
d=pd.concat(parts,ignore_index=True);identity.cache_clear();t=time.perf_counter();original=[];times=[]
for s in d.smiles:
 start=time.perf_counter();original.append(identity(s));times.append(time.perf_counter()-start)
uncached=time.perf_counter()-t
KNOWN_IDENTITIES.update({s:x for s,x in zip(d.smiles,original) if x})
identity.cache_clear();t=time.perf_counter();cached=[identity(s) for s in d.smiles];cached_time=time.perf_counter()-t
assert original==cached
size=retained_size(KNOWN_IDENTITIES)
report={'molecules':len(d),'sources':'64 competition training + 64 COCONUT, seeded independently of test inputs',
 'uncached_seconds':uncached,'cached_seconds':cached_time,'exact_same_results':True,
 'normalizer_component_time_ratio':uncached/max(cached_time,1e-9),'per_molecule_seconds_quantiles':np.quantile(times,[.5,.9,.99]).tolist(),
 'python_cache_retained_bytes':size,'bytes_per_molecule':size/len(d),
 'full_catalog_cache_payload_extrapolated_bytes':size/len(d)*755499,
 'full_catalog_single_cpu_time_extrapolated_seconds':uncached/len(d)*755499,
 'limits':'Small heterogeneous sample; long-tail chemistry and parallel efficiency are uncertain. Python cache payload excludes RDKit internals and lru bookkeeping. Component ratio is not end-to-end inference speedup.'}
(ROOT/'reports/canonical_cache_benchmark.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report))
