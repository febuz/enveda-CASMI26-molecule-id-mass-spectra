"""Assemble the proof notebook from the cells folder and the sealed sources (zcode, 05-12, issue #56).

Sealed (one cell, sha256 checked at run time): the frozen contract sources of Codex (1038b61) and engine2_mass.py (the
production neutral-mass functions). Visible and editable: the CONFIG cell and engine2_eval.py, so the owner can read and
change them in the Kaggle editor. CPU only; no training, no holdout, no official submission.
Usage: python build_notebook.py                       -> kaggle/casmi26-engine2-proof-dev/
       python build_notebook.py --run-local ROOT OUTDIR [MODEL_DIR]   -> execute the cells here on a prepared root
"""
from pathlib import Path
import ast, hashlib, json, os, sys, uuid

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OWNED = ROOT/'experiments/own_engine2_recovery_20261205'
SLUG = 'casmi26-engine2-proof-dev'
def _contract_hashes():   # committed by Codex with the CPU contract; moved under archive/ in the December reorganisation
    for candidate in (ROOT/'reports/team_reintegration_20261205/contract_output/engine2_contract_source_hashes.json',
                      ROOT/'archive/2026-12-05/reports/team_reintegration_20261205/contract_output/engine2_contract_source_hashes.json'):
        if candidate.is_file():
            return candidate
    raise FileNotFoundError('engine2_contract_source_hashes.json not found under reports/ or archive/')
CONTRACT_HASHES = _contract_hashes()
SEALED = {'runtime_contract.py': 'own_engine2_recovery_20261205/runtime_contract.py',
          'recovered_prepare/common.py': 'own_engine2_recovery_20261205/recovered_prepare/common.py',
          'recovered_prepare/config.json': 'own_engine2_recovery_20261205/recovered_prepare/config.json',
          'recovered_prepare/prepare.py': 'own_engine2_recovery_20261205/recovered_prepare/prepare.py',
          'recovered_prepare/source_binding.json': 'own_engine2_recovery_20261205/recovered_prepare/source_binding.json',
          'vendor/fpmodel.py': 'own_engine2_recovery_20261205/vendor/fpmodel.py',
          'engine2_mass.py': 'zcode_engine2_proof_20261205/engine2_mass.py'}      # generated from production; hash recorded, not pinned
KERNEL_SOURCES = ['develuse/casmi26-own-fp-prepare-20261204']
DATASET_SOURCES = os.environ.get('ENGINE2_DATASET_SOURCES', '').split(',') if os.environ.get('ENGINE2_DATASET_SOURCES') else []

SEALED_CELL = '''# Gezegelde bron: niet aanpassen. Elke sha256 wordt hier gecontroleerd; wijkt er één af, dan stopt dit notebook.
import sys, os, json, time, hashlib
from pathlib import Path
import numpy as np
FILES = %r
SRC = Path('/tmp/engine2_proof_source'); SRC.mkdir(exist_ok=True)
SOURCE_HASHES = {}
for name, (digest, text) in FILES.items():
    assert hashlib.sha256(text.encode()).hexdigest() == digest, 'gezegelde bron gewijzigd: ' + name
    path = SRC/name; path.parent.mkdir(parents=True, exist_ok=True); path.write_text(text)
    SOURCE_HASHES[name] = digest
sys.path.insert(0, str(SRC))
try:
    import polars
except ImportError:   # only needed if the Kaggle image does not carry it
    import subprocess; subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'polars==1.35.2'], check=True)
import torch
from runtime_contract import (engine2_load_prepared, engine2_row_batch, engine2_merge_peaks, engine2_fp_rows,
                              engine2_candidate_features, ROLE_NAMES)
from recovered_prepare.common import ADDUCTS, own_sha
from vendor.fpmodel import FPNet
from engine2_mass import neutral_mass_index
INPUT = Path(os.environ.get('ENGINE2_INPUT', '/kaggle/input'))
OUTPUT = Path(os.environ.get('ENGINE2_OUTPUT', '/kaggle/working'))
print('Gezegelde bron:', len(FILES), 'bestanden, hashes kloppen; torch', torch.__version__, 'numpy', np.__version__)
'''


