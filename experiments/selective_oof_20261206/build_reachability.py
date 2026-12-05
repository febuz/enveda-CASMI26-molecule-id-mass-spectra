"""Package the frozen reachability audit in an isolated Kaggle CPU runtime."""
import hashlib
import json
from pathlib import Path

here = Path(__file__).resolve().parent
source = (here / 'reachability.py').read_text()
source_sha = hashlib.sha256(source.encode()).hexdigest()
setup = r'''
import importlib.util, pathlib, subprocess, sys, venv
env = pathlib.Path('/tmp/casmi_reachability_env')
venv.EnvBuilder(with_pip=False).create(env)
python = str(env/'bin/python')
site = subprocess.check_output([python, '-c', 'import site;print(site.getsitepackages()[0])'], text=True).strip()
subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', '--target', site,
                'numpy==2.2.6', 'polars==1.35.2', 'pyarrow==21.0.0', 'rdkit==2026.03.3'], check=True)
subprocess.run([python, '-c', "import importlib.util; assert importlib.util.find_spec('pandas') is None"], check=True)
worker = pathlib.Path('/tmp/casmi_reachability_worker.py')
worker.write_text(SOURCE, encoding='utf-8')
subprocess.run([python, str(worker)], check=True, timeout=3600)
'''
out = here / 'kaggle' / 'casmi26-reachability-dev-20261206'
out.mkdir(parents=True, exist_ok=True)
nb = {'nbformat': 4, 'nbformat_minor': 5,
      'metadata': {'kernelspec': {'display_name': 'Python 3', 'language': 'python', 'name': 'python3'}},
      'cells': [{'cell_type': 'markdown', 'metadata': {}, 'source': '# Candidate reachability: DEV only\nNo holdout evaluation or competition submission.'},
                {'cell_type': 'code', 'metadata': {}, 'execution_count': None, 'outputs': [], 'source': 'SOURCE='+repr(source)+'\n'+setup}]}
(out/'notebook.ipynb').write_text(json.dumps(nb, indent=1)+'\n')
meta = {'id': 'develuse/casmi26-reachability-dev-20261206', 'title': 'CASMI26 Reachability DEV 20261206',
        'code_file': 'notebook.ipynb', 'language': 'python', 'kernel_type': 'notebook', 'is_private': True,
        'enable_gpu': False, 'enable_internet': True, 'dataset_sources': [],
        'competition_sources': [], 'kernel_sources': ['develuse/casmi26-own-fp-prepare-20261204']}
(out/'kernel-metadata.json').write_text(json.dumps(meta, indent=2)+'\n')
manifest = {'source_sha256': source_sha, 'source_commit': '5f54c2b',
            'notebook_sha256': hashlib.sha256((out/'notebook.ipynb').read_bytes()).hexdigest(),
            'purpose': 'exploratory DEV candidate window audit', 'official_submission': False}
(out/'build_manifest.json').write_text(json.dumps(manifest, indent=2)+'\n')
print(json.dumps(manifest))
