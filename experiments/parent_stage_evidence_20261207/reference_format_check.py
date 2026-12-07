"""Remote CPU integration check on the real parent schema, not a new model."""
from pathlib import Path
import hashlib,json
import polars as pl
from measure import compare,digest
assert not str(Path.cwd()).startswith('/Users/')
p=Path('/media/knight2/claude-data/knight1/arm_deploy_20261206/v39aa_v2_out/e5_dump.parquet')
expected='1cb76e5c1f6e149594ed3d38db6b5807f0c2ad6deecbd509347e7f2b8f6556b0';assert digest(p)==expected
f=pl.read_parquet(p);same=compare(f,f)
assert same['status']=='PASS' and same['max_abs_score_error']==0.
mid=f['molecule_id'][0];ci=f['ci'][0]
changed=f.with_columns(pl.when((pl.col('molecule_id')==mid)&(pl.col('ci')==ci)).then(pl.col('prod')+.001).otherwise(pl.col('prod')).alias('prod'))
bad=compare(f,changed)
assert bad['status']=='FAIL' and .00099<bad['feature_max_abs']['prod']<.00101
assert all(v==0. for k,v in bad['feature_max_abs'].items() if k!='prod')
r={'status':'PASS','kind':'reference schema and injected negative control only','reference_sha256':expected,
 'reference_rows':f.height,'features_checked':len(same['features_checked']),
 'self_comparison_max_abs':same['max_abs_score_error'],'injected_error_detected':bad['feature_max_abs']['prod'],
 'new_candidate_measured':False,'quality_measured':False,'gpu_used':False,
 'source_sha256':{n:digest(n) for n in ['measure.py','reference_format_check.py']}}
Path('reference_format_check_report.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r))