def sealed_files():
    pins = json.loads(CONTRACT_HASHES.read_text())          # the hashes the CPU contract and the training ran with
    files = {}
    for name, relative in SEALED.items():
        text = (ROOT/'experiments'/relative).read_text(); digest = hashlib.sha256(text.encode()).hexdigest()
        assert name not in pins or digest == pins[name], f'{name} is not the frozen source'
        files[name] = (digest, text)
    assert all(name in files for name in pins if name != 'reference_identity.py' and name != 'test_contract.py' and name != 'train.py')
    return files


def cells():
    """(kind, text) in notebook order; the two generated cells are inserted at their fixed places."""
    files = sealed_files()
    out = []
    for path in sorted((HERE/'cells').iterdir()):
        if path.suffix == '.md':
            out.append(('markdown', path.read_text()))
        elif path.suffix == '.py':
            out.append(('code', path.read_text()))
        if path.name == '02_sealed.md':
            out.append(('code', SEALED_CELL % files))
        if path.name == '04_eval.md':
            out.append(('code', (HERE/'engine2_eval.py').read_text()))
    return out


def notebook():
    body = []
    for kind, text in cells():
        if kind == 'code':
            ast.parse(text)
        cell = {'cell_type': kind, 'id': str(uuid.uuid5(uuid.NAMESPACE_URL, SLUG+str(len(body))))[:8], 'metadata': {}, 'source': text.splitlines(True)}
        if kind == 'code':
            cell.update(execution_count=None, outputs=[])
        body.append(cell)
    return {'cells': body, 'metadata': {'kernelspec': {'display_name': 'Python 3', 'language': 'python', 'name': 'python3'}, 'language_info': {'name': 'python'}},
            'nbformat': 4, 'nbformat_minor': 5}


def build():
    out = HERE/'kaggle'/SLUG; out.mkdir(parents=True, exist_ok=True)
    nb = notebook()
    (out/'notebook.ipynb').write_text(json.dumps(nb, indent=1))
    meta = {'id': 'develuse/'+SLUG, 'title': 'CASMI26 Engine2 Proof Dev 20261205', 'code_file': 'notebook.ipynb', 'language': 'python',
            'kernel_type': 'notebook', 'is_private': True, 'enable_gpu': False, 'enable_internet': True,
            'dataset_sources': DATASET_SOURCES, 'kernel_sources': KERNEL_SOURCES, 'competition_sources': []}
    (out/'kernel-metadata.json').write_text(json.dumps(meta, indent=2))
    manifest = {'builder': 'zcode', 'purpose': 'read-only proof of the own FP models on dev (PREREGISTRATION.md)',
                'notebook_sha256': hashlib.sha256((out/'notebook.ipynb').read_bytes()).hexdigest(),
                'engine2_eval_sha256': hashlib.sha256((HERE/'engine2_eval.py').read_bytes()).hexdigest(),
                'sealed_sources': {name: digest for name, (digest, _) in sealed_files().items()},
                'inputs': {'kernel_sources': KERNEL_SOURCES, 'dataset_sources': DATASET_SOURCES},
                'gpu': False, 'training': False, 'holdout_evaluated': False, 'model_selection': False, 'official_submission': False}
    (out/'build_manifest.json').write_text(json.dumps(manifest, indent=2))
    print(json.dumps({k: manifest[k] for k in ('notebook_sha256', 'engine2_eval_sha256')} | {'cells': len(nb['cells']), 'folder': str(out)}))


def run_local(root, output, model_dirs=()):
    """Execute the code cells in order, as the notebook would, with a fake input root."""
    import tempfile
    root, output = Path(root).resolve(), Path(output).resolve(); output.mkdir(parents=True, exist_ok=True)
    import shutil
    fake = Path(tempfile.mkdtemp(prefix='engine2_fake_input_'))/'input'      # real directories, like /kaggle/input
    shutil.copytree(root, fake/'prepare'/'own_inputs')
    if model_dirs:
        shutil.copytree(Path(model_dirs[0]).resolve(), fake/'models'/'own_fp_models')
    os.environ['ENGINE2_INPUT'] = str(fake); os.environ['ENGINE2_OUTPUT'] = str(output)
    namespace = {'__name__': '__notebook__'}
    for kind, text in cells():
        if kind == 'code':
            exec(compile(text, '<cell>', 'exec'), namespace)
    return namespace


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == '--run-local':
        run_local(*sys.argv[2:3], sys.argv[3], sys.argv[4:])
    else:
        build()
