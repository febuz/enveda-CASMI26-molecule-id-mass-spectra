"""Generate harness-v3 panel kernels (eval = DEV+CONFIRM, train = TRAIN) and the analysis kernel."""
from pathlib import Path
import ast, csv, hashlib, json, sys
BASE = Path(__file__).parent; ROOT = BASE.parents[1]; OLD = ROOT/'experiments/campaign_20261117'


def cell(kind, text):
    c = {'cell_type': kind, 'metadata': {}, 'source': text.splitlines(True), 'id': hashlib.sha256(text.encode()).hexdigest()[:12]}
    if kind == 'code':
        c.update(execution_count=None, outputs=[])
    return c


def write(slug, worker, extra_files, args_code, inputs, timeout, title, packages='["scipy","lightgbm"]', file_paths=None):
    setup = f"from pathlib import Path\nimport sys,subprocess,json,hashlib,gc\nPROJECT=Path('/tmp/{slug}');PROJECT.mkdir(exist_ok=True)\n"
    files = {n: OLD/n for n in ['numeric_contract.py', 'fragment_contract.py', 'polars_catalogue_inference.py', 'isolated_catalog_runtime.py']}
    files.update({n: BASE/n for n in extra_files}); files.update(file_paths or {})
    for n, p in files.items():
        t = p.read_text(); ast.parse(t); setup += f"(PROJECT/{n!r}).write_text({t!r})\n"
    setup += '''INPUT=Path('/kaggle/input');PINNED=PROJECT/'pinned'
dirs=sorted({str(p.parent) for p in INPUT.rglob('rdkit-2026.3.3-*.whl')});assert dirs
subprocess.run([sys.executable,'-m','pip','install','--no-index','--no-deps',*[x for d in dirs for x in ['--find-links',d]],'--target',str(PINNED),'rdkit==2026.3.3'],check=True)
OUT=Path('/kaggle/working/out');OUT.mkdir(exist_ok=True)
''' + args_code
    run = (f"subprocess.run([sys.executable,str(PROJECT/'isolated_catalog_runtime.py'),'--worker',str(PROJECT/{worker!r}),'--pinned',str(PINNED),"
           f"'--extra-packages-json',{packages!r},'--timeout-seconds','{timeout}','--args-json',json.dumps(args)],check=True,timeout={timeout+300})\n"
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
        'kernel_sources': inputs}, indent=2))
    print(folder)


audit = [r['molecule_id'].split('_')[-1] for r in csv.DictReader((ROOT/'reports/kaggle_ablation_v1/fragment_ablation/audit_per_molecule.csv').open())]
assert len(audit) == 120
panel_args = f'''TRAIN=next(INPUT.rglob('train.parquet'));TEST=next(INPUT.rglob('test.parquet'))
ASSETS=next(INPUT.rglob('references.parquet')).parent;VAL=next(INPUT.rglob('validation_manifest.parquet'))
MODEL=next(p for p in INPUT.rglob('experimental_ranker.txt') if hashlib.file_digest(p.open('rb'),'sha256').hexdigest()=='e82e37753b61d1fc5a9ac1da665a25eac44fb7a97449e93ec30d9f0659a3c5ff')
CACHE=next(INPUT.rglob('structure_cache_manifest.json')).parent
args=['--train',str(TRAIN),'--test',str(TEST),'--assets',str(ASSETS),'--model',str(MODEL),'--cache',str(CACHE),'--out',str(OUT),
      '--validation-manifest',str(VAL),'--audit-keys-json',{json.dumps(json.dumps(audit))},'--part',PART,'--budget','39000']
'''
files = ['harness.py', 'harness_v3.py', 'fragment_contract_v2.py', 'fragment_contract_v3.py', 'entropy_similarity.py']
inputs = ['develuse/casmi26-fragment-ablation-and-audit', 'develuse/casmi26-canonical-structure-cache']
targets = sys.argv[1:] or ['eval', 'train', 'analysis']
for part in ('eval', 'train'):
    if part in targets:
        write(f'casmi26-audit-v3-panels-{part}', 'harness_v3.py', files, f"PART={part!r}\n"+panel_args, inputs, 41000,
              f'CASMI26 harness v3 panels ({part}): class-simulated candidate panels with library-hit, entropy and fragment v1/v2 features')
    if f'patterns_{part}' in targets:
        write(f'casmi26-audit-v3-patterns-{part}', 'harness_v3.py', files+['fragment_contract_v3.py'],
              f"PART={part!r}\n"+panel_args.replace("'--part',PART,'--budget','39000']",
                  "'--part',PART,'--cap-eval','45','--cap-train-s1b','120','--cap-train-s2','100','--budget','24000']"), inputs, 25000,
              f'CASMI26 repeated-fragment support ablation ({part}): multiplicity of distinct candidate bond cuts matching observed peaks')
