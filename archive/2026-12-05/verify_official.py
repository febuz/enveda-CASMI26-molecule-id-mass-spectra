from pathlib import Path
import sys,json
import pandas as pd
ROOT=Path(__file__).parent;sys.path.insert(0,str(ROOT/'src'))
from pipeline import identity
n=json.loads((ROOT/'reports/official_metric/casmi-mean-reciprocal-rank.ipynb').read_text())
source='\n'.join(''.join(c['source']) for c in n['cells'] if c['cell_type']=='code')
# The downloaded source was inspected: definitions/imports only, dependencies
# install only when score() is called and RDKit is missing. Our version is pinned.
official={};exec(compile(source,'official_casmi_metric','exec'),official);official['install_dependencies']()
catalog=pd.read_parquet(ROOT/'assets/training_candidate_catalog.parquet')
samples=catalog.sample(120,random_state=20261114).smiles.tolist()
samples+=['C=C(C)C1CCC2CCC(=O)C=C2C1','C=C(C)[C@@H]1CCC2CCC(=O)C=C2C1','C=C(O)C','CC(=O)C','bad molecule']
for s in samples:
 own=identity(s);expected=official['canonicalize_smiles_to_ik14'](s)
 assert (own[0] if own else None)==expected
solution=pd.DataFrame({'molecule_id':['toy_a','toy_b'],'smiles':['CCO','c1ccccc1']})
submission=pd.DataFrame({'molecule_id':['toy_a','toy_b'],'smiles':['CCO;CC(=O)O','CC(=O)O;c1ccccc1']})
assert official['score'](solution,submission,'molecule_id')==.75
example=pd.read_csv(ROOT/'reports/local_inference/submission.csv')
test=pd.read_parquet('/Users/develuse/Downloads/CASMI2026/test.parquet',columns=['molecule_id'])
assert example.molecule_id.is_unique and set(example.molecule_id)==set(test.molecule_id)
assert example.smiles.notna().all() and example.smiles.str.split(';').map(len).between(1,25).all()
report={'official_identity_comparisons':len(samples),'all_match':True,'toy_mrr_expected_and_observed':.75,
 'example_submission_rows':len(example),'all_ids_exactly_once':True,'guesses_1_to_25':True,
 'metric_identity_duplicates':'zero by assertion in the completed inference run',
 'not_a_leaderboard_score':True}
(ROOT/'reports/official_verification.json').write_text(json.dumps(report,indent=2));print(json.dumps(report))
