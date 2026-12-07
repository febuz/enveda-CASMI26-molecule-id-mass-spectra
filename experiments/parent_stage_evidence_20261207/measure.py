"""Measured parent-stage equality. Never establishes a ranking-quality gain."""
import argparse,hashlib,json
from pathlib import Path
import numpy as np
import polars as pl


def digest(path):
    with Path(path).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()


def compare(reference,candidate,atol=1e-6):
    keys=['molecule_id','ci'];identity=['cand_key','cand_smiles','output_smiles','expansion']
    required=keys+identity+['_e5','baseline','prod']
    for frame in [reference,candidate]:
        if set(required)-set(frame.columns):raise ValueError('missing parent dump columns')
        if frame.height==0:raise ValueError('empty parent dump')
        if frame.select(pl.struct(keys).n_unique()).item()!=frame.height:raise ValueError('duplicate parent pairs')
    numeric=sorted(c for c,t in reference.schema.items() if t.is_numeric() and c not in keys)
    if set(numeric)-set(candidate.columns):raise ValueError('candidate missing reference numeric features')
    cols=identity+numeric
    a=reference.select(keys+cols).with_columns(pl.lit(True).alias('_reference_present'))
    b=candidate.select(keys+cols).rename({c:c+'__candidate' for c in cols}).with_columns(pl.lit(True).alias('_candidate_present'))
    joined=a.join(b,on=keys,how='full',coalesce=True,validate='1:1')
    missing=joined.filter(pl.col('_reference_present').is_null()|pl.col('_candidate_present').is_null()).height
    paired=joined.filter(pl.col('_reference_present').is_not_null()&pl.col('_candidate_present').is_not_null())
    identities={c:paired.filter(~pl.col(c).eq_missing(pl.col(c+'__candidate'))).height for c in identity}
    errors={};nulls=0;infinite=0
    for c in numeric:
        x=paired[c].to_numpy().astype(float);y=paired[c+'__candidate'].to_numpy().astype(float)
        nulls+=int((np.isnan(x)!=np.isnan(y)).sum());infinite+=int((np.isinf(x)|np.isinf(y)).sum())
        valid=np.isfinite(x)&np.isfinite(y)
        errors[c]=float(np.max(np.abs(x[valid]-y[valid]))) if valid.any() else 0.
    maximum=max(errors.values(),default=0.)
    passed=bool(paired.height and not missing and not nulls and not infinite and not any(identities.values()) and maximum<=atol)
    return {'status':'PASS' if passed else 'FAIL','scope':'measured_parent_frame_equivalence_only',
        'reference_rows':reference.height,'candidate_rows':candidate.height,'paired_candidates':paired.height,
        'missing_pairs':missing,'duplicate_pairs':0,'missing_value_mismatches':nulls,'infinite_values':infinite,
        'identity_mismatches':identities,'max_abs_score_error':maximum,'feature_max_abs':errors,
        'features_checked':numeric,'atol':atol,'quality_measured':False,'promotion_allowed':False,
        'input_asset_bindings_unchanged':None,
        'asset_binding_reason':'Separate versioned consumed-input receipts still required; not inferred from equal sample predictions.'}


def main():
    p=argparse.ArgumentParser();p.add_argument('--reference',type=Path,required=True);p.add_argument('--candidate',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    assert not str(Path.cwd()).startswith('/Users/')
    r=compare(pl.read_parquet(a.reference),pl.read_parquet(a.candidate))
    r.update(reference_sha256=digest(a.reference),candidate_sha256=digest(a.candidate),source_sha256=digest(__file__),gpu_used=False)
    a.out.write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r))


if __name__=='__main__':main()
