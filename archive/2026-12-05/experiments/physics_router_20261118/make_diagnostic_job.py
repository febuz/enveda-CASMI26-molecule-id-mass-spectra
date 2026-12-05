from pathlib import Path
import ast
import hashlib
import json

BASE = Path(__file__).parent
ROOT = BASE.parents[1]
SLUG = 'casmi26-quantum-size-diagnostic'
code = "from pathlib import Path\nimport subprocess,sys,json,hashlib\nPROJECT=Path('/tmp/quantum_diagnostic');PROJECT.mkdir(exist_ok=True)\n"
for name, path in {
    'diagnose_quantum_gates.py': BASE / 'diagnose_quantum_gates.py',
    'train_ring_router.py': ROOT / 'experiments/generalization_20261118/train_ring_router.py',
    'spark_runtime.py': ROOT / 'experiments/advanced_ml_20261116/spark_runtime.py',
}.items():
    source = path.read_text()
    ast.parse(source)
    code += f"(PROJECT/{name!r}).write_text({source!r})\n"
code += """INPUT=Path('/kaggle/input');OUT=Path('/kaggle/working/quantum_diagnostic');OUT.mkdir(exist_ok=True)
subprocess.run([sys.executable,str(PROJECT/'spark_runtime.py'),'--backend','synapse','--ablation',str(INPUT),'--out',str(OUT),'--worker','diagnose_quantum_gates.py'],check=True,timeout=600)
(OUT/'source_manifest.json').write_text(json.dumps({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in PROJECT.glob('*.py')},indent=2))
"""
ast.parse(code)
cells = [
    {'cell_type': 'markdown', 'metadata': {}, 'source': ['# Does quantum preclassification encode more than molecular size?\n',
        'Compare the frozen classifiers with training priors and a precursor-only control. Report size correlations and scaffold-clustered uncertainty. No model is reselected and no new identification confirmation labels are read. All data stays on Kaggle; no pandas.\n']},
    {'cell_type': 'code', 'metadata': {}, 'execution_count': None, 'outputs': [], 'source': code.splitlines(True)},
]
for cell in cells:
    cell['id'] = hashlib.sha256(''.join(cell['source']).encode()).hexdigest()[:12]
folder = BASE / 'kaggle' / SLUG
folder.mkdir(parents=True, exist_ok=True)
(folder / 'notebook.ipynb').write_text(json.dumps({'nbformat': 4, 'nbformat_minor': 5, 'metadata': {'kernelspec': {'name': 'python3', 'language': 'python', 'display_name': 'Python 3'}}, 'cells': cells}, indent=1))
(folder / 'kernel-metadata.json').write_text(json.dumps({'id': 'develuse/' + SLUG, 'title': SLUG.replace('-', ' '),
    'code_file': 'notebook.ipynb', 'language': 'python', 'kernel_type': 'notebook', 'is_private': True,
    'enable_gpu': False, 'enable_tpu': False, 'enable_internet': True, 'dataset_sources': [], 'competition_sources': [],
    'kernel_sources': ['develuse/casmi26-ion-quantum-labels', 'develuse/casmi26-physics-regime-dreams-t4', 'develuse/casmi26-quantum-regime-classifiers']}, indent=2))
print(folder)
