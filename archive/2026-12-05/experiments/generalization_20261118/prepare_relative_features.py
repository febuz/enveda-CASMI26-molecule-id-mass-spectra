"""Relative spectral evidence, no sub-ppm mass or absolute chemistry features."""
from pathlib import Path
import argparse,gc,hashlib,importlib.util,json,sys,time
assert importlib.util.find_spec('pandas') is None
import numpy as np
import polars as pl
from scipy.stats import rankdata
from rdkit import Chem
from rdkit.Chem.MolStandardize import rdMolStandardize

RANKS=['analog','frozen_fusion_score','cut_intensity_coverage','cut_peak_coverage','cut_top10_coverage','cut_match_precision','loss_intensity_coverage','mist_soft_tanimoto','mist_loglik_mean']
ABS=['cut_intensity_coverage','cut_peak_coverage','cut_match_precision','formula_intensity_fraction','mist_available','cut_applicable']
TAUT=rdMolStandardize.TautomerEnumerator()
def official(s):
    m=Chem.MolFromSmiles(s);assert m is not None;Chem.RemoveStereochemistry(m);return Chem.MolToInchiKey(TAUT.Canonicalize(m))[:14]

def main():
    p=argparse.ArgumentParser()
    for n in ['expanded','benchmark','consumed','scores','out']:p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args();a.out.mkdir(exist_ok=True);started=time.monotonic();frames=[];orders={};spot=0;fallback=0;group_id=0
    roles=[('external332',a.expanded/'candidate_panels',a.benchmark/'external_labels.parquet',a.expanded/'baseline_submission.csv','development'),
        ('consumed128',a.consumed/'clean/candidate_panels',a.consumed/'sealed_fresh_labels.parquet',a.consumed/'clean/baseline_submission.csv','confirmation')]
    for cohort,panels,labelfile,basefile,score_role in roles:
        truth=dict(pl.read_parquet(labelfile).select('molecule_id','truth_key').iter_rows());base=dict(pl.read_csv(basefile).select('molecule_id','smiles').iter_rows())
        for path in sorted(panels.glob('*.parquet')):
            g=pl.read_parquet(path);s=pl.read_parquet(a.scores/score_role/'candidate_scores'/path.name);assert g['candidate_key'].equals(s['candidate_key'])
            new=[c for c in s.columns if c not in g.columns];g=g.join(s.select('candidate_key',*new),on='candidate_key',how='left',maintain_order='left')
            mid=path.stem;target=truth[mid];rawmap=dict(g.select('raw_smiles','candidate_key').iter_rows());keys=g['candidate_key'].to_list();basekeys=[]
            for smiles in base[mid].split(';'):
                if smiles in rawmap:k=rawmap[smiles]
                else:k=official(smiles);fallback+=1
                if spot<16:assert k==official(smiles);spot+=1
                basekeys.append(k)
            assert len(basekeys)==len(set(basekeys));orders[mid]=basekeys
            columns={'molecule_id':[mid]*g.height,'candidate_key':keys,'truth_key':[target]*g.height,'label':[int(k==target) for k in keys],
                'cohort':[cohort]*g.height,'query_group_id':[group_id]*g.height,
                'fold_id':[int(hashlib.sha256(target.encode()).hexdigest()[:8],16)%3]*g.height}
            for c in RANKS:
                v=g[c].cast(pl.Float64).fill_nan(0).fill_null(0).to_numpy();valid=np.ones(len(v),bool)
                if c.startswith('mist_'):valid=g['mist_available'].to_numpy().astype(bool)
                out=np.zeros(len(v));out[valid]=1/(10+rankdata(-v[valid],method='average'));columns['r_'+c]=out
            for c in ABS:columns['a_'+c]=g[c].cast(pl.Float64).fill_nan(0).fill_null(0).to_numpy()
            lookup={k:1/(10+i) for i,k in enumerate(basekeys,1)};columns['r_legacy']=np.array([lookup.get(k,0.) for k in keys])
            # Quantized uncertainty: all errors within5ppm are identical.
            columns['mass_bin5']=np.floor(np.minimum(g['mass_error_ppm'].abs().to_numpy(),100)/5)
            f=pl.DataFrame(columns);frames.append(f);group_id+=1;del g,s;gc.collect()
    frame=pl.concat(frames).with_row_index('row_id').with_columns(pl.col('row_id').cast(pl.Int64))
    frame.write_parquet(a.out/'relative_full.parquet',compression='zstd');(a.out/'baseline_key_orders.json').write_text(json.dumps(orders))
    features=['r_'+c for c in RANKS]+['a_'+c for c in ABS]+['r_legacy']
    rows=[]
    for g in frame.partition_by('molecule_id',maintain_order=True):
        if not g['label'].sum():continue
        ids=set(np.flatnonzero(g['label'].to_numpy()))
        for c in ['r_legacy','r_frozen_fusion_score','r_mist_soft_tanimoto']:ids.update(np.argsort(-g[c].to_numpy(),kind='stable')[:256])
        rest=sorted(set(range(g.height))-ids,key=lambda i:hashlib.sha256(g['candidate_key'][i].encode()).digest());ids.update(rest[:max(0,1024-len(ids))]);rows.append(g[sorted(ids)])
    train=pl.concat(rows).sort('query_group_id','row_id');counts=train.group_by('cohort').agg(pl.col('query_group_id').n_unique().alias('groups'))
    weights={r['cohort']:max(counts['groups'])/r['groups'] for r in counts.to_dicts()}
    train=train.with_columns(pl.col('cohort').replace_strict(weights).cast(pl.Float64).alias('query_weight'))
    train.write_parquet(a.out/'relative_training.parquet',compression='zstd')
    report={'status':'prepared_relative_evidence_bridge','candidate_rows':frame.height,'training_rows':train.height,'queries':len(orders),
        'features':features,'variants':{'relative_only':features,'relative_mass_bin5':features+['mass_bin5']},
        'forbidden_continuous_features':['mass_error_ppm','formula_mass_error_da','mass','logp','coconut','tpsa','fp_density'],
        'baseline_identity_cache_fallbacks':fallback,'independent_raw_identity_checks':spot,'new_locked_data_mounted':False,
        'pandas_imported':'pandas' in sys.modules,'seconds':time.monotonic()-started}
    (a.out/'relative_preparation_report.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2),flush=True)

if __name__=='__main__':main()
