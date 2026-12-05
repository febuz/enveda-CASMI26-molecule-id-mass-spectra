"""Kaggle CPU job: T1-cc B5 scoring of the four T1-cc panel kernels (Claude, 26-11). Same job pattern as forward_t1v3/make_jobs.py.
Usage: python make_score_job.py"""
from pathlib import Path
import ast, hashlib, json

BASE = Path(__file__).resolve().parent; ROOT = BASE.parents[1]; EXP = ROOT/'experiments'
FILES = {'t1cc_score.py': BASE/'t1cc_score.py', 't1v3_model.py': EXP/'forward_t1v3/t1v3_model.py', 't1_fragments.py': EXP/'forward_t1/t1_fragments.py',
         't1_model.py': EXP/'forward_t1/t1_model.py', 'isolated_catalog_runtime.py': EXP/'campaign_20261117/isolated_catalog_runtime.py'}
TORCH = '["scipy","lightgbm","torch","sympy","mpmath","networkx","jinja2","markupsafe","filelock","fsspec","nvidia","triton","functorch","torchgen"]'
SLUG = 'casmi26-t1cc-score'


def cell(kind, text):
    c = {'cell_type': kind, 'metadata': {}, 'source': text.splitlines(True), 'id': hashlib.sha256(text.encode()).hexdigest()[:12]}
    if kind == 'code':
        c.update(execution_count=None, outputs=[])
    return c


setup = f"from pathlib import Path\nimport sys,subprocess,json,hashlib\nPROJECT=Path('/tmp/{SLUG}');PROJECT.mkdir(exist_ok=True)\n"
for n, p in FILES.items():
    t = p.read_text(); ast.parse(t); setup += f"(PROJECT/{n!r}).write_text({t!r})\n"
setup += ("INPUT=Path('/kaggle/input');PINNED=PROJECT/'pinned'\n"
          "dirs=sorted({str(p.parent) for p in INPUT.rglob('rdkit-2026.3.3-*.whl')});assert dirs\n"
          "subprocess.run([sys.executable,'-m','pip','install','--no-index','--no-deps',*[x for d in dirs for x in ['--find-links',d]],'--target',str(PINNED),'rdkit==2026.3.3'],check=True)\n"
          "OUT=Path('/kaggle/working/out');OUT.mkdir(exist_ok=True)\n"
          "TRAIN=next(INPUT.rglob('train.parquet'))\n"
          "CK=[p.parent for p in INPUT.rglob('t1v3_fold0.pt')];assert len(CK)==1,CK;CK=CK[0]\n"
          "PAN=sorted({str(p.parents[1]) for p in INPUT.rglob('panels/*.parquet') if 't1cc-panels' in str(p)});assert len(PAN)==4,PAN\n"
          "args=['--train',str(TRAIN),'--t1',str(CK),'--out',str(OUT),'--k','50','--pool','4','--workers','4']+[x for d in PAN for x in ('--panels',d)]\n")
run = (f"subprocess.run([sys.executable,str(PROJECT/'isolated_catalog_runtime.py'),'--worker',str(PROJECT/'t1cc_score.py'),'--pinned',str(PINNED),"
       f"'--extra-packages-json',{TORCH!r},'--timeout-seconds','30000','--args-json',json.dumps(args)],check=True,timeout=30300)\n"
       "(OUT/'source_manifest.json').write_text(json.dumps({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in PROJECT.glob('*.py')},indent=2))\n")
for s in (setup, run):
    ast.parse(s)
folder = BASE/'kaggle'/SLUG; folder.mkdir(parents=True, exist_ok=True)
(folder/'notebook.ipynb').write_text(json.dumps({'nbformat': 4, 'nbformat_minor': 5, 'metadata': {'kernelspec': {'name': 'python3', 'language': 'python', 'display_name': 'Python 3'}},
    'cells': [cell('markdown', '# CASMI26 T1-cc B5 scoring (CPU): T1-v3 S_raw and S_cc for the top-50 FPNet candidates of the DEV and HOLDOUT panels\n'),
              cell('code', setup), cell('code', run)]}, indent=1))
(folder/'kernel-metadata.json').write_text(json.dumps({'id': f'develuse/{SLUG}', 'title': SLUG.replace('-', ' '), 'code_file': 'notebook.ipynb', 'language': 'python',
    'kernel_type': 'notebook', 'is_private': True, 'enable_gpu': False, 'enable_tpu': False, 'enable_internet': False,
    'dataset_sources': ['develuse/casmi26-ensemble-assets'], 'competition_sources': ['enveda-CASMI26-molecule-id-mass-spectra'],
    'kernel_sources': ['develuse/casmi26-t1v3-train'] + [f'develuse/casmi26-t1cc-panels-{s}-p{p}' for s in ('dev', 'holdout') for p in (0, 1)]}, indent=2))
print(folder, hashlib.sha256((folder/'notebook.ipynb').read_bytes()).hexdigest()[:16])