TORCH = json.dumps(["scipy", "lightgbm", "torch", "sympy", "mpmath", "networkx", "jinja2", "markupsafe", "filelock", "fsspec", "nvidia", "triton", "functorch", "torchgen"])
if 'fpscore' in targets:
    write('casmi26-audit-v3-fpscore', 'fp_score.py', files+['fp_score.py'], panel_args.replace("'--part',PART,'--budget','39000']", "]") +
          "FPNET=next(INPUT.rglob('fpnet_config.json')).parent;EP=next(INPUT.rglob('v3_report_eval.json')).parent;TP=next(INPUT.rglob('v3_report_train.json')).parent\n"
          "args+=['--fpnet',str(FPNET),'--eval-panels',str(EP),'--train-panels',str(TP)]\n",
          inputs+['develuse/casmi26-audit-v3-panels-eval', 'develuse/casmi26-audit-v3-panels-train', 'develuse/casmi26-fpnet-train'], 30000,
          'CASMI26 harness v3: fold-safe fingerprint-network scores for every panel candidate (fp32 CPU)', packages=TORCH,
          file_paths={'fpnet_train.py': ROOT/'experiments/fpnet_20261119/fpnet_train.py'})
if 'analysis-dev' in targets:
    write('casmi26-audit-v3-analysis-dev', 'analyze_v3.py', ['analyze_v3.py', 'selection_guard.py'],
          "EVAL=next(INPUT.rglob('v3_report_eval.json')).parent;TRAINP=next(INPUT.rglob('v3_report_train.json')).parent\n"
          "FPS=[p.parent for p in INPUT.rglob('fp_score_report.json')]\n"
          "args=['--eval',str(EVAL),'--train',str(TRAINP),'--out',str(OUT),'--dev-only']+(['--fp',str(FPS[0])] if FPS else [])\n",
          ['develuse/casmi26-audit-v3-panels-eval', 'develuse/casmi26-audit-v3-panels-train', 'develuse/casmi26-audit-v3-fpscore'], 20000,
          'CASMI26 harness v3 DEV-only analysis incl. fold-safe fingerprint features (CONFIRM stays closed; domain-mismatched dev evidence)')
if 'analysis' in targets:
    write('casmi26-audit-v3-analysis', 'analyze_v3.py', ['analyze_v3.py', 'selection_guard.py'],
          "EVAL=next(INPUT.rglob('v3_report_eval.json')).parent;TRAINP=next(INPUT.rglob('v3_report_train.json')).parent\n"
          "FP=next(INPUT.rglob('fp_score_report.json')).parent\n"
          "args=['--eval',str(EVAL),'--train',str(TRAINP),'--out',str(OUT),'--fp',str(FP),'--dev-only']\n",
          ['develuse/casmi26-audit-v3-panels-eval', 'develuse/casmi26-audit-v3-panels-train', 'develuse/casmi26-audit-v3-fpscore'], 20000,
          'CASMI26 harness v3 analysis: entropy-gated override and class-mixed ranker, DEV selection then one CONFIRM opening')
if 'patterns_analysis' in targets:
    write('casmi26-audit-v3-patterns-analysis', 'analyze_v3.py', ['analyze_v3.py', 'selection_guard.py'],
          "EVAL=next(INPUT.rglob('v3_report_eval.json')).parent;TRAINP=next(INPUT.rglob('v3_report_train.json')).parent\n"
          "args=['--eval',str(EVAL),'--train',str(TRAINP),'--out',str(OUT),'--dev-only']\n",
          ['develuse/casmi26-audit-v3-patterns-eval', 'develuse/casmi26-audit-v3-patterns-train'], 20000,
          'CASMI26 repeated-fragment feature model: fixed baseline R vs R+repeat, DEV selection and independent CONFIRM')
