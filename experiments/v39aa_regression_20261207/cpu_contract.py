"""Remote CPU regression tests for incumbent preservation and feature parity."""
import json,hashlib
from pathlib import Path
import numpy as np
import polars as pl
from incumbent import full_baseline,incumbent_order,assert_feature_parity
assert not str(Path.cwd()).startswith('/Users/')
checks=[]
e5=np.arange(200,dtype=float);keys=[str(i) for i in range(200)]
base=e5+.1;got=full_baseline(e5,base,keys,{'49':1.,'50':1.},{},.28)
assert got[49]==base[49] and np.isclose(got[50],base[50]+.28)
checks.append('m23_applies_only_to_original_e5_top150')
assert incumbent_order(['A','B'],[1,2],[3,1],True).tolist()==[1,0]
assert incumbent_order(['A','B'],[1,2],[3,1],False).tolist()==[0,1]
checks.extend(['actual_incumbent_pinned','unprotected_arm_order'])
f=pl.DataFrame({'view':['q','q'],'metric_key':['a','b'],'prod':[1.,2.],'fp':[.1,None]})
assert assert_feature_parity(f,f.reverse(),['prod','fp'])['pairs']==2
checks.append('parity_aligns_pairs_and_nulls')
for name,other in [('median_preserving_swap',f.with_columns(pl.Series('prod',[2.,1.]))),
                   ('missing_candidate',f.head(1)),('duplicate_candidate',pl.concat([f,f.head(1)])),
                   ('availability_change',f.with_columns(pl.col('fp').fill_null(0.)))]:
    try:
        assert_feature_parity(f,other,['prod','fp'])
        raise RuntimeError('accepted '+name)
    except ValueError:
        checks.append('reject_'+name)
sha=lambda p:hashlib.file_digest(Path(p).open('rb'),'sha256').hexdigest()
report={'status':'PASS','checks':checks,'gpu_used':False,'quality_measured':False,
        'source_sha256':{p:sha(p) for p in ['incumbent.py','cpu_contract.py']}}
Path('cpu_contract_report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
