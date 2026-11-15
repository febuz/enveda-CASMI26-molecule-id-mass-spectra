"""Summarize inspected source notebooks and licensing evidence, not model tests."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).parent;folder=ROOT/'reports/research';items=[]
sources=[('champs_gcn','https://www.kaggle.com/code/joshxsarah/custom-gcn-10th-place-solution','Earlier CHAMPS competition; molecule-grouped folds and graph inputs. Log-MAE, not CASMI MRR.'),
 ('champs_schnet','https://www.kaggle.com/code/petersk20/schnet-10th-place-solution','Earlier CHAMPS competition; geometry model. CASMI test does not supply the required 3D inputs.'),
 ('candidate_baseline','https://www.kaggle.com/code/rishavae/casmi-2026-20m-candidate-retrieval-baseline','Current competition starter. Per-candidate mass-error indexing bug found; own implementation used.')]
for name,url,notes in sources:
 for path in (folder/name).glob('*.ipynb'):
  d=json.loads(path.read_text());code='\n'.join(''.join(c['source']) for c in d['cells'] if c['cell_type']=='code')
  items.append({'notebook':name,'url':url,'source_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
    'code_sha256':hashlib.sha256(code.encode()).hexdigest(),'code_lines':len(code.splitlines()),
    'code_cells':sum(c['cell_type']=='code' for c in d['cells']),'executed_by_us':False,'review':notes})
(folder/'notebook_review.json').write_text(json.dumps(items,indent=2))
permissions=[]
for topic,summary in [(745604,'DreaMS weights allowed.'),(744338,'MassSpecGym and GLACIER allowed; this does not authorize NIST variants.'),
 (742991,'Models trained on permitted MassSpecGym data are allowed under the stated open-weight conditions.'),
 (746430,'Official FRIGID checkpoints are allowed; original training code and permitted training data must be provided for reproducibility.'),
 (750330,'Open noncommercial external sources are allowed; proprietary NIST data and NIST-derived weights remain prohibited.')]:
 path=folder/f'topic_{topic}.json';d=json.loads(path.read_text())
 host=[c['author'] for c in d['comments'] if c['author'] in ['David Healey','Marie Killian']]
 permissions.append({'topic':topic,'url':d['url'],'source_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
  'host_authors':host or [d['author']],'summary':summary,'paraphrase':True})
(folder/'host_permissions.json').write_text(json.dumps(permissions,indent=2))
print(json.dumps({'notebooks_reviewed':len(items),'host_rulings':len(permissions)}))
