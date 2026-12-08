"""Remote CPU: chemical mass contracts, truth retention, cached smoke replay."""
import json
import math
import sys
from pathlib import Path
sys.modules['pandas'] = None
import polars as pl
from rdkit import Chem, rdBase
from rdkit.Chem import rdMolDescriptors
import mass_guard as mg

assert rdBase.rdkitVersion == '2026.03.3'
checks = {}
neutral = rdMolDescriptors.CalcExactMolWt(Chem.MolFromSmiles('CCO'))
for name,(z,delta) in mg.ADDUCTS.items():
    obs=mg.query_observations([{'adduct':name,'precursor_mz':(neutral+delta)/z}])
    checks['adduct_'+name] = mg.candidate_state('CCO',obs)[0] == 'compatible'
obs=mg.query_observations([{'adduct':'[M+H]+','precursor_mz':neutral+mg.PROTON}])
checks['obvious_conflict'] = mg.candidate_state('CCCCCCCC',obs)[0] == 'conflict'
checks['charged_unknown'] = mg.candidate_state('[N+](C)(C)(C)C',obs)[0] == 'unknown'
checks['salt_unknown'] = mg.candidate_state('CCO.[Na+]',obs)[0] == 'unknown'
checks['unknown_adduct_retained'] = mg.query_observations([{'adduct':'?','precursor_mz':100.}]) is None
checks['missing_metadata_retained'] = mg.query_observations([{'adduct':'[M+H]+','precursor_mz':None}]) is None
checks['inconsistent_views_unknown'] = mg.query_observations([{'adduct':'[M+H]+','precursor_mz':100.},{'adduct':'[M-H]-','precursor_mz':200.}]) is None
isotope=mg.query_observations([{'adduct':'[M+H]+','precursor_mz':neutral+mg.PROTON+mg.ISOTOPE_STEP}])
checks['isotope_unknown'] = mg.candidate_state('CCO',isotope)[0] == 'unknown'
original=['CCCCCCCC','CCO','[N+](C)(C)(C)C']
ordered,states=mg.reorder(original,obs)
checks['reorders_conflict_only'] = ordered == ['CCO','[N+](C)(C)(C)C','CCCCCCCC']
checks['exact_pool_preserved'] = sorted(original)==sorted(ordered)
rich=['N[C@@H](C)C(=O)O','N[C@H](C)C(=O)O','[13CH3]CO','CCO']
ordered,_=mg.reorder(rich,obs)
checks['stereo_and_isotope_strings_preserved'] = sorted(rich)==sorted(ordered)
checks['unknown_query_is_noop'] = mg.reorder(original,None)[0] == original

train=pl.read_parquet('/home/knight2/casmi26/data/train.parquet',columns=['normalized_smiles','adduct','precursor_mz']).head(20000)
retention={'rows':train.height,'compatible':0,'unknown':0,'conflict':0,'examples':[]}
for row in train.iter_rows(named=True):
    state,error=mg.candidate_state(row['normalized_smiles'],mg.query_observations([row]))
    retention[state]+=1
    if state=='conflict' and len(retention['examples'])<8:retention['examples'].append({'adduct':row['adduct'],'precursor_mz':row['precursor_mz'],'min_abs_ppm':error})
report={'checks':checks,'all_contracts_pass':all(checks.values()),'contract_count':len(checks),
        'labelled_train_mass_check':retention,'code_sha256':mg.sha(mg.__file__),
        'gpu_used':False,'quality_measured':False,'train_mass_check_is_not_ranking_validation':True}
Path('cpu_report.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2));assert report['all_contracts_pass']
