"""Remote metadata-only NP inventory. Raw keys are not a metric-alias certificate."""
from pathlib import Path
import json, hashlib, time
import polars as pl

def main():
    start=time.monotonic(); inp=Path('/kaggle/input'); out=Path('/kaggle/working')
    train=next(inp.rglob('train.parquet')); cat=next(inp.rglob('coconut_catalog.parquet'))
    exclusions=next(inp.rglob('fpnet_excluded_identities.json'))
    keys=json.loads(exclusions.read_text())
    meta=pl.scan_parquet(train).select('inchikey14','ingest_lib').unique().collect()
    coconut=pl.scan_parquet(cat).select(pl.col('raw_key').alias('inchikey14')).unique().collect()
    np=meta.join(coconut,on='inchikey14',how='inner').with_columns(
        pl.col('inchikey14').is_in(keys).alias('excluded_from_fpnet'))
    sources=np.group_by('ingest_lib').agg(pl.col('inchikey14').n_unique().alias('np_raw_identities'),
        pl.col('inchikey14').filter(pl.col('excluded_from_fpnet')).n_unique().alias('excluded_from_fpnet')).sort('np_raw_identities',descending=True)
    target=np.filter(pl.col('ingest_lib').str.to_lowercase().str.contains('riken|gnps|massbank|mona'))
    target.select('inchikey14','ingest_lib','excluded_from_fpnet').write_parquet(out/'np_raw_inventory.parquet')
    report={'scope':'raw-key metadata inventory only; no predictions or accuracy',
        'seconds':time.monotonic()-start,'train_raw_identities':meta['inchikey14'].n_unique(),
        'coconut_raw_identities':coconut.height,'np_raw_overlap':np['inchikey14'].n_unique(),
        'target_source_raw_ids':target['inchikey14'].n_unique(),
        'target_source_ids_excluded_from_fpnet':target.filter(pl.col('excluded_from_fpnet'))['inchikey14'].n_unique(),
        'sources':sources.to_dicts(),'exclusion_sha256':hashlib.sha256(exclusions.read_bytes()).hexdigest(),
        'proven_unseen_identities':None,'metric_alias_check_complete':False,
        'caveats':['Raw key joins can miss tautomer aliases.','Not excluded means possible training OR model-selection exposure, not proof of a gradient update.','Exclusion from FPNet alone does not establish fresh independent holdout status.','COCONUT inclusion biases this inventory toward catalogue-covered molecules.']}
    (out/'np_inventory_report.json').write_text(json.dumps(report,indent=2));print(json.dumps(report))
if __name__=='__main__':main()
