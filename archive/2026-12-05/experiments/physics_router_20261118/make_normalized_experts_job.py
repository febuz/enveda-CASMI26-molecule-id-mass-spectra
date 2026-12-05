"""Freeze a fair-loss-scale follow-up, preserving the running v1 source exactly."""
from pathlib import Path
import ast
import hashlib
import json

BASE = Path(__file__).parent
ROOT = BASE.parents[1]
SLUG = 'casmi26-quantum-normalized-experts'
source = (BASE / 'train_physics_experts.py').read_text()
old = """        sub=sub.withColumn('expert_weight',F.col('query_weight') if name=='global' else F.col('query_weight')*(F.lit(.02)+F.lit(.98)*F.col(name)))"""
new = """        # Preserve total query weight, and hence its scale relative to lambdaL2.
        # Count queries once: candidate-rich groups must not dominate this scale.
        local=train
        if fold is not None:local=local.filter(pl.col('fold_id')!=fold)
        if cohort is not None:local=local.filter(pl.col('cohort')!=cohort)
        unique=local.unique(subset=['query_group_id'],maintain_order=True)
        base_weights=unique['query_weight'].to_numpy().astype(float)
        raw_weights=base_weights if name=='global' else base_weights*(.02+.98*unique[name].to_numpy())
        scale=float(base_weights.sum()/raw_weights.sum())
        normalized=raw_weights*scale
        assert np.isfinite(normalized).all() and (normalized>0).all()
        assert np.isclose(normalized.sum(),base_weights.sum(),rtol=1e-12)
        # Uniform gates are exactly the global loss weights, not fourfold regularization.
        uniform=base_weights*(.02+.98*.25)
        uniform*=base_weights.sum()/uniform.sum()
        assert np.allclose(uniform,base_weights,rtol=1e-12,atol=1e-12)
        weighting={'normalization_scale':scale,'query_count':len(base_weights),
            'total_base_weight':float(base_weights.sum()),'total_expert_weight':float(normalized.sum()),
            'effective_queries':float(normalized.sum()**2/(normalized@normalized)),
            'uniform_gate_matches_global':True}
        expression=F.col('query_weight') if name=='global' else F.col('query_weight')*(F.lit(.02)+F.lit(.98)*F.col(name))*F.lit(scale)
        sub=sub.withColumn('expert_weight',expression)"""
assert source.count(old) == 1
source = source.replace(old, new)
source = source.replace("fits.append({'tag':tag,'expert':name,'seconds':time.monotonic()-t})", "fits.append({'tag':tag,'expert':name,'seconds':time.monotonic()-t,**weighting})")
source = source.replace("'classifier_training_identity_overlap':0,", "'classifier_training_identity_overlap':0,'query_weight_scale_preserved':True,")
source = source.replace("'selection':'Positive worst delta", "'selection':'Loss-scale-normalized follow-up fixed before results; consumed exploratory development only. Positive worst delta")
ast.parse(source)
worker = BASE / 'train_normalized_experts.py'
worker.write_text(source)

code = "from pathlib import Path\nimport subprocess,sys,json,hashlib\nPROJECT=Path('/tmp/normalized_experts');PROJECT.mkdir(exist_ok=True)\n"
for name, path in {
    'train_normalized_experts.py': worker,
    'spark_runtime.py': ROOT / 'experiments/advanced_ml_20261116/spark_runtime.py',
}.items():
    text = path.read_text()
    ast.parse(text)
    code += f"(PROJECT/{name!r}).write_text({text!r})\n"
code += """INPUT=Path('/kaggle/input');OUT=Path('/kaggle/working/physics_experts');OUT.mkdir(exist_ok=True)
subprocess.run([sys.executable,str(PROJECT/'spark_runtime.py'),'--backend','synapse','--ablation',str(INPUT),'--out',str(OUT),'--worker','train_normalized_experts.py'],check=True,timeout=1600)
(OUT/'source_manifest.json').write_text(json.dumps({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in PROJECT.glob('*.py')},indent=2))
"""
ast.parse(code)
cells = [
    {'cell_type': 'markdown', 'metadata': {}, 'source': [
        '# Electronic-regime experts: matched training-loss scale\n',
        'A methodology correction fixed before reading expert results. Normalize gated query weights within each training fold/source to the global total weight. This controls their scale relative to fixed L2 regularization. Preserve v1 separately. Global, ring, uniform and permuted gates remain controls. No new confirmation labels; no production promotion.\n',
    ]},
    {'cell_type': 'code', 'metadata': {}, 'execution_count': None, 'outputs': [], 'source': code.splitlines(True)},
]
for cell in cells:
    cell['id'] = hashlib.sha256(''.join(cell['source']).encode()).hexdigest()[:12]
folder = BASE / 'kaggle' / SLUG
folder.mkdir(parents=True, exist_ok=True)
notebook = folder / 'notebook.ipynb'
notebook.write_text(json.dumps({'nbformat': 4, 'nbformat_minor': 5, 'metadata': {'kernelspec': {'name': 'python3', 'language': 'python', 'display_name': 'Python 3'}}, 'cells': cells}, indent=1))
(folder / 'kernel-metadata.json').write_text(json.dumps({
    'id': 'develuse/' + SLUG, 'title': SLUG.replace('-', ' '),
    'code_file': 'notebook.ipynb', 'language': 'python', 'kernel_type': 'notebook',
    'is_private': True, 'enable_gpu': False, 'enable_tpu': False, 'enable_internet': True,
    'dataset_sources': [], 'competition_sources': [],
    'kernel_sources': ['develuse/casmi26-relative-evidence-synapse', 'develuse/casmi26-quantum-regime-classifiers', 'develuse/casmi26-ring-family-training-data'],
}, indent=2))
(BASE / 'normalized_experts_plan.json').write_text(json.dumps({
    'worker_sha256': hashlib.sha256(worker.read_bytes()).hexdigest(),
    'notebook_sha256': hashlib.sha256(notebook.read_bytes()).hexdigest(),
    'reason': 'Preserve total query loss weight relative to fixed lambdaL2; v1 has an approximately fourfold scale confound.',
    'normalization': 'Each expert/fold/source: scale = sum(base query weights) / sum(base query weights * (0.02 + 0.98 * predicted probability)); queries counted once.',
    'uniform_gate_contract': 'All 0.25 probabilities recover the exact global query weights.',
    'quality_parameters_changed': False,
    'new_confirmation_labels_read': False,
    'v1_results_read_at_freeze': False,
    'promotion_allowed': False,
}, indent=2))
print(folder)
