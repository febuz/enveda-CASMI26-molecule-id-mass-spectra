"""Package a CPU-only frozen-evidence robustness notebook, no locked inputs."""
from pathlib import Path
import ast, datetime, hashlib, json
BASE=Path(__file__).parent
slug='casmi26-forward-channel-robustness'
old=BASE/'kaggle/casmi26-forward-quality-gates'
notebook=json.loads((old/'notebook.ipynb').read_text())
code=''.join(notebook['cells'][1]['source'])
worker=(BASE/'forward_robustness.py').read_text(); ast.parse(worker)
extra=f"(PROJECT/'forward_robustness.py').write_text({worker!r})\n"
extra+=f"(PROJECT/'frozen_primary_forward.json').write_text({(BASE/'frozen_primary_forward.json').read_text()!r})\n"
code=code.replace("INPUT=Path('/kaggle/input');PINNED=PROJECT/'pinned'",extra+"INPUT=Path('/kaggle/input');PINNED=PROJECT/'pinned'")
code=code.replace('/tmp/casmi26-forward-quality-gates','/tmp/'+slug).replace('/kaggle/working/forward_gates','/kaggle/working/forward_stress')
code=code.replace("('out',OUT)]", "('selection',PROJECT/'frozen_primary_forward.json'),('out',OUT)]")
code=code.replace("'--worker',str(PROJECT/'replay_forward_gates.py')","'--worker',str(PROJECT/'forward_robustness.py')")
code=code.replace("'600'","'1100'").replace('timeout=650','timeout=1150')
ast.parse(code)
notebook['cells'][0]['source']=['# Forward-spectrum robustness diagnostics\n',
    'Frozen FIORA quality gate, real development spectra, three reproducible perturbation repeats. No new locked identities or GPU. Retrieval stays fixed: this measures only the added forward channel.\n']
notebook['cells'][1]['source']=code.splitlines(True)
for cell in notebook['cells']: cell['id']=hashlib.sha256(''.join(cell['source']).encode()).hexdigest()[:12]
meta=json.loads((old/'kernel-metadata.json').read_text()); meta['id']='develuse/casmi26-frozen-forward-channel-robustness'; meta['title']='CASMI26 frozen forward channel robustness'
out=BASE/'kaggle'/slug; out.mkdir(exist_ok=True)
(out/'notebook.ipynb').write_text(json.dumps(notebook,indent=1)); (out/'kernel-metadata.json').write_text(json.dumps(meta,indent=2))
(BASE/'forward_robustness_plan.json').write_text(json.dumps({'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
    'worker_sha256':hashlib.sha256(worker.encode()).hexdigest(),'primary_selection_sha256':hashlib.sha256((BASE/'frozen_primary_forward.json').read_bytes()).hexdigest(),
    'development_only':True,'configuration_selection_allowed':False,'new_locked_inputs':False,'seeds':[0,1,2],
    'scenarios':['clean','scale_intensity_100','reverse_peak_order','mass_jitter_2ppm','mass_jitter_10ppm','intensity_noise_sigma025','drop_20pct_peaks','add_5pct_spurious','combined_moderate','combined_severe'],
    'scope':'Forward matching conditional on fixed baseline; not end-to-end robustness or independent generalization.'},indent=2))
print(out)
