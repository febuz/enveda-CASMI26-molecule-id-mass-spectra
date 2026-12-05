"""Fixed-pool, label-blind five-module reranking contract. No model training."""
import itertools
import polars as pl
MODULES=('M1','M2','M3','M4','M5')
BASE={'query_id','candidate_key','v17_score','v17_rank'}
EVIDENCE={'query_id','candidate_key','module_id','relation_id','family_id','source_id','raw_score','confidence'}

def all_masks():
    return [''.join(bits) for bits in itertools.product('01',repeat=5)]

def _exact_columns(frame,allowed):
    if set(frame.columns)!=allowed:raise ValueError('Unexpected or missing columns; labels are forbidden in feature inputs')
    if frame.select(pl.any_horizontal(pl.all().is_null()).any()).item():raise ValueError('Null feature records')

def validate_baseline(base):
    _exact_columns(base,BASE)
    if base.height==0:raise ValueError('Empty baseline')
    if base.select(pl.struct('query_id','candidate_key').n_unique()).item()!=base.height:raise ValueError('Duplicate baseline candidate')
    if not base['v17_score'].is_finite().all():raise ValueError('Nonfinite baseline score')
    if base.schema['v17_rank'] not in (pl.Int32,pl.Int64,pl.UInt32,pl.UInt64):raise ValueError('Integer ranks required')
    for group in base.partition_by('query_id'):
        if sorted(group['v17_rank'].to_list())!=list(range(1,group.height+1)):raise ValueError('Baseline ranks must be a complete permutation')

def rerank(base,evidence,mask,weights):
    validate_baseline(base)
    if mask not in all_masks():raise ValueError('Expected five binary M1..M5 switches')
    active=[m for m,bit in zip(MODULES,mask) if bit=='1']
    for module in active:
        if module not in weights or not 0<=float(weights[module])<=1:raise ValueError('Missing or invalid frozen module weight')
    _exact_columns(evidence,EVIDENCE)
    if evidence.height:
        if not set(evidence['module_id']).issubset(MODULES):raise ValueError('Unknown module')
        if not evidence['raw_score'].is_finite().all() or not evidence['confidence'].is_finite().all():raise ValueError('Nonfinite evidence')
        if evidence.filter((pl.col('raw_score').abs()>1)|(pl.col('confidence')<0)|(pl.col('confidence')>1)).height:raise ValueError('Scores/confidence outside fixed bounds')
        if evidence.select('query_id','candidate_key').unique().join(base.select('query_id','candidate_key'),on=['query_id','candidate_key'],how='anti').height:raise ValueError('Candidate expansion forbidden in fixed-pool track')
        inconsistent=evidence.group_by('relation_id').agg(pl.col('family_id').n_unique().alias('families'),pl.col('source_id').n_unique().alias('sources')).filter((pl.col('families')!=1)|(pl.col('sources')!=1))
        if inconsistent.height:raise ValueError('Inconsistent original evidence lineage')
    relevant=evidence.filter(pl.col('module_id').is_in(active))
    # Zero evidence coverage is neutral. It does not certify module implementation.
    if not active or relevant.height==0:
        return base.sort('query_id','v17_rank').with_columns(pl.lit(0.).alias('bio_delta'),pl.col('v17_score').alias('rank_score'),pl.col('v17_rank').alias('rank'))
    weighted=relevant.with_columns((pl.col('raw_score')*pl.col('confidence')*pl.col('module_id').replace_strict(weights,return_dtype=pl.Float64)).alias('contribution'))
    # One evidence family is not summed repeatedly when reused across modules.
    by_module=weighted.group_by('query_id','candidate_key','family_id','module_id').agg(pl.col('contribution').mean())
    by_family=by_module.group_by('query_id','candidate_key','family_id').agg(pl.col('contribution').mean())
    delta=by_family.group_by('query_id','candidate_key').agg(pl.col('contribution').sum().alias('bio_delta'))
    return (base.join(delta,on=['query_id','candidate_key'],how='left').with_columns(pl.col('bio_delta').fill_null(0.))
            .with_columns((pl.col('v17_score')+pl.col('bio_delta')).alias('rank_score'))
            .sort(['query_id','rank_score','v17_rank'],descending=[False,True,False])
            .with_columns(pl.int_range(1,pl.len()+1).over('query_id').alias('rank')))
