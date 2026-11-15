from pathlib import Path
import json,shutil
ROOT=Path(__file__).parent;A=ROOT/'assets'
selection=json.loads((A/'selection.json').read_text())
if 'holdout_report' in selection:
 (A/'candidate_selection.json').write_text(json.dumps(selection,indent=2))
 (ROOT/'reports/ensemble_selection.json').write_text(json.dumps(selection,indent=2))
(A/'selection.json').write_text(json.dumps({'weights':[1.,0.],'status':'validated retrieval baseline; learned ensemble is an experimental candidate',
 'promotion_gate':'Colab and Kaggle method tests required before promoting learned weights',
 'candidate_selection':'candidate_selection.json','features':selection.get('features',[])},indent=2))
print('OOF-selected ensemble kept as candidate; deployment weights frozen pending platform tests.')
