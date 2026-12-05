"""T1-cc B5 panel jobs (Claude, 26-11; AUDIT 'Pre-registration: T1-cc B5 test', amended 'T1-cc B5 panels'). Kaggle CPU, no pandas.

Production-faithful T9 NP panels (PubChem PCP300 flags + T2 k80 + B7 is applied at analysis time) with the novel view of Z5
(--novel-hide truth), for the DEV split (screening) and the HOLDOUT split (independent read). The harness is the current repo
harness_t9.py with three anchored edits, each asserted to occur once:
  1. zcode's --novel-hide flag (the two anchors from experiments/z5_t2p_20261126/make_panel_jobs.py);
  2. a 'cand_smiles' panel column (the SMILES the harness scored for each candidate), so a forward model can score every candidate;
  3. a groups file (mid -> query spectrum row ids of train.parquet), so the query spectra can be rebuilt exactly.
Everything else is the embedded source set of the Z5 panel jobs (byte-identical; checked against z5_sources.json).
Usage: python make_panel_jobs.py
"""
from pathlib import Path
import ast, hashlib, json

BASE = Path(__file__).resolve().parent; ROOT = BASE.parents[1]; EXP = ROOT/'experiments'
Z5 = json.loads((EXP/'v24_holdout_proof/z5_sources.json').read_text())
_mk = (EXP/'z5_t2p_20261126/make_panel_jobs.py').read_text(); _ns = {}
exec(compile('\n'.join(l for l in _mk.splitlines() if l.startswith(('ANCHOR_ARG =', 'ANCHOR_HIDE =', 'NEW_ARG =', 'NEW_HIDE ='))), 'anchors', 'exec'), {}, _ns)
A_SMI = "'cand_key': keys_s, 'expansion': [r['expansion'] for r in recs],"
N_SMI = "'cand_key': keys_s, 'cand_smiles': [r['smiles'] for r in recs], 'expansion': [r['expansion'] for r in recs],"
A_GRP = "    groups = [g for g in groups if g['subset'] == 'NP' and g['split'] == a.t9_split][:a.t9_cap][a.t9_part::a.t9_nparts]"
N_GRP = A_GRP + ("\n    (a.out/'panels').mkdir(parents=True, exist_ok=True); pl.DataFrame({'mid': [g['mid'] for g in groups], 'key': [g['key'] for g in groups], "
                 "'rows': [list(map(int, g['rows'])) for g in groups]}).write_parquet(a.out/f'groups_{a.part}{a.t9_part}.parquet')   # T1-cc B5: query spectra rows")


def once(text, old, new):
    assert text.count(old) == 1, f'expected exactly one occurrence: {old[:70]!r}'
    return text.replace(old, new)


h = (EXP/'audit_20261119/harness_t9.py').read_text()
h = once(once(h, _ns['ANCHOR_ARG'], _ns['NEW_ARG']), _ns['ANCHOR_HIDE'], _ns['NEW_HIDE'])
h = once(h, A_SMI, N_SMI)
assert h.count(A_GRP.strip()) == 1
h = h.replace(A_GRP, N_GRP, 1)
ast.parse(h)
FILES = {**Z5['files'], 'harness_t9.py': h}
KEYS = Z5['audit_keys_json']
TORCH = '["scipy", "lightgbm", "torch", "sympy", "mpmath", "networkx", "jinja2", "markupsafe", "filelock", "fsspec", "nvidia", "triton", "functorch", "torchgen"]'


def cell(kind, text):
    c = {'cell_type': kind, 'metadata': {}, 'source': text.splitlines(True), 'id': hashlib.sha256(text.encode()).hexdigest()[:12]}
    if kind == 'code':
        c.update(execution_count=None, outputs=[])
    return c


