"""Build the full per-structure atlas retrieval kernel (CPU, internet; no submission). Usage: python build_fetch.py"""
from pathlib import Path
import hashlib, json, subprocess
HERE = Path(__file__).resolve().parent; REPO = HERE.parents[1]
files = {n: (HERE/n).read_text() for n in ('atlas_lib.py', 'atlas_pilot.py', 'atlas_fetch.py')}
code = ("import subprocess,sys,pathlib\nsubprocess.run([sys.executable,'-m','pip','install','-q','rdkit==2026.3.3'],check=True)\n"
        "SRC=pathlib.Path('/tmp/atlas');SRC.mkdir(exist_ok=True)\nfor n,t in FILES.items(): (SRC/n).write_text(t)\n"
        "INP=pathlib.Path('/kaggle/input');TEST=next(INP.rglob('test.parquet'))\n"
        "DET=next(p for p in INP.rglob('molecule_detail.jsonl') if 'v39s' in str(p))\n"
        "r=subprocess.run([sys.executable,str(SRC/'atlas_fetch.py'),'--test',str(TEST),'--detail',str(DET),'--out','/kaggle/working/atlas','--delay','0.2','--max-seconds','39600'],timeout=42000)\n"
        "assert r.returncode==0,'atlas retrieval did not pass'\n")
nb = {'cells': [{'cell_type': 'markdown', 'metadata': {}, 'source': '# CASMI26 atlas retrieval (ICEBERG + GLACIER, per structure)\n'
                 'experiments/v39x_atlas_20261205 (atlas_fetch.py, PREREGISTRATION_V39X.md). Every V39s top-25 candidate with an atlas adduct; '
                 'public /api/query_smiles, one connection, raw JSON + sha256 kept. No scoring, no submission.'},
                {'cell_type': 'code', 'metadata': {}, 'execution_count': None, 'outputs': [], 'source': 'FILES=' + repr(files) + '\n' + code}],
      'metadata': {'kernelspec': {'display_name': 'Python 3', 'language': 'python', 'name': 'python3'}, 'language_info': {'name': 'python'}}, 'nbformat': 4, 'nbformat_minor': 4}
slug = 'casmi26-atlas-fetch-20261205'; out = HERE/'kaggle'/slug; out.mkdir(parents=True, exist_ok=True)
(out/'notebook.ipynb').write_text(json.dumps(nb, indent=1) + '\n')
(out/'kernel-metadata.json').write_text(json.dumps({'id': 'develuse/'+slug, 'title': 'CASMI26 Atlas Fetch 20261205', 'code_file': 'notebook.ipynb', 'language': 'python',
    'kernel_type': 'notebook', 'is_private': True, 'enable_gpu': False, 'enable_internet': True, 'dataset_sources': [],
    'kernel_sources': ['develuse/casmi26-v39s-v33a-library-hybrid'], 'competition_sources': ['enveda-CASMI26-molecule-id-mass-spectra']}, indent=2))
(out/'build_manifest.json').write_text(json.dumps({'builder': 'claude', 'notebook_sha256': hashlib.sha256((out/'notebook.ipynb').read_bytes()).hexdigest(),
    'source_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=REPO, text=True).strip(),
    'files': {k: hashlib.sha256(v.encode()).hexdigest() for k, v in files.items()}, 'official_submission': False,
    'prereg': 'experiments/v39x_atlas_20261205/PREREGISTRATION_V39X.md'}, indent=2))
print(out)
