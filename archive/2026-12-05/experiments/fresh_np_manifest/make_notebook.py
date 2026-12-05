"""Generate a pinned Kaggle notebook for metadata-only NP selection."""
from pathlib import Path
import ast
import json

here = Path(__file__).resolve().parent
root = here.parents[1]
template = root / 'experiments/audit_20261119/kaggle/casmi26-audit-v4-popdev'
v4_eval = root / 'experiments/audit_20261119/kaggle/casmi26-audit-v4-np-eval/notebook.ipynb'
target = here / 'kaggle/casmi26-fresh-np-manifest'
target.mkdir(parents=True, exist_ok=True)
j = json.loads((template / 'notebook.ipynb').read_text())
j['cells'][0]['source'] = ['# CASMI26: fresh NP manifest, metadata only, no scores\n']
src = (here / 'select.py').read_text()
j['cells'].insert(2, {
    'cell_type': 'code', 'execution_count': None, 'metadata': {}, 'outputs': [],
    'source': ["(PROJECT/'fresh_np_select.py').write_text(" + repr(src) + ")\n"],
})
ref = json.loads(v4_eval.read_text())
code = ''.join(ref['cells'][1]['source'])
audit = next(json.loads(n.value) for n in ast.walk(ast.parse(code))
             if isinstance(n, ast.Constant) and isinstance(n.value, str)
             and n.value.startswith('["AQCHWTWZEMGIFD"'))
assert len(audit) == 120
j['cells'][3]['source'] = ["""
TRAIN=next(INPUT.rglob('train.parquet'))
TEST=next(INPUT.rglob('test.parquet'))
ASSETS=next(INPUT.rglob('coconut_catalog.parquet')).parent
V4IDS=next(INPUT.rglob('v4_identities.json'))
RANKTRAIN=next(p.parent for p in INPUT.rglob('summary_train.parquet'))
VAL=next(INPUT.rglob('validation_manifest.parquet'))
AUDIT_KEYS=""" + repr(json.dumps(audit)) + """
args=['--train',str(TRAIN),'--test',str(TEST),'--assets',str(ASSETS),
      '--v4-ids',str(V4IDS),'--ranker-train',str(RANKTRAIN),
      '--validation-manifest',str(VAL),'--audit-keys-json',AUDIT_KEYS,
      '--out',str(OUT)]
subprocess.run([sys.executable,str(PROJECT/'isolated_catalog_runtime.py'),
                '--worker',str(PROJECT/'fresh_np_select.py'),
                '--pinned',str(PINNED),'--extra-packages-json','["scipy"]',
                '--timeout-seconds','6000','--args-json',json.dumps(args)],
               check=True,timeout=6300)
(OUT/'source_manifest.json').write_text(json.dumps({
    p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in PROJECT.glob('*.py')
},indent=2))
"""]
(target / 'notebook.ipynb').write_text(json.dumps(j, indent=1))
m = json.loads((template / 'kernel-metadata.json').read_text())
m['id'] = 'develuse/casmi26-fresh-np-manifest'
m['title'] = 'casmi26 fresh np manifest'
m['kernel_sources'] += [
    'develuse/casmi26-v4-identity-list',
    'develuse/casmi26-audit-v4-np-train'
]
(target / 'kernel-metadata.json').write_text(json.dumps(m, indent=2))
