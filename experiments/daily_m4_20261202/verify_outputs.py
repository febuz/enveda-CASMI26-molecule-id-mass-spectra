"""Remote independent aggregate readback from saved diagnostic per-identity Parquet."""
import hashlib
import importlib.util
import json
from pathlib import Path
import polars as pl
from rdkit import rdBase
assert rdBase.rdkitVersion == '2026.03.3'
assert importlib.util.find_spec('pandas') is None
base = Path('/mnt/pmem1/casmi26/research_ext/metacyc_20261202')
report = json.loads((base/'prototype_results/report.json').read_text())
p = Path(report['remote_output']['path'])
assert hashlib.sha256(p.read_bytes()).hexdigest() == report['remote_output']['sha256']
f = pl.read_parquet(p)
assert f.height == 8402 == f['metric_key'].n_unique()
assert f['source_id'].n_unique() == f.height and f['full_inchikey'].null_count() == 0
checks = []
for arm in report['arms']:
    for suffix, metric in [('recall10','pathway_recall_at_10'),('first_rr','pathway_first_relevant_rr'),('top1','pathway_top1')]:
        value = f[arm+'_'+suffix].mean()
        assert abs(value - report['arms'][arm][metric]) < 1e-12
        checks.append({'arm':arm,'metric':metric,'recomputed':value})
folds=[]
for item in report['folds']:
    fold=item['fold']
    g=f.filter(pl.col('fold') == fold)
    assert g.height == item['test']
    for key in g['metric_key']:
        assert int(hashlib.sha256(('M4-20261202:'+key).encode()).hexdigest(),16)%5 == fold
    folds.append({'fold':fold,'identities':g.height,'assignment_mismatches':0})
for arm,v in report['paired_centroid_recall10_differences'].items():
    actual=f.select((pl.col('centroid_recall10')-pl.col(arm+'_recall10')).mean()).item()
    assert abs(actual-v['mean']) < 1e-12
sources={}
for name in ['pathway_prototypes.py']:
    p=base/'checkout/experiments/daily_m4_20261202'/name
    sources[name]=hashlib.sha256(p.read_bytes()).hexdigest()
assert sources['pathway_prototypes.py'] == report['code_sha256']
result={'status':'PASS_AGGREGATE_READBACK','checks':checks,'folds':folds,'script_hash_matches':True,'sources':sources,
        'remote_parquet_sha256':report['remote_output']['sha256'],
        'report_sha256':hashlib.sha256((base/'prototype_results/report.json').read_bytes()).hexdigest(),
        'scope':'Separate saved-output aggregate/fold recomputation; not an independent scientific review or refit'}
(base/'verification.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
