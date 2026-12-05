"""Remote functional regressions, not accuracy evaluation or model selection."""
from pathlib import Path
import argparse,hashlib,importlib.util,json,sys,time
assert importlib.util.find_spec('pandas') is None
import numpy as np
import polars as pl
from competition_safe_inference import run,prepare_queries,official_key
from numeric_contract import identity,neutral_mass,ELECTRON
from rdkit import Chem
from rdkit.Chem import rdMolDescriptors

def main():
    p=argparse.ArgumentParser()
    for n in ['test','assets','model','cache','out']:p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args();a.out.mkdir(exist_ok=True);start=time.monotonic();q=pl.read_parquet(a.test)
    ids=sorted(q['molecule_id'].unique().to_list());first=ids[0];second='m_edd5cd' if 'm_edd5cd' in ids else ids[-1]
    rows=[]
    for mid,new in [(first,'0001'),(second,'edge_2')]:
        r=q.filter(pl.col('molecule_id')==mid).select('molecule_id','adduct','ionization_mode','precursor_mz','ms2_mzs','ms2_normalized_intensities').row(0,named=True)
        r['molecule_id']=new;rows.append(r)
    # Leading-zero identifiers, a duplicated acquisition, missing fragments,
    # unsorted peaks and nonfinite/nonpositive noise in an observed acquisition.
    noise=dict(rows[0]);noise['ms2_mzs']=list(reversed(noise['ms2_mzs']))+[float('nan'),-1.,30.]
    noise['ms2_normalized_intensities']=list(reversed(noise['ms2_normalized_intensities']))+[1.,1.,float('inf')]
    rows.append(noise);empty=dict(rows[1]);empty['ms2_mzs']=[];empty['ms2_normalized_intensities']=[];rows.append(empty)
    small=a.out/'two_molecule_fixture.parquet';pl.DataFrame(rows).write_parquet(small)
    prepared,repairs=prepare_queries(small);assert prepared['molecule_id'].n_unique()==2 and repairs
    actual=run(small,a.assets,a.model,a.cache,a.out/'normal',budget_seconds=2400)
    assert actual['molecules']==2 and actual['spectra']==4 and not actual['degraded']
    output=pl.read_csv(a.out/'normal/submission.csv',schema_overrides={'molecule_id':pl.String})
    assert set(output['molecule_id'])=={'0001','edge_2'}
    single=a.out/'one_molecule_fixture.parquet';pl.DataFrame(rows[:1]).write_parquet(single)
    fallback=run(single,a.assets,a.model,a.cache,a.out/'forced_budget',budget_seconds=-1)
    assert fallback['molecules']==1 and fallback['degraded'] and fallback['fallback_molecules']==1
    raw='C[C@H]1C2=NNC3=C2C(=C2C(=O)C4=CC=CC(O)=C4C2=C3O)[C@@H](O)[C@@H]1O'
    feature='CC1=c2[nH][nH]c3c(O)c4c5c(c(O)c4c(c23)C(O)C1O)=CC=CC5=O'
    assert official_key(raw)=='UHHMPMGVFCUUIA' and identity(feature)[0]!='UHHMPMGVFCUUIA'
    m=Chem.MolFromSmiles('CCO');mass=rdMolDescriptors.CalcExactMolWt(m);h=Chem.GetPeriodicTable().GetMostCommonIsotopeMass('H')
    assert abs(neutral_mass((mass+2*h-2*ELECTRON)/2,'[M+2H]2+')-mass)<1e-9
    report={'status':'passed_safe_inference_contract','input_molecule_counts_tested':[1,2],'leading_zero_id_preserved':True,
        'duplicated_acquisition_grouped':True,'empty_spectrum_handled':True,'nonfinite_noise_removed':True,'forced_budget_completion_passed':True,
        'known_tautomer_serialization_regression_reproduced':True,'divalent_adduct_mass_check_passed':True,
        'pandas_imported':'pandas' in sys.modules,'accuracy_measured':False,'hidden_rerun_passed':False,'seconds':time.monotonic()-start}
    (a.out/'safe_contract_report.json').write_text(json.dumps(report,indent=2));print(json.dumps(report),flush=True)
if __name__=='__main__':main()
