"""Generate DEV-only scaffold performance diagnostic from pinned v4 runtime."""
from pathlib import Path
import json

here = Path(__file__).resolve().parent
root = here.parents[1]
template = root / 'experiments/audit_20261119/kaggle/casmi26-audit-v4-popdev'
target = here / 'kaggle/casmi26-scaffold-performance'
target.mkdir(parents=True, exist_ok=True)
j = json.loads((template / 'notebook.ipynb').read_text())
j['cells'][0]['source'] = [
    '# CASMI26 NP DEV: frozen ranker performance by ring scaffold exposure\n'
]
src = (here / 'performance.py').read_text()
j['cells'].insert(2, {
    'cell_type': 'code', 'execution_count': None, 'metadata': {}, 'outputs': [],
    'source': ["(PROJECT/'scaffold_performance.py').write_text(" + repr(src) + ")\n"],
})
j['cells'][3]['source'] = ["""
SCAFF=next(INPUT.rglob('dev_scaffold_exposure.parquet'))
SCAFF_REPORT=SCAFF.parent/'scaffold_exposure_report.json'
args=['--eval',str(EVAL),'--fp',str(FP),'--rankers',str(RK),
      '--pop',str(POP),'--scaffold',str(SCAFF),
      '--scaffold-report',str(SCAFF_REPORT),'--out',str(OUT)]
subprocess.run([sys.executable,str(PROJECT/'isolated_catalog_runtime.py'),
                '--worker',str(PROJECT/'scaffold_performance.py'),
                '--pinned',str(PINNED),'--extra-packages-json','["scipy","lightgbm"]',
                '--timeout-seconds','6000','--args-json',json.dumps(args)],
               check=True,timeout=6300)
(OUT/'source_manifest.json').write_text(json.dumps({
    p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in PROJECT.glob('*.py')
},indent=2))
"""]
(target / 'notebook.ipynb').write_text(json.dumps(j, indent=1))
m = json.loads((template / 'kernel-metadata.json').read_text())
m['id'] = 'develuse/casmi26-scaffold-performance'
m['title'] = 'casmi26 scaffold performance'
m['kernel_sources'].append('develuse/casmi26-scaffold-exposure')
(target / 'kernel-metadata.json').write_text(json.dumps(m, indent=2))
