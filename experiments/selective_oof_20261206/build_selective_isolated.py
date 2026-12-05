"""Package the frozen OOF replay in a pandas-free Kaggle CPU runtime."""
import hashlib
import json
from pathlib import Path

here = Path(__file__).resolve().parent
source = (here/'replay.py').read_text()
setup = r'''
import pathlib, subprocess, sys, venv
env = pathlib.Path('/tmp/casmi_selective_isolated_env')
venv.EnvBuilder(with_pip=False).create(env)
python = str(env/'bin/python')
site = subprocess.check_output([python, '-c', 'import site;print(site.getsitepackages()[0])'], text=True).strip()
subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', '--target', site,
                'numpy==2.2.6', 'polars==1.35.2', 'scipy==1.15.3'], check=True)
subprocess.run([python, '-c', "import importlib.util; assert importlib.util.find_spec('pandas') is None"], check=True)
worker = pathlib.Path('/tmp/casmi_selective_isolated_worker.py')
worker.write_text(SOURCE, encoding='utf-8')
subprocess.run([python, str(worker)], check=True, timeout=3600)
'''
out = here/'kaggle'/'casmi26-selective-oof-isolated-20261206'
out.mkdir(parents=True, exist_ok=True)
nb = {'nbformat': 4, 'nbformat_minor': 5,
      'metadata': {'kernelspec': {'display_name': 'Python 3', 'language': 'python', 'name': 'python3'}},
      'cells': [{'cell_type': 'markdown', 'metadata': {}, 'source': '# Frozen selective OOF replay, isolated CPU\nPreviously used DEV only; no class1 or release claim.'},
                {'cell_type': 'code', 'metadata': {}, 'execution_count': None, 'outputs': [], 'source': 'SOURCE='+repr(source)+'\n'+setup}]}
(out/'notebook.ipynb').write_text(json.dumps(nb, indent=1)+'\n')
metadata = {'id': 'develuse/casmi26-selective-oof-isolated-20261206', 'title': 'CASMI26 Selective OOF Isolated 20261206',
            'code_file': 'notebook.ipynb', 'language': 'python', 'kernel_type': 'notebook', 'is_private': True,
            'enable_gpu': False, 'enable_internet': True, 'dataset_sources': ['develuse/casmi26-v35-replay-review-20261201'],
            'competition_sources': [], 'kernel_sources': []}
(out/'kernel-metadata.json').write_text(json.dumps(metadata, indent=2)+'\n')
manifest = {'source_sha256': hashlib.sha256(source.encode()).hexdigest(), 'source_commit': 'fd7367d',
            'notebook_sha256': hashlib.sha256((out/'notebook.ipynb').read_bytes()).hexdigest(),
            'purpose': 'environment-isolated rerun of frozen exploratory DEV replay', 'official_submission': False}
(out/'build_manifest.json').write_text(json.dumps(manifest, indent=2)+'\n')
print(json.dumps(manifest))
