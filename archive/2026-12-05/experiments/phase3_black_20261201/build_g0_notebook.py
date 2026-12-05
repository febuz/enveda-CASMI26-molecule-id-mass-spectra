"""Package the metadata-only freeze as a private Kaggle CPU job."""
import argparse
import hashlib
import json
from pathlib import Path


def phase3_build_g0_notebook():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    source = '''import hashlib, json, os, subprocess, sys
from pathlib import Path
root = Path('/kaggle/input')
workers = list(root.rglob('freeze_cohort.py'))
assert len(workers) == 1, workers
worker = workers[0]
bundle = worker.parent.parent
manifest = json.loads((bundle/'input_manifest.json').read_text())
for name, expected in manifest['files'].items():
    path = bundle/name
    assert path.resolve().is_relative_to(bundle.resolve())
    with path.open('rb') as stream:
        assert hashlib.file_digest(stream, 'sha256').hexdigest() == expected, name
trains = list(root.rglob('train.parquet'))
assert len(trains) == 1, trains
catalogues = list(root.rglob('coconut_catalog.parquet'))
assert len(catalogues) == 1, catalogues
env = Path('/kaggle/working/phase3_env')
env.mkdir()
python = sys.executable
subprocess.run([python, '-m', 'pip', 'install', '--target', str(env), '--disable-pip-version-check', '--only-binary=:all:',
                'rdkit==2026.3.3', 'polars==1.33.1', 'numpy==2.3.4'], check=True, timeout=600)
run_env = dict(os.environ, POLARS_MAX_THREADS='4', OMP_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1',
               PYTHONPATH=str(env)+os.pathsep+str(worker.parent), PYTHONNOUSERSITE='1')
subprocess.run([python, '-S', str(worker.with_name('validate_freeze.py'))], env=run_env, check=True, timeout=120)
subprocess.run([python, '-S', str(worker), '--train', str(trains[0]), '--catalogue', str(catalogues[0]), '--exposure-dir', str(bundle),
                '--out', '/kaggle/working/phase3_freeze', '--workers', '4'],
               env=run_env, check=True, timeout=10800)
subprocess.run([python, '-S', str(worker.with_name('validate_freeze.py')), '--freeze-dir', '/kaggle/working/phase3_freeze'],
               env=run_env, check=True, timeout=300)
audit_file = Path('/kaggle/working/phase3_audit_legacy.py')
audit_file.write_text(AUDIT_SOURCE)
subprocess.run([python, '-S', str(audit_file), '--input-root', str(root), '--freeze-dir', '/kaggle/working/phase3_freeze'],
               env=run_env, check=True, timeout=300)
report = json.loads(Path('/kaggle/working/phase3_freeze/freeze_report.json').read_text())
Path('/kaggle/working/phase3_freeze/input_manifest_readback.json').write_text(json.dumps(manifest, indent=2))
print(json.dumps({key: report[key] for key in ('status','cohort_counts','stratum_counts','training_identity_overlap',
                                              'training_held_family_overlap','seconds')}, indent=2))
'''
    audit_source = Path(__file__).with_name('audit_legacy.py').read_text()
    source = 'AUDIT_SOURCE = ' + repr(audit_source) + '\n' + source
    notebook = {'nbformat': 4, 'nbformat_minor': 5,
                'metadata': {'kernelspec': {'display_name': 'Python 3', 'language': 'python', 'name': 'python3'}},
                'cells': [{'cell_type': 'code', 'id': 'phase3-g0', 'execution_count': None, 'metadata': {}, 'outputs': [],
                           'source': source.splitlines(keepends=True)}]}
    path = args.out / 'notebook.ipynb'
    path.write_text(json.dumps(notebook, indent=1))
    metadata = {'id': 'develuse/casmi26-phase3-black-metadata-freeze',
                'title': 'CASMI26 phase3 black metadata freeze', 'code_file': 'notebook.ipynb',
                'language': 'python', 'kernel_type': 'notebook', 'is_private': True,
                'enable_gpu': False, 'enable_tpu': False, 'enable_internet': True,
                'dataset_sources': ['develuse/casmi26-phase3-black-g0-inputs', 'develuse/casmi26-ensemble-assets',
                                    'develuse/casmi26-fpnet-v7-node2-a5000-20261128'],
                'competition_sources': ['enveda-CASMI26-molecule-id-mass-spectra'], 'kernel_sources': []}
    (args.out / 'kernel-metadata.json').write_text(json.dumps(metadata, indent=2))
    print(json.dumps({'notebook_sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
                      'scope': 'metadata_only_no_model_training_or_scoring'}))


if __name__ == '__main__':
    phase3_build_g0_notebook()