for split in ('DEV', 'HOLDOUT'):
    for part in (0, 1):
        slug = f'casmi26-t1cc-panels-{split.lower()}-p{part}'
        setup = f"from pathlib import Path\nimport sys,subprocess,json,hashlib,gc\nPROJECT=Path('/tmp/{slug}');PROJECT.mkdir(exist_ok=True)\n"
        setup += ''.join(f"(PROJECT/{n!r}).write_text({t!r})\n" for n, t in FILES.items())
        setup += ("INPUT=Path('/kaggle/input');PINNED=PROJECT/'pinned'\n"
                  "dirs=sorted({str(p.parent) for p in INPUT.rglob('rdkit-2026.3.3-*.whl')});assert dirs\n"
                  "subprocess.run([sys.executable,'-m','pip','install','--no-index','--no-deps',*[x for d in dirs for x in ['--find-links',d]],'--target',str(PINNED),'rdkit==2026.3.3'],check=True)\n"
                  "OUT=Path('/kaggle/working/out');OUT.mkdir(exist_ok=True)\n"
                  "TRAIN=next(INPUT.rglob('train.parquet'));TEST=next(INPUT.rglob('test.parquet'))\n"
                  "ASSETS=next(INPUT.rglob('references.parquet')).parent;VAL=next(INPUT.rglob('validation_manifest.parquet'))\n"
                  "MODEL=next(p for p in INPUT.rglob('experimental_ranker.txt') if hashlib.file_digest(p.open('rb'),'sha256').hexdigest()=='e82e37753b61d1fc5a9ac1da665a25eac44fb7a97449e93ec30d9f0659a3c5ff')\n"
                  "CACHE=next(INPUT.rglob('structure_cache_manifest.json')).parent\n"
                  "EXPD=next(INPUT.rglob('t9_report.json')).parent\n"
                  "FPNET=next(p.parent for p in INPUT.rglob('fpnet_config.json') if (p.parent/'fpnet_excluded_identities.json').exists())\n"
                  "LAYER=next(INPUT.rglob('pubchem_own_0300.parquet')).parent\n"
                  f"args=['--train',str(TRAIN),'--test',str(TEST),'--assets',str(ASSETS),'--model',str(MODEL),'--cache',str(CACHE),'--out',str(OUT),"
                  f"'--validation-manifest',str(VAL),'--audit-keys-json',{KEYS!r},'--part','eval','--budget','40000',"
                  f"'--expansion',str(EXPD),'--t9-cap','300','--fpnet',str(FPNET),'--t9-part','{part}','--t9-nparts','2','--t9-split','{split}',"
                  "'--t2-k','80','--t2-two-step-top','20','--novel-hide','truth',"
                  "'--pubchem-layer',str(LAYER),'--pubchem-k','500','--pubchem-popw','0.3','--pubchem-k2','300']\n")
        run = (f"subprocess.run([sys.executable,str(PROJECT/'isolated_catalog_runtime.py'),'--worker',str(PROJECT/'harness_t9_np.py'),'--pinned',str(PINNED),"
               f"'--extra-packages-json',{TORCH!r},'--timeout-seconds','41500','--args-json',json.dumps(args)],check=True,timeout=41800)\n"
               "(OUT/'source_manifest.json').write_text(json.dumps({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in PROJECT.glob('*.py')},indent=2))\n")
        for s in (setup, run):
            ast.parse(s)
        folder = BASE/'kaggle'/slug; folder.mkdir(parents=True, exist_ok=True)
        title = f'# CASMI26 T1-cc B5 panels {split} part {part}/2: production-faithful T9 NP panels (PCP300 + T2 k80, novel-hide truth) with cand_smiles and query rows\n'
        (folder/'notebook.ipynb').write_text(json.dumps({'nbformat': 4, 'nbformat_minor': 5, 'metadata': {'kernelspec': {'name': 'python3', 'language': 'python', 'display_name': 'Python 3'}},
                                                         'cells': [cell('markdown', title), cell('code', setup), cell('code', run)]}, indent=1))
        meta = json.loads((EXP/'audit_20261119/kaggle/casmi26-h1-panels-p0/kernel-metadata.json').read_text())
        meta.update(id=f'develuse/{slug}', title=slug.replace('-', ' '), enable_gpu=False, enable_internet=False)
        (folder/'kernel-metadata.json').write_text(json.dumps(meta, indent=2))
        print(folder, hashlib.sha256((folder/'notebook.ipynb').read_bytes()).hexdigest()[:16])
