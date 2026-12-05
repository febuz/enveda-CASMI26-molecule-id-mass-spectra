"""Canonical identity and scaffold exclusion for fresh neural training."""
import hashlib
import polars as pl

VALID_SPLITS={'TRAIN','CONSUMED','CONFIRM_RESERVED','DEV_RESERVED','QUARANTINE'}

def strict_training_rows(meta, mapping, manifest):
    if set(manifest['split'].unique().to_list())-VALID_SPLITS:
        raise ValueError('Unknown manifest split')
    if manifest['metric_key'].null_count() or manifest['metric_key'].n_unique()!=manifest.height:
        raise ValueError('Manifest identity missing or duplicated')
    if mapping['normalized_smiles'].null_count() or mapping['normalized_smiles'].n_unique()!=mapping.height:
        raise ValueError('Normalization mapping missing or duplicated')
    reserved=manifest.filter(pl.col('split').is_in(['CONFIRM_RESERVED','DEV_RESERVED']))
    if not reserved.height:raise ValueError('No reserved identities')
    if manifest['scaffold'].null_count():raise ValueError('Missing scaffold')
    blocked_scaffolds=reserved['scaffold'].unique().to_list()
    eligible=manifest.filter(pl.col('split').is_in(['TRAIN','CONSUMED']) & ~pl.col('scaffold').is_in(blocked_scaffolds))
    valid_map=mapping.filter(pl.col('metric_key').is_not_null()).select('normalized_smiles','metric_key')
    result=(meta.rename({'inchikey14':'raw_inchikey14'}).join(valid_map,on='normalized_smiles',how='inner')
        .join(eligible.select('metric_key','scaffold'),on='metric_key',how='inner')
        .rename({'metric_key':'inchikey14'}))
    if not result.height:raise ValueError('No eligible training rows')
    if result['row_id'].n_unique()!=result.height:raise ValueError('Mapping multiplied spectrum rows')
    if set(result['scaffold']) & set(blocked_scaffolds):raise AssertionError('Scaffold leakage')
    if set(result['inchikey14']) & set(reserved['metric_key']):raise AssertionError('Identity leakage')
    # Inner early-stopping validation uses a fixed scaffold rule, never the reservations.
    val_scaffolds={s for s in result['scaffold'].unique() if int(hashlib.sha256(('np-inner-v1|'+s).encode()).hexdigest()[:16],16)%10==0}
    val_ids=set(result.filter(pl.col('scaffold').is_in(list(val_scaffolds)))['inchikey14'])
    excluded_raw=sorted(set(meta['inchikey14'].drop_nulls())-set(result['raw_inchikey14']))
    report={'protocol':'canonical_alias_and_scaffold_exclusion_v1','input_rows':meta.height,'eligible_rows':result.height,
        'reserved_identities':reserved.height,'reserved_scaffolds':len(blocked_scaffolds),
        'retained_identities':result['inchikey14'].n_unique(),'inner_validation_identities':len(val_ids),
        'reserved_identity_overlap':0,'reserved_scaffold_overlap':0,
        'confirmation_scored':False,'historical_exposure_reconciliation':'provisional; external ledger still required'}
    return result,val_ids,excluded_raw,report
