"""Package a tiny private CPU check. Does not submit or train any model."""
import ast
import hashlib
import json
from pathlib import Path

BASE = Path(__file__).parent
ROOT = BASE.parents[1]
folder = ROOT/'kaggle'/'casmi26-private-access-interface-smoke'
folder.mkdir(parents=True, exist_ok=True)
source = 'from pathlib import Path\n'
for name in ('private_kaggle_access.py', 'private_access_smoke.py'):
    source += f'Path({name!r}).write_text({(BASE/name).read_text()!r})\n'
source += "exec(compile(Path('private_access_smoke.py').read_text(), 'private_access_smoke.py', 'exec'))\n"
ast.parse(source)
notebook = {
    'nbformat': 4, 'nbformat_minor': 5,
    'metadata': {'kernelspec': {'display_name': 'Python 3', 'language': 'python', 'name': 'python3'}},
    'cells': [
        {'cell_type': 'markdown', 'metadata': {}, 'source': [
            '# CASMI26 private access interface fixtures\n',
            'Offline stubs on Kaggle CPU. No credentials, training, GPU or accuracy claims.\n']},
        {'cell_type': 'code', 'metadata': {}, 'execution_count': None, 'outputs': [], 'source': source.splitlines(True)},
    ],
}
(folder/'notebook.ipynb').write_text(json.dumps(notebook, indent=1))
metadata = {
    'id': 'develuse/casmi26-private-access-interface-smoke',
    'title': 'CASMI26 Private Access Interface Smoke', 'code_file': 'notebook.ipynb',
    'language': 'python', 'kernel_type': 'notebook', 'is_private': True,
    'enable_gpu': False, 'enable_tpu': False, 'enable_internet': False,
    'dataset_sources': [], 'kernel_sources': [], 'competition_sources': [],
}
(folder/'kernel-metadata.json').write_text(json.dumps(metadata, indent=2))
print(json.dumps({'folder': str(folder), 'sha256': hashlib.sha256(source.encode()).hexdigest()}))
