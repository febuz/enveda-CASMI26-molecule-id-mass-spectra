"""Make the private offline Kaggle audit with the v4 pinned runtime."""
from pathlib import Path
import json

here = Path(__file__).resolve().parent
root = here.parents[1]
template = root / 'experiments/audit_20261119/kaggle/casmi26-audit-v4-popdev'
target = here / 'kaggle/casmi26-pubchem-coverage'
target.mkdir(parents=True, exist_ok=True)
j = json.loads((template / 'notebook.ipynb').read_text())
j['cells'][0]['source'] = [
    '# CASMI26: PubChem mass-window coverage, NP DEV only\n'
]
src = (here / 'audit.py').read_text()
j['cells'].insert(2, {
    'cell_type': 'code', 'execution_count': None, 'metadata': {}, 'outputs': [],
    'source': ["(PROJECT/'pubchem_coverage.py').write_text(" + repr(src) + ")\n"],
})
j['cells'][3]['source'] = ["""
PUBCHEM=next(INPUT.rglob('pc_mass.npy')).parents[1]
TRAIN=next(INPUT.rglob('train.parquet'))
args=['--eval',str(EVAL),'--pubchem',str(PUBCHEM),
      '--train',str(TRAIN),'--out',str(OUT)]
subprocess.run([sys.executable,str(PROJECT/'isolated_catalog_runtime.py'),
                '--worker',str(PROJECT/'pubchem_coverage.py'),
                '--pinned',str(PINNED),'--extra-packages-json','["scipy"]',
                '--timeout-seconds','6000','--args-json',json.dumps(args)],
               check=True,timeout=6300)
(OUT/'source_manifest.json').write_text(json.dumps({
    p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in PROJECT.glob('*.py')
},indent=2))
"""]
(target / 'notebook.ipynb').write_text(json.dumps(j, indent=1))
m = json.loads((template / 'kernel-metadata.json').read_text())
m['id'] = 'develuse/casmi26-pubchem-coverage'
m['title'] = 'casmi26 pubchem coverage'
# The inherited setup cell resolves the fp/ranker reports before the worker
# runs, so keep its three original kernel sources mounted.
(target / 'kernel-metadata.json').write_text(json.dumps(m, indent=2))
