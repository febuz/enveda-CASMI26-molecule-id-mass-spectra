"""Kaggle jobs for zero-trust own assets (dataset builds, not submissions; internet ON only here). Targets: pubchem-smoke, pubchem."""
from pathlib import Path
import ast, hashlib, json, sys
BASE = Path(__file__).parent


def cell(kind, text):
    c = {'cell_type': kind, 'metadata': {}, 'source': text.splitlines(True), 'id': hashlib.sha256(text.encode()).hexdigest()[:12]}
    if kind == 'code':
        c.update(execution_count=None, outputs=[])
    return c


def write(slug, script, args, title, datasets=('develuse/casmi26-ensemble-assets',), kernels=(), extra=()):
    src = (BASE/script).read_text(); ast.parse(src)
    setup = (f"from pathlib import Path\nimport sys,subprocess,json,hashlib\nPROJECT=Path('/tmp/{slug}');PROJECT.mkdir(exist_ok=True)\n"
             f"(PROJECT/{script!r}).write_text({src!r})\n"
             + ''.join(f"(PROJECT/{e!r}).write_text({(BASE/e).read_text()!r})\n" for e in extra) +
             "subprocess.run([sys.executable,'-m','pip','install','-q','rdkit==2026.3.3'],check=True)\n"
             "INPUT=Path('/kaggle/input');OUT=Path('/kaggle/working/out');OUT.mkdir(exist_ok=True)\n"
             "ASSETS=next((p.parent for p in INPUT.rglob('coconut_catalog.parquet')),None)\n"
             "CACHE=next((p.parent for p in INPUT.rglob('structure_cache_manifest.json')),None)\n"
             f"args=['--out',str(OUT)]+(['--assets',str(ASSETS)] if ASSETS else [])+(['--cache',str(CACHE)] if CACHE else [])+{args!r}\n"
             f"subprocess.run([sys.executable,'-I',str(PROJECT/{script!r}),*args],check=True)\n"
             "(OUT/'source_manifest.json').write_text(json.dumps({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in PROJECT.glob('*.py')},indent=2))\n")
    ast.parse(setup)
    folder = BASE/'kaggle'/slug; folder.mkdir(parents=True, exist_ok=True)
    nb = {'nbformat': 4, 'nbformat_minor': 5, 'metadata': {'kernelspec': {'name': 'python3', 'language': 'python', 'display_name': 'Python 3'}},
          'cells': [cell('markdown', f'# {title}\n'), cell('code', setup)]}
    (folder/'notebook.ipynb').write_text(json.dumps(nb, indent=1))
    (folder/'kernel-metadata.json').write_text(json.dumps({'id': 'develuse/'+slug, 'title': slug.replace('-', ' '), 'code_file': 'notebook.ipynb',
        'language': 'python', 'kernel_type': 'notebook', 'is_private': True, 'enable_gpu': False, 'enable_tpu': False, 'enable_internet': True,
        'dataset_sources': list(datasets), 'competition_sources': [], 'kernel_sources': list(kernels)}, indent=2))
    print(folder)


T = sys.argv[1:] or ['pubchem-smoke']
if 'pubchem-smoke' in T:
    write('casmi26-own-pubchem-smoke', 'build_pubchem_own.py', ['--limit', '20000000'],
          'Own PubChem layer from NCBI FTP: smoke (first 20M rows per file; format asserts on aspirin)')
if 'pubchem' in T:   # layer only (no catalogue step; that is build_own_prior*.py)
    write('casmi26-own-pubchem', 'build_pubchem_own.py', [],
          'Own PubChem layer from NCBI FTP (public domain); zero-trust rebuild', datasets=())
if 'prior-compare' in T:   # research only: own prior vs third-party V5 prior (reference), pre-registered explanation
    import ast as _a
    src = (BASE/'compare_prior.py').read_text(); _a.parse(src)
    setup = ("from pathlib import Path\nimport sys,subprocess\nP=Path('/tmp/cmp');P.mkdir(exist_ok=True)\n"
             f"(P/'compare_prior.py').write_text({src!r})\n"
             "I=Path('/kaggle/input');OWN=next(I.rglob('own_pool_popularity.parquet'));REF=next(I.rglob('pool_popularity.csv'))\n"
             "PAN=next(p.parents[1] for p in I.rglob('panels/*.parquet'))\n"
             "subprocess.run([sys.executable,str(P/'compare_prior.py'),'--own',str(OWN),'--ref',str(REF),'--panels',str(PAN),'--out','/kaggle/working/out'],check=True)\n")
    folder = BASE/'kaggle'/'casmi26-prior-compare'; folder.mkdir(parents=True, exist_ok=True)
    (folder/'notebook.ipynb').write_text(json.dumps({'nbformat': 4, 'nbformat_minor': 5, 'metadata': {'kernelspec': {'name': 'python3', 'language': 'python', 'display_name': 'Python 3'}},
        'cells': [cell('markdown', '# Own prior vs V5 prior (research only; third-party file as reference)\n'), cell('code', setup)]}, indent=1))
    (folder/'kernel-metadata.json').write_text(json.dumps({'id': 'develuse/casmi26-prior-compare', 'title': 'casmi26 prior compare', 'code_file': 'notebook.ipynb',
        'language': 'python', 'kernel_type': 'notebook', 'is_private': True, 'enable_gpu': False, 'enable_tpu': False, 'enable_internet': False,
        'dataset_sources': ['dmitriigluzdov/casmi26-pubchem-popularity-prior'], 'competition_sources': [],
        'kernel_sources': ['develuse/casmi26-own-prior-fast', 'develuse/casmi26-audit-v4-np-eval']}, indent=2))
    print(folder)
if 'prior-fast' in T:
    write('casmi26-own-prior-fast', 'build_own_prior_direct.py', ['--key-budget', '4000'],
          'Own documentation prior for our catalogue, straight from NCBI FTP (zero-trust; V8)',
          kernels=('develuse/casmi26-canonical-structure-cache',), extra=('build_pubchem_own.py', 'build_own_prior.py'))
if 'np-parents' in T:   # X8 (pre-registered 22-11): own LOTUS + NPAtlas parent set from primary sources (CC-BY-4.0)
    write('casmi26-own-np-parents', 'build_np_parents.py', [],
          'Own natural-product parents from LOTUS frozen 2026-04-13 (Zenodo 19360665) and NPAtlas, CC-BY-4.0; zero-trust rebuild (X8)', datasets=())
