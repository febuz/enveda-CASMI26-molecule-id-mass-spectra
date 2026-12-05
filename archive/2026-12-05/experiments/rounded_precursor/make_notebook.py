"""Build the offline CPU diagnostic with the fresh DEV panel's exact runtime."""
import ast
import json
from pathlib import Path

here = Path(__file__).resolve().parent
root = here.parents[1]
template = root / 'experiments/fresh_np_manifest/kaggle/casmi26-fresh-np-dev-shard-0'
slug = 'casmi26-rounded-precursor'
target = here / 'kaggle' / slug
target.mkdir(parents=True, exist_ok=True)
nb = json.loads((template / 'notebook.ipynb').read_text())
nb['cells'][0]['source'] = ['# Rounded precursor mass and candidate coverage\n',
    'One fixed experiment on 1,000 development identities. The removed and recovered structures are scored after retrieval.']
setup = nb['cells'][1]['source']
for name, source in [('competition_safe_inference.py',root / 'experiments/generalization_20261118/competition_safe_inference.py'),
                     ('audit.py',here / 'audit.py')]:
    setup.append(f"(PROJECT/{name!r}).write_text({source.read_text()!r})\n")
run = nb['cells'][2]['source']
launcher = next(line for line in run if line.startswith('subprocess.run('))
run[:] = ["args=['--train',str(TRAIN),'--test',str(TEST),'--model',str(MODEL),'--assets',str(ASSETS),'--cache',str(CACHE),'--manifest',str(next(INPUT.rglob('fresh_np_manifest.parquet'))),'--out',str(OUT)]\n",
          launcher.replace("PROJECT/'harness_v4.py'", "PROJECT/'audit.py'"), run[-1]]
for cell in nb['cells']:
    if cell['cell_type'] == 'code':
        ast.parse(''.join(cell['source']))
(target / 'notebook.ipynb').write_text(json.dumps(nb, indent=1))
meta = json.loads((template / 'kernel-metadata.json').read_text())
meta.update(id='develuse/' + slug, title='CASMI26 rounded precursor')
(target / 'kernel-metadata.json').write_text(json.dumps(meta, indent=2))
