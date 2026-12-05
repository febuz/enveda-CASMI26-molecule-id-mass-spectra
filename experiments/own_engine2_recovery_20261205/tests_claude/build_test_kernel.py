"""Kaggle CPU kernel that runs tests_claude/test_ranker_inference.py (Claude, 05-12; Colab compute units ran out)."""
from pathlib import Path
import json, hashlib, subprocess
HERE = Path(__file__).resolve().parent; REPO = HERE.parents[2]
paths = [*sorted((REPO/'experiments/own_engine2_recovery_20261205').glob('*.py')), *sorted((REPO/'experiments/own_engine2_recovery_20261205/vendor').iterdir()),
         *sorted((REPO/'experiments/own_engine2_recovery_20261205/recovered_prepare').iterdir()), HERE/'test_ranker_inference.py',
         REPO/'experiments/engine2_overflow_hardening_20261205/tests/make_synth.py', REPO/'experiments/campaign_20261117/numeric_contract.py',
         REPO/'experiments/engine_fusion_20261205/fusion_cell.py']
files = {str(p.relative_to(REPO)): p.read_text() for p in paths if p.is_file()}
code = ("import pathlib, subprocess, sys\nroot = pathlib.Path('/tmp/e2t')\nfor name, text in FILES.items():\n"
        " p = root/name; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(text)\n"
        "subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'rdkit==2026.03.3', 'lightgbm==4.6.0', 'polars==1.35.2'], check=True)\n"
        "r = subprocess.run([sys.executable, str(root/'experiments/own_engine2_recovery_20261205/tests_claude/test_ranker_inference.py')], capture_output=True, text=True)\n"
        "print(r.stdout[-6000:]); print(r.stderr[-4000:]); pathlib.Path('/kaggle/working/test.out').write_text(r.stdout + r.stderr)\n"
        "assert r.returncode == 0, 'ENGINE2 TESTS NOT PASSED'\n")
nb = {'cells': [{'cell_type': 'code', 'execution_count': None, 'metadata': {}, 'outputs': [], 'source': 'FILES=' + repr(files) + '\n' + code}],
      'metadata': {'kernelspec': {'display_name': 'Python 3', 'language': 'python', 'name': 'python3'}, 'language_info': {'name': 'python'}}, 'nbformat': 4, 'nbformat_minor': 4}
out = HERE/'kaggle'/'casmi26-engine2-ranker-tests-20261205'; out.mkdir(parents=True, exist_ok=True)
(out/'notebook.ipynb').write_text(json.dumps(nb))
(out/'kernel-metadata.json').write_text(json.dumps({'id': 'develuse/casmi26-engine2-ranker-tests-20261205', 'title': 'CASMI26 Engine2 Ranker Tests 20261205',
    'code_file': 'notebook.ipynb', 'language': 'python', 'kernel_type': 'notebook', 'is_private': True, 'enable_gpu': False, 'enable_internet': True,
    'dataset_sources': [], 'kernel_sources': [], 'competition_sources': []}, indent=1))
print(json.dumps({'files': len(files), 'source_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=REPO, text=True).strip(),
                  'notebook_sha256': hashlib.sha256((out/'notebook.ipynb').read_bytes()).hexdigest()}))
