"""Read-only CPU audit of frozen development features and capped-recall evidence.

Run on node2 with POLARS_MAX_THREADS=1. Never reads competition test labels.
Ranks here belong to the saved L2-window experiment, not the original FP prefilter.
"""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
import polars as pl

p = argparse.ArgumentParser(description=__doc__)
p.add_argument('--features', type=Path, required=True)
p.add_argument('--dump', type=Path, required=True)
p.add_argument('--ranks', type=Path, required=True)
p.add_argument('--out', type=Path, required=True)
a = p.parse_args()
features = pl.read_parquet(a.features).filter(pl.col('cohort') == 'R3DEV')
dump = (pl.read_parquet(a.dump).rename({'molecule_id': '_group'})
        .sort(['_group', 'baseline', 'cand_key'], descending=[False, True, False])
        .with_columns(pl.col('cand_key').cum_count().over('_group').cast(pl.Float32).alias('baseline_rank'),
                      (pl.col('baseline').max().over('_group')-pl.col('baseline')).cast(pl.Float32).alias('baseline_gap')))
names = ['baseline_rank','baseline_gap','dmax','mass_error_ppm','dmargin','n_hit05','n_hit07',
         'emax','library','analog','fp_mlp','v2_int12w','v2_precision','v2_parsimony',
         'tpsa','hbd','hba','rings','heavy','expansion','coconut']
joined = features.select('_group','cand_key','cls',*names).join(
    dump.select('_group','cand_key',*names), on=['_group','cand_key'], how='left', suffix='_run',validate='1:1')
parity = {}
for cls in sorted(joined['cls'].unique().to_list()):
    part = joined.filter(pl.col('cls') == cls)
    differences = {}
    for col in names:
        lhs, rhs = part[col].cast(pl.Float64).to_numpy(),part[col+'_run'].cast(pl.Float64).to_numpy()
        equal = np.isclose(lhs,rhs,rtol=1e-5,atol=1e-6,equal_nan=True)
        finite = np.isfinite(lhs)&np.isfinite(rhs)
        if not equal.all():
            differences[col]={'different_rows':int((~equal).sum()),'rows':part.height,
                'max_abs_finite_delta':float(np.max(np.abs(lhs[finite]-rhs[finite]))) if finite.any() else None}
    parity[cls]={'matched_shortlist_rows':part.height,'differences':differences}
ranks=pl.read_parquet(a.ranks)
rr=ranks['r_l2'].to_list()
counts={str(k):sum(r is not None and 1<=r<=k for r in rr) for k in [25,100,300,600]}
record={'scope':'existing R3DEV feature parity and saved fold0 L2-window diagnostics',
 'official_score':None,'target_expected_official_score':0.50,'target_supported':False,
 'feature_parity':parity,'l2_window':{'queries':len(rr),'retained_truth_at_k':counts,
 'additional_truth_300_to_600':counts['600']-counts['300'],
 'above_600_but_in_pool':sum(r is not None and r>600 for r in rr),
 'mrr25':sum(1/r for r in rr if r is not None and 1<=r<=25)/len(rr),
 'prewindow_count_truncated_queries':ranks.filter(pl.col('n_pc_raw')>pl.col('n_pc')).height,
 'limits':['Not a measurement of legacy FPNet top300/top600 selection.',
 'No per-candidate trace for 75 quota or 30k prefilter: causal losses unknown.',
 'Known training-distribution selection bias; cannot forecast hidden LB.',
 'Lock-only MRR 0.120 is a score contribution, not a measured locked-query fraction.']},
 'input_sha256':{name:hashlib.sha256(path.read_bytes()).hexdigest() for name,path in
                 [('features',a.features),('dump',a.dump),('ranks',a.ranks)]}}
a.out.parent.mkdir(parents=True,exist_ok=True)
a.out.write_text(json.dumps(record,indent=2)+'\n')
print(json.dumps(record,indent=2))
