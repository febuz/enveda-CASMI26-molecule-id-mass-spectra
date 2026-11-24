"""Generate harness-v3 panel kernels (eval = DEV+CONFIRM, train = TRAIN) and the analysis kernel."""
from pathlib import Path
import ast, csv, hashlib, json, sys
BASE = Path(__file__).parent; ROOT = BASE.parents[1]; OLD = ROOT/'experiments/campaign_20261117'


def cell(kind, text):
    c = {'cell_type': kind, 'metadata': {}, 'source': text.splitlines(True), 'id': hashlib.sha256(text.encode()).hexdigest()[:12]}
    if kind == 'code':
        c.update(execution_count=None, outputs=[])
    return c


def write(slug, worker, extra_files, args_code, inputs, timeout, title, packages='["scipy","lightgbm"]', file_paths=None, datasets=(), also=()):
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
    for w2, av, to2 in also:   # extra worker after the main one; its failure must not lose the main outputs
        run += (f"r2=subprocess.run([sys.executable,str(PROJECT/'isolated_catalog_runtime.py'),'--worker',str(PROJECT/{w2!r}),'--pinned',str(PINNED),"
                f"'--extra-packages-json',{packages!r},'--timeout-seconds','{to2}','--args-json',json.dumps({av})],timeout={to2+300})\n"
                f"(OUT/{w2+'.returncode'!r}).write_text(str(r2.returncode))\n")
    for s in (setup, run):
        ast.parse(s)
    folder = BASE/'kaggle'/slug; folder.mkdir(parents=True, exist_ok=True)
    nb = {'nbformat': 4, 'nbformat_minor': 5, 'metadata': {'kernelspec': {'name': 'python3', 'language': 'python', 'display_name': 'Python 3'}},
          'cells': [cell('markdown', f'# {title}\n'), cell('code', setup), cell('code', run)]}
    (folder/'notebook.ipynb').write_text(json.dumps(nb, indent=1))
    (folder/'kernel-metadata.json').write_text(json.dumps({'id': 'develuse/'+slug, 'title': slug.replace('-', ' '), 'code_file': 'notebook.ipynb',
        'language': 'python', 'kernel_type': 'notebook', 'is_private': True, 'enable_gpu': False, 'enable_tpu': False, 'enable_internet': False,
        'dataset_sources': ['develuse/casmi26-ensemble-assets', *datasets], 'competition_sources': ['enveda-CASMI26-molecule-id-mass-spectra'],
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
files = ['harness.py', 'harness_v3.py', 'harness_v4.py', 'fragment_contract_v2.py', 'fragment_contract_v3.py', 'entropy_similarity.py']
inputs = ['develuse/casmi26-fragment-ablation-and-audit', 'develuse/casmi26-canonical-structure-cache']
for part in [t for t in (sys.argv[1:] or ['eval', 'train']) if t in ('eval', 'train')]:
    write(f'casmi26-audit-v4-np-{part}', 'harness_v4.py', files, f"PART={part!r}\n"+panel_args, inputs, 41000,
          f'CASMI26 harness v4 NP protocol ({part}): natural products from public libraries in COCONUT, fresh DEV/HOLDOUT/TRAIN, class-simulated panels')
TORCH = json.dumps(["scipy", "lightgbm", "torch", "sympy", "mpmath", "networkx", "jinja2", "markupsafe", "filelock", "fsspec", "nvidia", "triton", "functorch", "torchgen"])
if 'fpscore' in sys.argv[1:]:
    write('casmi26-audit-v4-fpscore', 'fp_score.py', files+['fp_score.py'], panel_args.replace("'--part',PART,'--budget','39000']", "'--protocol','v4']") +
          "FPNET=next(INPUT.rglob('fpnet_config.json')).parent;EP=next(INPUT.rglob('v3_report_eval.json')).parent;TP=next(INPUT.rglob('v3_report_train.json')).parent\n"
          "args+=['--fpnet',str(FPNET),'--eval-panels',str(EP),'--train-panels',str(TP)]\n",
          inputs+['develuse/casmi26-audit-v4-np-eval', 'develuse/casmi26-audit-v4-np-train', 'develuse/casmi26-fpnet-foldsafe-v4'], 30000,
          'CASMI26 harness v4: fold-safe-v4 fingerprint scores for every NP panel candidate (fp32 CPU)', packages=TORCH,
          file_paths={'fpnet_train.py': ROOT/'experiments/fpnet_20261119/fpnet_train.py'})
if 'analysis' in sys.argv[1:]:
    write('casmi26-audit-v4-analysis', 'analyze_v4.py', ['analyze_v3.py', 'analyze_v4.py', 'selection_guard.py'],
          "EVAL=next(INPUT.rglob('v3_report_eval.json')).parent;TRAINP=next(INPUT.rglob('v3_report_train.json')).parent\n"
          "FPS=[p.parent for p in INPUT.rglob('fp_score_report.json')]\n"
          "args=['--eval',str(EVAL),'--train',str(TRAINP),'--out',str(OUT)]+(['--fp',str(FPS[0])] if FPS else [])\n",
          ['develuse/casmi26-audit-v4-np-eval', 'develuse/casmi26-audit-v4-np-train', 'develuse/casmi26-audit-v4-fpscore'], 20000,
          'CASMI26 harness v4 analysis: NP DEV selection (pre-registered), HOLDOUT once, final_config for the competition notebook')
if 'popdev' in sys.argv[1:]:
    write('casmi26-audit-v4-popdev', 'pop_on_ranker_dev.py', ['analyze_v3.py', 'analyze_v4.py', 'selection_guard.py', 'pop_on_ranker_dev.py'],
          "EVAL=next(INPUT.rglob('v3_report_eval.json')).parent;FP=next(INPUT.rglob('fp_score_report.json')).parent\n"
          "RK=next(p.parent for p in INPUT.rglob('final_config.json'));POP=next(INPUT.rglob('pool_popularity.csv'))\n"
          "args=['--eval',str(EVAL),'--fp',str(FP),'--rankers',str(RK),'--pop',str(POP),'--out',str(OUT)]\n",
          ['develuse/casmi26-audit-v4-np-eval', 'develuse/casmi26-audit-v4-fpscore', 'develuse/casmi26-audit-v4-analysis'], 6000,
          'CASMI26 harness v4: documentation prior on top of the R+fp winner, NP DEV only (pre-registered, HOLDOUT never read)',
          datasets=('dmitriigluzdov/casmi26-pubchem-popularity-prior',))
if 'popdev-own' in sys.argv[1:]:   # zero-trust 21-11: same pre-registered test with OUR PubChem prior (NCBI FTP build)
    write('casmi26-audit-v4-popdev-own', 'pop_on_ranker_dev.py', ['analyze_v3.py', 'analyze_v4.py', 'selection_guard.py', 'pop_on_ranker_dev.py'],
          "EVAL=next(INPUT.rglob('v3_report_eval.json')).parent;FP=next(INPUT.rglob('fp_score_report.json')).parent\n"
          "RK=next(p.parent for p in INPUT.rglob('final_config.json'));POP=next(INPUT.rglob('own_pool_popularity.csv'))\n"
          "assert not list(INPUT.rglob('pool_popularity.csv')),'third-party prior attached'\n"
          "args=['--eval',str(EVAL),'--fp',str(FP),'--rankers',str(RK),'--pop',str(POP),'--out',str(OUT)]\n",
          ['develuse/casmi26-audit-v4-np-eval', 'develuse/casmi26-audit-v4-fpscore', 'develuse/casmi26-audit-v4-analysis', 'develuse/casmi26-own-prior-fast'], 6000,
          'CASMI26 harness v4: OWN documentation prior (NCBI FTP rebuild) on top of R+fp, NP DEV only (pre-registered, HOLDOUT never read)')
if 'cascade' in sys.argv[1:]:
    write('casmi26-audit-v4-cascade', 'cascade_dev.py', ['analyze_v3.py', 'analyze_v4.py', 'selection_guard.py', 'cascade_dev.py'],
          "EVAL=next(INPUT.rglob('v3_report_eval.json')).parent;TRAINP=next(INPUT.rglob('v3_report_train.json')).parent\n"
          "FP=next(INPUT.rglob('fp_score_report.json')).parent;RK=next(p.parent for p in INPUT.rglob('final_config.json'))\n"
          "POP=next(INPUT.rglob('pool_popularity.csv'))\n"
          "args=['--eval',str(EVAL),'--train',str(TRAINP),'--fp',str(FP),'--rankers',str(RK),'--pop',str(POP),'--out',str(OUT)]\n",
          ['develuse/casmi26-audit-v4-np-eval', 'develuse/casmi26-audit-v4-np-train', 'develuse/casmi26-audit-v4-fpscore',
           'develuse/casmi26-audit-v4-analysis'], 20000,
          'CASMI26 harness v4: cascade (class/coverage routers, per-level rankers, path ensemble) and answer bands, NP DEV only (pre-registered)',
          datasets=('dmitriigluzdov/casmi26-pubchem-popularity-prior',))
if 'noise' in sys.argv[1:]:   # pre-registered 21-11: E1a/E1b noise correction, NP DEV only
    for var in ('E1a', 'E1b'):
        write(f'casmi26-audit-v4-noise-{var.lower()}', 'harness_v4_noise.py', files+['harness_v4_noise.py'], "PART='eval'\n"+panel_args.replace("'--budget','39000'", "'--budget','30000'"),
              inputs, 34000, f'CASMI26 harness v4 NP DEV with noise correction {var} (pre-registered; HOLDOUT not computed)',
              file_paths={'noise_variant.txt': BASE/'kaggle'/f'noise_variant_{var}.txt'})
if 'noise-analysis' in sys.argv[1:]:
    write('casmi26-audit-v4-noise-analysis', 'analyze_noise.py', ['analyze_v3.py', 'analyze_v4.py', 'selection_guard.py', 'analyze_noise.py'],
          "pin=lambda name,slug: next(p.parent for p in INPUT.rglob(name) if slug in str(p))\n"
          "BASEP=pin('v3_report_eval.json','np-eval');E1A=pin('v3_report_eval.json','noise-e1a');E1B=pin('v3_report_eval.json','noise-e1b')\n"
          "FP=pin('fp_score_report.json','fpscore');RK=pin('final_config.json','v4-analysis');POP=next(INPUT.rglob('pool_popularity.csv'))\n"
          "args=['--base',str(BASEP),'--fp',str(FP),'--rankers',str(RK),'--pop',str(POP),'--out',str(OUT),'--variant','E1a='+str(E1A),'--variant','E1b='+str(E1B)]\n",
          ['develuse/casmi26-audit-v4-np-eval', 'develuse/casmi26-audit-v4-noise-e1a', 'develuse/casmi26-audit-v4-noise-e1b',
           'develuse/casmi26-audit-v4-fpscore', 'develuse/casmi26-audit-v4-analysis'], 9000,
          'CASMI26 harness v4: noise correction E1a/E1b vs baseline, NP DEV, frozen V4 rule and R+fp+pop (pre-registered)',
          datasets=('dmitriigluzdov/casmi26-pubchem-popularity-prior',))
if 'np-expansion' in sys.argv[1:]:   # owner 21-11: datasets for the 1-billion route; novel-NP candidates by one tailoring step
    write('casmi26-np-expansion', 'build_np_expansion.py', [], "CAT=next(INPUT.rglob('coconut_catalog.parquet'))\nargs=['--catalog',str(CAT),'--out',str(OUT),'--holdout-permille','5','--max-sites','3','--workers','4']\n",
          [], 12000, 'CASMI26 in-silico natural-product expansion (one biochemical tailoring step) with built-in regeneration test',
          file_paths={'build_np_expansion.py': ROOT/'experiments/candidate_expansion/build_np_expansion.py'})
if 't9-expansion' in sys.argv[1:]:   # T9 phase 1 (pre-registered 22-11): NP DEV held out as class 3; regeneration + window pressure + parent prior
    DEVK = (ROOT/'experiments/candidate_expansion/t9_np_dev_keys.json').read_text()
    write('casmi26-t9-expansion', 'build_np_expansion.py', [], "CAT=next(INPUT.rglob('coconut_catalog.parquet'));PRI=next(INPUT.rglob('own_pool_popularity.parquet'))\n"
          "HK=OUT/'t9_np_dev_keys.json';HK.write_text(" + repr(DEVK) + ")\n"
          "args=['--catalog',str(CAT),'--out',str(OUT),'--holdout-keys',str(HK),'--prior',str(PRI),'--max-sites','3','--workers','4']\n",
          ['develuse/casmi26-own-prior-fast'], 12000, 'CASMI26 T9 phase 1: NP expansion with NP DEV held out as class 3 (coverage, window pressure, parent prior)',
          file_paths={'build_np_expansion.py': ROOT/'experiments/candidate_expansion/build_np_expansion.py'})
if 't9-panels' in sys.argv[1:]:   # T9 phase 2a (pre-registered 22-11): NP DEV panels with expansion and a real novel condition, clean; 2 parallel halves
    for part in (0, 1):
        write(f'casmi26-t9-panels-p{part}', 'harness_t9_np.py', files+['harness_t9.py', 'harness_t9_np.py', 'fp_score.py'],
              "PART='eval'\n"+panel_args.replace("'--budget','39000'", "'--budget','40000'")+"EXPD=next(INPUT.rglob('t9_report.json')).parent\n"
              "FPNET=next(p.parent for p in INPUT.rglob('fpnet_config.json') if (p.parent/'fpnet_excluded_identities.json').exists())\n"
              f"args+=['--expansion',str(EXPD),'--t9-cap','300','--fpnet',str(FPNET),'--t9-part','{part}','--t9-nparts','2']\n",
              inputs+['develuse/casmi26-t9-expansion', 'develuse/casmi26-fpnet-foldsafe-v4'], 41500,
              f'CASMI26 T9 phase 2a part {part}/2: NP DEV panels with NP expansion; novel condition; fold-safe FPNet in-line',
              packages=TORCH, file_paths={'fpnet_train.py': ROOT/'experiments/fpnet_20261119/fpnet_train.py'})
if 't2u-panels' in sys.argv[1:]:   # T2u (pre-registered 23-11): T9 panels + query-conditioned derivatization products; 2 parallel halves
    for part in (0, 1):
        write(f'casmi26-t2u-panels-p{part}', 'harness_t9_np.py', files+['harness_t9.py', 'harness_t9_np.py', 'fp_score.py'],
              "PART='eval'\n"+panel_args.replace("'--budget','39000'", "'--budget','40000'")+"EXPD=next(INPUT.rglob('t9_report.json')).parent\n"
              "FPNET=next(p.parent for p in INPUT.rglob('fpnet_config.json') if (p.parent/'fpnet_excluded_identities.json').exists())\n"
              f"args+=['--expansion',str(EXPD),'--t9-cap','300','--fpnet',str(FPNET),'--t9-part','{part}','--t9-nparts','2','--t2-k','80','--t2-two-step-top','20']\n",
              inputs+['develuse/casmi26-t9-expansion', 'develuse/casmi26-fpnet-foldsafe-v4'], 41500,
              f'CASMI26 T2u part {part}/2: T9 NP DEV panels plus query-conditioned derivatization products (pre-registered 23-11)',
              packages=TORCH, file_paths={'fpnet_train.py': ROOT/'experiments/fpnet_20261119/fpnet_train.py', 't2_regen.py': ROOT/'experiments/candidate_expansion/t2_regen.py'})
if 't9-analysis' in sys.argv[1:]:   # T9 phase 2 analysis (pre-registered 22-11)
    write('casmi26-t9-analysis', 'analyze_t9.py', ['analyze_v3.py', 'analyze_v4.py', 'selection_guard.py', 'analyze_t9.py'],
          "pin=lambda name,slug: next(p.parent for p in INPUT.rglob(name) if slug in str(p))\n"
          "T9S=[str(p.parent) for p in INPUT.rglob('t9_report_eval.json')];BASEP=pin('v3_report_eval.json','np-eval');FP=pin('fp_score_report.json','fpscore')\n"
          "RK=pin('final_config.json','v4-analysis');POP=next(INPUT.rglob('own_pool_popularity.csv'));POPF=next(INPUT.rglob('own_pool_popularity.parquet'))\n"
          "assert not list(INPUT.rglob('pool_popularity.csv')),'third-party prior attached'\n"
          "args=[x for d in T9S for x in ('--t9',d)]+['--base',str(BASEP),'--fp',str(FP),'--rankers',str(RK),'--pop',str(POP),'--popfull',str(POPF),'--out',str(OUT)]\n",
          ['develuse/casmi26-t9-panels-p0', 'develuse/casmi26-t9-panels-p1', 'develuse/casmi26-audit-v4-np-eval', 'develuse/casmi26-audit-v4-fpscore', 'develuse/casmi26-audit-v4-analysis',
           'develuse/casmi26-own-prior-fast'], 9000, 'CASMI26 T9 phase 2 analysis: E0/E1/E2 on NP DEV with a real novel condition (pre-registered)')
if 'np-expansion-full' in sys.argv[1:]:   # test-time expansion (22-11 slot plan): all COCONUT parents, no hold-out, parent_key per product
    write('casmi26-np-expansion-full', 'build_np_expansion.py', [], "CAT=next(INPUT.rglob('coconut_catalog.parquet'))\nargs=['--catalog',str(CAT),'--out',str(OUT),'--holdout-permille','0','--max-sites','3','--workers','4']\n",
          [], 12000, 'CASMI26 NP expansion for test-time candidates: one tailoring step on all COCONUT parents, parent_key per product',
          file_paths={'build_np_expansion.py': ROOT/'experiments/candidate_expansion/build_np_expansion.py'})
if 't9-r1' in sys.argv[1:]:   # R1/T4 (pre-registered 23-11): rank-1 protection vs new sources + within-formula reorder, T9 NP DEV
    write('casmi26-t9-r1', 'analyze_t9_r1.py', ['analyze_v3.py', 'analyze_v4.py', 'selection_guard.py', 'analyze_t9.py', 'analyze_t9_r1.py'],
          "pin=lambda name,slug: next(p.parent for p in INPUT.rglob(name) if slug in str(p))\n"
          "T9S=[str(p.parent) for p in INPUT.rglob('t9_report_eval.json')];RK=pin('final_config.json','v4-analysis')\n"
          "POP=next(INPUT.rglob('own_pool_popularity.csv'));POPF=next(INPUT.rglob('own_pool_popularity.parquet'))\n"
          "assert not list(INPUT.rglob('pool_popularity.csv')),'third-party prior attached'\n"
          "args=[x for d in T9S for x in ('--t9',d)]+['--rankers',str(RK),'--pop',str(POP),'--popfull',str(POPF),'--out',str(OUT)]\n",
          ['develuse/casmi26-t9-panels-p0', 'develuse/casmi26-t9-panels-p1', 'develuse/casmi26-audit-v4-analysis', 'develuse/casmi26-own-prior-fast'],
          9000, 'CASMI26 R1/T4: rank-1 protection against expansion candidates and within-formula reordering on T9 NP DEV (pre-registered 23-11)')
if 't2-regen' in sys.argv[1:]:   # T2 (pre-registered 23-11): query-conditioned bidirectional derivatization, regeneration on the 324 NP DEV identities
    DEVK = (ROOT/'experiments/candidate_expansion/t9_np_dev_keys.json').read_text()
    write('casmi26-t2-regen', 't2_regen.py', [], "TRAIN=next(INPUT.rglob('train.parquet'))\nHK=OUT/'t9_np_dev_keys.json';HK.write_text(" + repr(DEVK) + ")\n"
          "args=['--train',str(TRAIN),'--keys',str(HK),'--out',str(OUT),'--k','80','--workers','4']\n",
          [], 30000, 'CASMI26 T2: query-conditioned bidirectional derivatization from spectral analogs, regeneration test on NP DEV (pre-registered 23-11)',
          file_paths={'t2_regen.py': ROOT/'experiments/candidate_expansion/t2_regen.py'})
if 't1-train' in sys.argv[1:]:   # T1 (pre-registered 23-11): generative forward fragmentation D-MPNN, Kaggle GPU (bounded)
    write('casmi26-t1-train', 'train_t1.py', [], "TRAIN=next(INPUT.rglob('train.parquet'))\n"
          "FPNET=next(p.parent for p in INPUT.rglob('fpnet_config.json') if (p.parent/'fpnet_excluded_identities.json').exists())\n"
          "args=['--train',str(TRAIN),'--fpnet',str(FPNET),'--out',str(OUT),'--max-structures','40000','--epochs','2','--budget','18000','--workers','4']\n",
          ['develuse/casmi26-fpnet-foldsafe-v4'], 19000, 'CASMI26 T1: own generative forward fragmentation model (D-MPNN, protonation-site mixture), train + pre-registered isomer-pair evaluation',
          packages=TORCH, file_paths={'train_t1.py': ROOT/'experiments/forward_t1/train_t1.py', 't1_fragments.py': ROOT/'experiments/forward_t1/t1_fragments.py',
                                      't1_model.py': ROOT/'experiments/forward_t1/t1_model.py', 'fpnet_train.py': ROOT/'experiments/fpnet_20261119/fpnet_train.py'})
if 'm1-pubchem' in sys.argv[1:]:   # plan 23-11 step 1 (H1): PubChem coverage / recall@K / formula-filter effect for NP DEV + NP examples
    DEVK = (ROOT/'experiments/candidate_expansion/t9_np_dev_keys.json').read_text()
    write('casmi26-m1-pubchem', 'm1_pubchem_coverage.py', [], "TRAIN=next(INPUT.rglob('train.parquet'));LAYER=next(INPUT.rglob('pubchem_own_0300.parquet')).parent\n"
          "FPNET=next(p.parent for p in INPUT.rglob('fpnet_config.json') if (p.parent/'fpnet_excluded_identities.json').exists())\n"
          "HK=OUT/'t9_np_dev_keys.json';HK.write_text(" + repr(DEVK) + ")\n"
          "args=['--layer',str(LAYER),'--train',str(TRAIN),'--fpnet',str(FPNET),'--keys',str(HK),'--out',str(OUT)]\n",
          ['develuse/casmi26-own-pubchem', 'develuse/casmi26-fpnet-foldsafe-v4'], 30000, 'CASMI26 M1: own PubChem coverage and pre-ranking recall for novel-class truths (plan 23-11)',
          packages=TORCH, file_paths={'m1_pubchem_coverage.py': ROOT/'experiments/own_assets/m1_pubchem_coverage.py', 'fpnet_train.py': ROOT/'experiments/fpnet_20261119/fpnet_train.py'})
for _tag, _parts in (('t2u-analysis', ['p0', 'p1']), ('t2u-interim', ['p0'])):
    if _tag in sys.argv[1:]:   # T2u analysis (pre-registered 23-11); interim = p0 only (exploratory, not a decision)
        write(f'casmi26-{_tag}', 'analyze_t2u.py', ['analyze_v3.py', 'analyze_v4.py', 'selection_guard.py', 'analyze_t9.py', 'analyze_t2u.py'],
              "pin=lambda name,slug: next(p.parent for p in INPUT.rglob(name) if slug in str(p))\n"
              "PAN=sorted({str(p.parent.parent) for p in INPUT.rglob('panels/*.parquet') if 't2u-panels' in str(p)});RK=pin('final_config.json','v4-analysis')\n"
              "POP=next(INPUT.rglob('own_pool_popularity.csv'));POPF=next(INPUT.rglob('own_pool_popularity.parquet'))\n"
              "assert not list(INPUT.rglob('pool_popularity.csv')),'third-party prior attached'\n"
              "args=[x for d in PAN for x in ('--panels',d)]+['--rankers',str(RK),'--pop',str(POP),'--popfull',str(POPF),'--out',str(OUT)]\n",
              [f'develuse/casmi26-t2u-panels-{q}' for q in _parts]+['develuse/casmi26-audit-v4-analysis', 'develuse/casmi26-own-prior-fast'], 9000,
              f'CASMI26 T2u analysis ({"+".join(_parts)}): E1+T2 vs E1, raw and corrected novel truth (pre-registered 23-11)')
if 'ppd' in sys.argv[1:]:   # PPD (pre-registered 23-11): parent-prior delta, corrected treatment, T2u panels p0+p1
    write('casmi26-ppd', 'analyze_ppd.py', ['analyze_v3.py', 'analyze_v4.py', 'selection_guard.py', 'analyze_t9.py', 'analyze_t2u.py', 'analyze_ppd.py'],
          "pin=lambda name,slug: next(p.parent for p in INPUT.rglob(name) if slug in str(p))\n"
          "PAN=sorted({str(p.parent.parent) for p in INPUT.rglob('panels/*.parquet') if 't2u-panels' in str(p)});RK=pin('final_config.json','v4-analysis')\n"
          "POP=next(INPUT.rglob('own_pool_popularity.csv'));POPF=next(INPUT.rglob('own_pool_popularity.parquet'))\n"
          "args=[x for d in PAN for x in ('--panels',d)]+['--rankers',str(RK),'--pop',str(POP),'--popfull',str(POPF),'--out',str(OUT)]\n",
          ['develuse/casmi26-t2u-panels-p0', 'develuse/casmi26-t2u-panels-p1', 'develuse/casmi26-audit-v4-analysis', 'develuse/casmi26-own-prior-fast'], 9000,
          'CASMI26 PPD: parent-prior delta for generated candidates, corrected novel truth, cross-fitted (pre-registered 23-11)')
if 'h1-panels' in sys.argv[1:]:   # H1 (pre-registered 23-11): T9 NP DEV panels + own PubChem channel top-500 (pc_rank kept), no T2
    for part in (0, 1):
        write(f'casmi26-h1-panels-p{part}', 'harness_t9_np.py', files+['harness_t9.py', 'harness_t9_np.py', 'fp_score.py'],
              "PART='eval'\n"+panel_args.replace("'--budget','39000'", "'--budget','40000'")+"EXPD=next(INPUT.rglob('t9_report.json')).parent\n"
              "FPNET=next(p.parent for p in INPUT.rglob('fpnet_config.json') if (p.parent/'fpnet_excluded_identities.json').exists())\n"
              "LAYER=next(INPUT.rglob('pubchem_own_0300.parquet')).parent\n"
              f"args+=['--expansion',str(EXPD),'--t9-cap','300','--fpnet',str(FPNET),'--t9-part','{part}','--t9-nparts','2','--pubchem-layer',str(LAYER),'--pubchem-k','500','--pubchem-popw','0.3','--pubchem-k2','300']\n",
              inputs+['develuse/casmi26-t9-expansion', 'develuse/casmi26-fpnet-foldsafe-v4', 'develuse/casmi26-own-pubchem'], 41500,
              f'CASMI26 H1 part {part}/2: T9 NP DEV panels plus own PubChem channel (top-500, ranks kept), pre-registered 23-11',
              packages=TORCH, file_paths={'fpnet_train.py': ROOT/'experiments/fpnet_20261119/fpnet_train.py', 't2_regen.py': ROOT/'experiments/candidate_expansion/t2_regen.py'})
if 'h1-analysis' in sys.argv[1:]:
    write('casmi26-h1-analysis', 'analyze_h1.py', ['analyze_v3.py', 'analyze_v4.py', 'selection_guard.py', 'analyze_t9.py', 'analyze_t2u.py', 'analyze_h1.py'],
          "pin=lambda name,slug: next(p.parent for p in INPUT.rglob(name) if slug in str(p))\n"
          "PAN=sorted({str(p.parent.parent) for p in INPUT.rglob('panels/*.parquet') if 'h1-panels' in str(p)});RK=pin('final_config.json','v4-analysis')\n"
          "POP=next(INPUT.rglob('own_pool_popularity.csv'));POPF=next(INPUT.rglob('own_pool_popularity.parquet'))\n"
          "args=[x for d in PAN for x in ('--panels',d)]+['--rankers',str(RK),'--pop',str(POP),'--popfull',str(POPF),'--out',str(OUT)]\n",
          ['develuse/casmi26-h1-panels-p0', 'develuse/casmi26-h1-panels-p1', 'develuse/casmi26-audit-v4-analysis', 'develuse/casmi26-own-prior-fast'], 9000,
          'CASMI26 H1 analysis: own PubChem channel K=150/300/500 vs E1, corrected novel truth, cross-fitted (pre-registered 23-11)')
if 'h1-incumbent' in sys.argv[1:]:   # Z1 (pre-registered 23-11 by zcode, AUDIT "Z1", before any H1 output): every H1 arm against the incumbent PC150 (= V12 configuration)
    write('casmi26-h1-incumbent', 'analyze_h1_incumbent.py', ['analyze_v3.py', 'analyze_v4.py', 'selection_guard.py', 'analyze_t9.py', 'analyze_t2u.py', 'analyze_h1_incumbent.py'],
          "pin=lambda name,slug: next(p.parent for p in INPUT.rglob(name) if slug in str(p))\n"
          "PAN=sorted({str(p.parent.parent) for p in INPUT.rglob('panels/*.parquet') if 'h1-panels' in str(p)});RK=pin('final_config.json','v4-analysis')\n"
          "POP=next(INPUT.rglob('own_pool_popularity.csv'));POPF=next(INPUT.rglob('own_pool_popularity.parquet'))\n"
          "args=[x for d in PAN for x in ('--panels',d)]+['--rankers',str(RK),'--pop',str(POP),'--popfull',str(POPF),'--out',str(OUT)]\n",
          ['develuse/casmi26-h1-panels-p0', 'develuse/casmi26-h1-panels-p1', 'develuse/casmi26-audit-v4-analysis', 'develuse/casmi26-own-prior-fast'], 9000,
          'CASMI26 H1 incumbent comparison: every H1 arm against PC150 (V12 configuration), corrected novel truth, paired (pre-registered 23-11, zcode)')
if 'h1-docstrata' in sys.argv[1:]:   # Z3 (zcode, 23-11, exploratory): novel truths by delivery route and documentation quartile; retrieval versus ranking
    write('casmi26-h1-docstrata', 'analyze_h1_docstrata.py', ['analyze_v3.py', 'analyze_v4.py', 'selection_guard.py', 'analyze_t9.py', 'analyze_t2u.py', 'analyze_h1_docstrata.py'],
          "pin=lambda name,slug: next(p.parent for p in INPUT.rglob(name) if slug in str(p))\n"
          "PAN=sorted({str(p.parent.parent) for p in INPUT.rglob('panels/*.parquet') if 'h1-panels' in str(p)});RK=pin('final_config.json','v4-analysis')\n"
          "POP=next(INPUT.rglob('own_pool_popularity.csv'));POPF=next(INPUT.rglob('own_pool_popularity.parquet'))\n"
          "args=[x for d in PAN for x in ('--panels',d)]+['--rankers',str(RK),'--pop',str(POP),'--popfull',str(POPF),'--out',str(OUT)]\n",
          ['develuse/casmi26-h1-panels-p0', 'develuse/casmi26-h1-panels-p1', 'develuse/casmi26-audit-v4-analysis', 'develuse/casmi26-own-prior-fast'], 9000,
          'CASMI26 H1 documentation strata: novel truths by route and documentation quartile, recall and MRR per arm (exploratory, zcode 23-11)')
if 't2u-train-panels' in sys.argv[1:]:   # H2a (pre-registered 23-11): TRAIN panels with broad expansion + T2 for a ranker retrain; 3 parallel parts
    for part in (0, 1, 2):
        write(f'casmi26-t2u-train-p{part}', 'harness_t9_np.py', files+['harness_t9.py', 'harness_t9_np.py', 'fp_score.py'],
              "PART='train'\n"+panel_args.replace("'--budget','39000'", "'--budget','40000'")+"EXPD=next(INPUT.rglob('t9_report.json')).parent\n"
              "FPNET=next(p.parent for p in INPUT.rglob('fpnet_config.json') if (p.parent/'fpnet_excluded_identities.json').exists())\n"
              f"args+=['--expansion',str(EXPD),'--t9-cap','450','--fpnet',str(FPNET),'--t9-part','{part}','--t9-nparts','3','--t9-split','TRAIN','--t2-k','80','--t2-two-step-top','20']\n",
              inputs+['develuse/casmi26-t9-expansion', 'develuse/casmi26-fpnet-foldsafe-v4'], 41500,
              f'CASMI26 H2a TRAIN part {part}/3: NP TRAIN panels with expansion + T2 (novel condition) for a ranker retrain (pre-registered 23-11)',
              packages=TORCH, file_paths={'fpnet_train.py': ROOT/'experiments/fpnet_20261119/fpnet_train.py', 't2_regen.py': ROOT/'experiments/candidate_expansion/t2_regen.py'})
if 'h2a' in sys.argv[1:]:   # H2a (pre-registered 23-11): retrain on TRAIN panels with generated/novel rows, evaluate on T2u DEV panels
    write('casmi26-h2a', 'analyze_h2a.py', ['analyze_v3.py', 'analyze_v4.py', 'selection_guard.py', 'analyze_t9.py', 'analyze_h2a.py'],
          "pin=lambda name,slug: next(p.parent for p in INPUT.rglob(name) if slug in str(p))\n"
          "TRP=sorted({str(p.parent.parent) for p in INPUT.rglob('panels/*.parquet') if 't2u-train' in str(p)})\n"
          "EVP=sorted({str(p.parent.parent) for p in INPUT.rglob('panels/*.parquet') if 't2u-panels' in str(p)});RK=pin('final_config.json','v4-analysis')\n"
          "POP=next(INPUT.rglob('own_pool_popularity.csv'));POPF=next(INPUT.rglob('own_pool_popularity.parquet'))\n"
          "args=[x for d in TRP for x in ('--train',d)]+[x for d in EVP for x in ('--eval',d)]+['--rankers',str(RK),'--pop',str(POP),'--popfull',str(POPF),'--out',str(OUT)]\n"
          # HX-00 (hybrid campaign): corrected/exposure-checked panel contract on the same inputs, second worker, no change to analyze_h2a
          "FIT=next(p.parent.parent for p in INPUT.rglob('panels/*.parquet') if 'v4-np-train' in str(p))\n"
          "TRAIN=next((p for p in INPUT.rglob('train.parquet') if 'enveda' in str(p).lower()),None) or next(INPUT.rglob('train.parquet'))\n"
          "EXCL=next(p for p in INPUT.rglob('fpnet_excluded_identities.json') if 'foldsafe-v4' in str(p));FRESH=next(p.parent for p in INPUT.rglob('fresh_np_manifest.parquet'))\n"
          "args2=[x for d in TRP for x in ('--train',d)]+[x for d in EVP for x in ('--eval',d)]+['--rankers',str(RK),'--pop',str(POP),'--popfull',str(POPF),'--fit-train',str(FIT),"
          "'--comp-train',str(TRAIN),'--fpnet-excl',str(EXCL),'--fresh',str(FRESH),'--out',str(OUT/'hx00')]\n",
          ['develuse/casmi26-t2u-train-p0', 'develuse/casmi26-t2u-train-p1', 'develuse/casmi26-t2u-train-p2', 'develuse/casmi26-t2u-panels-p0', 'develuse/casmi26-t2u-panels-p1',
           'develuse/casmi26-audit-v4-analysis', 'develuse/casmi26-own-prior-fast', 'develuse/casmi26-audit-v4-np-train', 'develuse/casmi26-fpnet-foldsafe-v4',
           'develuse/casmi26-fresh-np-manifest'], 20000,
          'CASMI26 H2a: ranker retrain with generated candidates and novel truths (class-share weighted), evaluated on T2u DEV (pre-registered 23-11)',
          file_paths={'corrected_panels.py': ROOT/'experiments/hybrid_campaign_20261123/corrected_panels.py'}, also=[('corrected_panels.py', 'args2', 9000)])
if 'hx00b' in sys.argv[1:]:   # HX-00b (24-11): rk/fusion carry the novel truth's catalogue COCONUT flag -> recompute with the frozen engine, re-evaluate PROD/H2b/H2c
    BT = ROOT/'experiments/breakthrough_20261123'
    write('casmi26-hx00b-rk-leak', 'hx00b_rk_leak.py', ['analyze_v3.py', 'analyze_v4.py', 'selection_guard.py', 'analyze_t9.py'],
          "pin=lambda name,slug: next(p.parent for p in INPUT.rglob(name) if slug in str(p))\n"
          "T2U=sorted({str(p.parent.parent) for p in INPUT.rglob('panels/*.parquet') if 't2u-panels' in str(p)})\n"
          "H1=sorted({str(p.parent.parent) for p in INPUT.rglob('panels/*.parquet') if 'h1-panels' in str(p)});RK=pin('final_config.json','v4-analysis')\n"
          "ENG=next(p for p in INPUT.rglob('experimental_ranker.txt') if hashlib.file_digest(p.open('rb'),'sha256').hexdigest()=='e82e37753b61d1fc5a9ac1da665a25eac44fb7a97449e93ec30d9f0659a3c5ff')\n"
          "H2B=next(p.parent.parent for p in INPUT.rglob('H2b_nococo/features.json'));H2C=next(p.parent.parent for p in INPUT.rglob('H2c_spec_only/features.json'))\n"
          "POP=next(INPUT.rglob('own_pool_popularity.csv'));POPF=next(INPUT.rglob('own_pool_popularity.parquet'))\n"
          "assert len(T2U)==2 and len(H1)==2,(T2U,H1)\n"
          "args=[x for d in T2U for x in ('--t2u',d)]+[x for d in H1 for x in ('--h1',d)]+['--rankers',str(RK),'--h2b',str(H2B),'--h2c',str(H2C),'--engine',str(ENG),'--pop',str(POP),'--popfull',str(POPF),'--out',str(OUT)]\n",
          ['develuse/casmi26-t2u-panels-p0', 'develuse/casmi26-t2u-panels-p1', 'develuse/casmi26-h1-panels-p0', 'develuse/casmi26-h1-panels-p1',
           'develuse/casmi26-audit-v4-analysis', 'develuse/casmi26-own-prior-fast', 'develuse/casmi26-h2b-ranker', 'develuse/casmi26-h2c-modelg', 'develuse/casmi26-fragment-ablation-and-audit'], 9000,
          'CASMI26 HX-00b: rk/fusion truth-row COCONUT leak, recomputed with the frozen engine; PROD/H2b/H2c re-evaluated (24-11)',
          file_paths={'hx00b_rk_leak.py': ROOT/'experiments/hybrid_campaign_20261123/hx00b_rk_leak.py', 'analyze_h2b.py': BT/'analyze_h2b.py', 'analyze_h2c.py': BT/'analyze_h2c.py'})
if 'h2e' in sys.argv[1:]:   # H2e (24-11): H2b recipe retrained/evaluated with rk/fusion free of the truth-row COCONUT leak
    BT = ROOT/'experiments/breakthrough_20261123'; HC = ROOT/'experiments/hybrid_campaign_20261123'
    write('casmi26-h2e-rkfix', 'h2e_rkfix.py', ['analyze_v3.py', 'analyze_v4.py', 'selection_guard.py', 'analyze_t9.py', 'analyze_h2a.py'],
          "pin=lambda name,slug: next(p.parent for p in INPUT.rglob(name) if slug in str(p))\n"
          "TRP=sorted({str(p.parent.parent) for p in INPUT.rglob('panels/*.parquet') if 't2u-train' in str(p)})\n"
          "T2U=sorted({str(p.parent.parent) for p in INPUT.rglob('panels/*.parquet') if 't2u-panels' in str(p)})\n"
          "H1=sorted({str(p.parent.parent) for p in INPUT.rglob('panels/*.parquet') if 'h1-panels' in str(p)});RK=pin('final_config.json','v4-analysis')\n"
          "ENG=next(p for p in INPUT.rglob('experimental_ranker.txt') if hashlib.file_digest(p.open('rb'),'sha256').hexdigest()=='e82e37753b61d1fc5a9ac1da665a25eac44fb7a97449e93ec30d9f0659a3c5ff')\n"
          "H2B=next(p.parent.parent for p in INPUT.rglob('H2b_nococo/features.json'))\n"
          "POP=next(INPUT.rglob('own_pool_popularity.csv'));POPF=next(INPUT.rglob('own_pool_popularity.parquet'))\n"
          "assert len(TRP)==3 and len(T2U)==2 and len(H1)==2,(TRP,T2U,H1)\n"
          "args=[x for d in TRP for x in ('--train',d)]+[x for d in T2U for x in ('--t2u',d)]+[x for d in H1 for x in ('--h1',d)]+['--rankers',str(RK),'--h2b',str(H2B),'--engine',str(ENG),'--pop',str(POP),'--popfull',str(POPF),'--out',str(OUT)]\n",
          ['develuse/casmi26-t2u-train-p0', 'develuse/casmi26-t2u-train-p1', 'develuse/casmi26-t2u-train-p2', 'develuse/casmi26-t2u-panels-p0', 'develuse/casmi26-t2u-panels-p1',
           'develuse/casmi26-h1-panels-p0', 'develuse/casmi26-h1-panels-p1', 'develuse/casmi26-audit-v4-analysis', 'develuse/casmi26-own-prior-fast', 'develuse/casmi26-h2b-ranker', 'develuse/casmi26-fragment-ablation-and-audit'], 20000,
          'CASMI26 H2e: H2b recipe with rk/fusion free of the truth-row COCONUT leak (train+eval), pre-registered 24-11',
          file_paths={'h2e_rkfix.py': HC/'h2e_rkfix.py', 'corrected_panels.py': HC/'corrected_panels.py', 'hx00b_rk_leak.py': HC/'hx00b_rk_leak.py', 'analyze_h2b.py': BT/'analyze_h2b.py'})
if 'x8-expansion' in sys.argv[1:]:   # X8 (pre-registered 22-11): T9 regeneration with COCONUT + own LOTUS/NPAtlas parents; main-only baseline in the same run
    DEVK = (ROOT/'experiments/candidate_expansion/t9_np_dev_keys.json').read_text()
    write('casmi26-x8-expansion', 'build_np_expansion.py', [], "CAT=next(INPUT.rglob('coconut_catalog.parquet'));PRI=next(INPUT.rglob('own_pool_popularity.parquet'))\n"
          "NPP=next(INPUT.rglob('natural_products_own.parquet'))\nassert not list(INPUT.rglob('natural_products.parquet')),'third-party NP table attached'\n"
          "HK=OUT/'t9_np_dev_keys.json';HK.write_text(" + repr(DEVK) + ")\n"
          "args=['--catalog',str(CAT),'--extra-parents',str(NPP),'--out',str(OUT),'--holdout-keys',str(HK),'--prior',str(PRI),'--max-sites','3','--workers','4']\n",
          ['develuse/casmi26-own-prior-fast', 'develuse/casmi26-own-np-parents'], 20000,
          'CASMI26 X8: T9 regeneration with COCONUT + own LOTUS/NPAtlas parents (NP DEV held out of all sources; main-only baseline in the same run)',
          file_paths={'build_np_expansion.py': ROOT/'experiments/candidate_expansion/build_np_expansion.py'})
if 'x8-expansion-full' in sys.argv[1:]:   # X8 test-time asset (only used if the X8 rule passes): all parents, no hold-out, parent_key per product
    write('casmi26-x8-expansion-full', 'build_np_expansion.py', [], "CAT=next(INPUT.rglob('coconut_catalog.parquet'));NPP=next(INPUT.rglob('natural_products_own.parquet'))\n"
          "assert not list(INPUT.rglob('natural_products.parquet')),'third-party NP table attached'\n"
          "args=['--catalog',str(CAT),'--extra-parents',str(NPP),'--out',str(OUT),'--holdout-permille','0','--max-sites','3','--workers','4']\n",
          ['develuse/casmi26-own-np-parents'], 20000, 'CASMI26 X8 test-time expansion: COCONUT + own LOTUS/NPAtlas parents, one tailoring step, parent_key per product',
          file_paths={'build_np_expansion.py': ROOT/'experiments/candidate_expansion/build_np_expansion.py'})
if 'theory' in sys.argv[1:]:   # owner principle 21-11: library recognition used but not leaned on (pre-registered)
    write('casmi26-audit-v4-theory', 'theory_ranker_dev.py', ['analyze_v3.py', 'analyze_v4.py', 'selection_guard.py', 'theory_ranker_dev.py'],
          "pin=lambda name,slug: next(p.parent for p in INPUT.rglob(name) if slug in str(p))\n"
          "EVAL=pin('v3_report_eval.json','np-eval');TRAINP=pin('v3_report_train.json','np-train')\n"
          "FP=pin('fp_score_report.json','fpscore');RK=pin('final_config.json','v4-analysis');POP=next(INPUT.rglob('pool_popularity.csv'))\n"
          "args=['--eval',str(EVAL),'--train',str(TRAINP),'--fp',str(FP),'--rankers',str(RK),'--pop',str(POP),'--out',str(OUT)]\n",
          ['develuse/casmi26-audit-v4-np-eval', 'develuse/casmi26-audit-v4-np-train', 'develuse/casmi26-audit-v4-fpscore', 'develuse/casmi26-audit-v4-analysis'],
          12000, 'CASMI26 harness v4: theory-weighted ranking (library-blind, library dropout, blend), NP DEV only (pre-registered)',
          datasets=('dmitriigluzdov/casmi26-pubchem-popularity-prior',))
if 'np-taxonomy' in sys.argv[1:]:   # backlog-5 data: taxonomy prior from the public NP knowledge table (LOTUS CC0, NPAtlas CC BY 4.0)
    write('casmi26-np-taxonomy-prior', 'build_taxonomy_prior.py', [], "NP=next(INPUT.rglob('natural_products.parquet'));G=next(INPUT.rglob('lotus_structure_genus.parquet'))\nargs=['--np',str(NP),'--genus',str(G),'--out',str(OUT)]\n",
          [], 3000, 'CASMI26 natural-product taxonomy prior dataset (genera, families, NPClassifier classes, organism counts)',
          file_paths={'build_taxonomy_prior.py': ROOT/'experiments/candidate_expansion/build_taxonomy_prior.py'}, datasets=('dmitriigluzdov/casmi26-natural-product-knowledge-table',))
if 'np-expansion-v2' in sys.argv[1:]:   # more parents (COCONUT + LOTUS/NPAtlas) and a bounded second step with its own regeneration test
    write('casmi26-np-expansion-v2', 'build_np_expansion.py', [], "CAT=next(INPUT.rglob('coconut_catalog.parquet'));NPP=next(INPUT.rglob('natural_products.parquet'))\n"
          "args=['--catalog',str(CAT),'--extra-parents',str(NPP),'--out',str(OUT),'--holdout-permille','5','--max-sites','3','--workers','4','--step2','--step2-sites','1']\n",
          [], 30000, 'CASMI26 in-silico NP expansion v2: COCONUT+LOTUS/NPAtlas parents, bounded second step, regeneration tests',
          file_paths={'build_np_expansion.py': ROOT/'experiments/candidate_expansion/build_np_expansion.py'}, datasets=('dmitriigluzdov/casmi26-natural-product-knowledge-table',))
if 'qec' in sys.argv[1:]:   # owner 21-11: error-correction-inspired purification (QEC-1 repetition code), NP DEV + S1
    write('casmi26-audit-v4-qec', 'harness_v4_qec.py', files+['harness_v4_qec.py', 'spectral_qec.py'], "PART='eval'\n"+panel_args.replace("'--budget','39000'", "'--budget','30000'"),
          inputs, 34000, 'CASMI26 harness v4 NP DEV with QEC-1 spectral purification (pre-registered; HOLDOUT not computed)')
if 'qec-analysis' in sys.argv[1:]:
    write('casmi26-audit-v4-qec-analysis', 'analyze_noise.py', ['analyze_v3.py', 'analyze_v4.py', 'selection_guard.py', 'analyze_noise.py'],
          "pin=lambda name,slug: next(p.parent for p in INPUT.rglob(name) if slug in str(p))\n"
          "BASEP=pin('v3_report_eval.json','np-eval');QEC=pin('v3_report_eval.json','v4-qec')\n"
          "FP=pin('fp_score_report.json','fpscore');RK=pin('final_config.json','v4-analysis');POP=next(INPUT.rglob('pool_popularity.csv'))\n"
          "args=['--base',str(BASEP),'--fp',str(FP),'--rankers',str(RK),'--pop',str(POP),'--out',str(OUT),'--variant','QEC1='+str(QEC)]\n",
          ['develuse/casmi26-audit-v4-np-eval', 'develuse/casmi26-audit-v4-qec', 'develuse/casmi26-audit-v4-fpscore', 'develuse/casmi26-audit-v4-analysis'], 9000,
          'CASMI26 harness v4: QEC-1 purification vs baseline, NP DEV + S1, frozen V4 rule and R+fp+pop (pre-registered)',
          datasets=('dmitriigluzdov/casmi26-pubchem-popularity-prior',))
