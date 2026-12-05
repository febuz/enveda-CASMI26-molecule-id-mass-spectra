"""Clone the popdev Kaggle runtime/dependencies, changing only the worker."""
from pathlib import Path
import json

here = Path(__file__).resolve().parent
root = here.parents[1]
template = root / 'experiments/audit_20261119/kaggle/casmi26-audit-v4-popdev'
target = here / 'kaggle/casmi26-rfp-fragment-dev'
target.mkdir(parents=True, exist_ok=True)
j = json.loads((template / 'notebook.ipynb').read_text())
j['cells'][0]['source'] = [
    '# CASMI26 NP DEV: R+fp x popularity x frozen fragment attribution\n'
]
src = (here / 'audit.py').read_text()
cell = {
    'cell_type': 'code', 'execution_count': None, 'metadata': {}, 'outputs': [],
    'source': ["(PROJECT/'rfp_fragment_dev.py').write_text(" + repr(src) + ")\n"],
}
j['cells'].insert(2, cell)
j['cells'][3]['source'] = [
    s.replace('pop_on_ranker_dev.py', 'rfp_fragment_dev.py')
    for s in j['cells'][3]['source']
]
(target / 'notebook.ipynb').write_text(json.dumps(j, indent=1))
m = json.loads((template / 'kernel-metadata.json').read_text())
m['id'] = 'develuse/casmi26-rfp-fragment-dev'
m['title'] = 'casmi26 rfp fragment dev'
(target / 'kernel-metadata.json').write_text(json.dumps(m, indent=2))
