"""Generate the Kaggle CPU job for Z4 (zcode, 26-11): T2 on or off on the T2u DEV panels under PROD and H2e_ens_spec.
Same panel preparation, engine, rankers and prior files as the h2e job of experiments/audit_20261119/make_v4_jobs.py,
so the only difference with that job is the question (T2 rows in or out), not the data path.
Usage: python make_jobs.py
"""
from pathlib import Path
import ast, hashlib, json, sys
BASE = Path(__file__).parent; ROOT = BASE.parents[1]
OLD, AUD, BT, HC = ROOT/'experiments/campaign_20261117', ROOT/'experiments/audit_20261119', ROOT/'experiments/breakthrough_20261123', ROOT/'experiments/hybrid_campaign_20261123'


def cell(kind, text):
    c = {'cell_type': kind, 'metadata': {}, 'source': text.splitlines(True), 'id': hashlib.sha256(text.encode()).hexdigest()[:12]}
    if kind == 'code':
        c.update(execution_count=None, outputs=[])
    return c


def write(slug, worker, file_paths, args_code, kernel_sources, timeout, title):
    setup = f"from pathlib import Path\nimport sys,subprocess,json,hashlib,gc\nPROJECT=Path('/tmp/{slug}');PROJECT.mkdir(exist_ok=True)\n"
    files = {n: OLD/n for n in ['numeric_contract.py', 'fragment_contract.py', 'polars_catalogue_inference.py', 'isolated_catalog_runtime.py']}
    files.update(file_paths)
    for n, p in files.items():
        t = p.read_text(); ast.parse(t); setup += f"(PROJECT/{n!r}).write_text({t!r})\n"
    setup += '''INPUT=Path('/kaggle/input');PINNED=PROJECT/'pinned'
dirs=sorted({str(p.parent) for p in INPUT.rglob('rdkit-2026.3.3-*.whl')});assert dirs
subprocess.run([sys.executable,'-m','pip','install','--no-index','--no-deps',*[x for d in dirs for x in ['--find-links',d]],'--target',str(PINNED),'rdkit==2026.03.3'],check=True)
OUT=Path('/kaggle/working/out');OUT.mkdir(exist_ok=True)
''' + args_code
    run = (f"subprocess.run([sys.executable,str(PROJECT/'isolated_catalog_runtime.py'),'--worker',str(PROJECT/{worker!r}),'--pinned',str(PINNED),"
           f"'--extra-packages-json','[\"scipy\", \"lightgbm\"]','--timeout-seconds','{timeout}','--args-json',json.dumps(args)],check=True,timeout={timeout+300})\n"
           "(OUT/'source_manifest.json').write_text(json.dumps({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in PROJECT.glob('*.py')},indent=2))\n")
    for s in (setup, run):
        ast.parse(s)
    folder = BASE/'kaggle'/slug; folder.mkdir(parents=True, exist_ok=True)
    nb = {'nbformat': 4, 'nbformat_minor': 5, 'metadata': {'kernelspec': {'name': 'python3', 'language': 'python', 'display_name': 'Python 3'}},
          'cells': [cell('markdown', f'# {title}\n'), cell('code', setup), cell('code', run)]}
    (folder/'notebook.ipynb').write_text(json.dumps(nb, indent=1))
    (folder/'kernel-metadata.json').write_text(json.dumps({'id': 'develuse/'+slug, 'title': slug.replace('-', ' '), 'code_file': 'notebook.ipynb',
        'language': 'python', 'kernel_type': 'notebook', 'is_private': True, 'enable_gpu': False, 'enable_tpu': False, 'enable_internet': False,
        'dataset_sources': ['develuse/casmi26-ensemble-assets'], 'competition_sources': ['enveda-CASMI26-molecule-id-mass-spectra'],
        'kernel_sources': kernel_sources}, indent=2))
    print(folder)


# shared by the Z4 kernel and its follow-ups (make_diag_job.py, make_z5_job.py): embedded sources, inputs and arguments
SOURCES = {**{n: AUD/n for n in ['analyze_v3.py', 'analyze_v4.py', 'selection_guard.py', 'analyze_t9.py', 'analyze_h2a.py']},
           'analyze_h2b.py': BT/'analyze_h2b.py', 'corrected_panels.py': HC/'corrected_panels.py', 'hx00b_rk_leak.py': HC/'hx00b_rk_leak.py'}
ARGS = ("pin=lambda name,slug: next(p.parent for p in INPUT.rglob(name) if slug in str(p))\n"
        "T2U=sorted({str(p.parent.parent) for p in INPUT.rglob('panels/*.parquet') if 't2u-panels' in str(p)})\n"
        "RK=pin('final_config.json','v4-analysis')\n"
        "ENG=next(p for p in INPUT.rglob('experimental_ranker.txt') if hashlib.file_digest(p.open('rb'),'sha256').hexdigest()=='e82e37753b61d1fc5a9ac1da665a25eac44fb7a97449e93ec30d9f0659a3c5ff')\n"
        "H2E=next(p.parent.parent for p in INPUT.rglob('features.json') if p.parent.name=='E_bal')\n"
        "POP=next(INPUT.rglob('own_pool_popularity.csv'));POPF=next(INPUT.rglob('own_pool_popularity.parquet'))\n"
        "assert len(T2U)==2,T2U\n"
        "args=[x for d in T2U for x in ('--panels',d)]+['--rankers',str(RK),'--h2e',str(H2E),'--engine',str(ENG),'--pop',str(POP),'--popfull',str(POPF),'--out',str(OUT)]\n")
KERNELS = ['develuse/casmi26-t2u-panels-p0', 'develuse/casmi26-t2u-panels-p1', 'develuse/casmi26-audit-v4-analysis', 'develuse/casmi26-own-prior-fast',
           'develuse/casmi26-h2e-rkfix', 'develuse/casmi26-fragment-ablation-and-audit']

if __name__ == '__main__':
    write('casmi26-t2-on-h2e', 'analyze_t2_h2e.py', {**SOURCES, 'analyze_t2_h2e.py': BASE/'analyze_t2_h2e.py'}, ARGS, KERNELS, 3000,
          'CASMI26 Z4: T2 on or off on the T2u DEV panels under PROD and H2e_ens_spec (zcode, pre-registered 26-11)')
