"""Kaggle jobs for the T1-v3 forward-model programme (owner 24-11). Job pattern follows experiments/breakthrough_20261123/make_breakthrough_jobs.py
(Gemini): embedded sources, pinned RDKit wheel, isolated no-pandas runtime, AST-checked cells. Attribution: Claude (Opus 5.5), 24-11."""
from pathlib import Path
import ast, hashlib, json, sys

BASE = Path(__file__).resolve().parent
ROOT = BASE.parents[1]
OLD = ROOT/'experiments/campaign_20261117'
TORCH = '["scipy","lightgbm","torch","sympy","mpmath","networkx","jinja2","markupsafe","filelock","fsspec","nvidia","triton","functorch","torchgen"]'
T1V3 = {'train_t1v3.py': BASE/'train_t1v3.py', 't1v3_model.py': BASE/'t1v3_model.py'}
T1F = {'t1_fragments.py': ROOT/'experiments/forward_t1/t1_fragments.py', 't1_model.py': ROOT/'experiments/forward_t1/t1_model.py',
       'train_t1_v2.py': ROOT/'experiments/breakthrough_20261123/train_t1_v2.py', 'fpnet_train.py': ROOT/'experiments/fpnet_20261119/fpnet_train.py'}


def cell(kind, text):
    c = {'cell_type': kind, 'metadata': {}, 'source': text.splitlines(True), 'id': hashlib.sha256(text.encode()).hexdigest()[:12]}
    if kind == 'code':
        c.update(execution_count=None, outputs=[])
    return c


def write_job(slug, worker, file_paths, args_code, kernel_sources, timeout, title, gpu=False, runs=('args',), datasets=()):
    setup = f"from pathlib import Path\nimport sys,subprocess,json,hashlib,gc\nPROJECT=Path('/tmp/{slug}');PROJECT.mkdir(exist_ok=True)\n"
    files = {n: OLD/n for n in ['numeric_contract.py', 'fragment_contract.py', 'polars_catalogue_inference.py', 'isolated_catalog_runtime.py']}
    files.update(file_paths)
    for n, p in files.items():
        t = p.read_text(); ast.parse(t)
        setup += f"(PROJECT/{n!r}).write_text({t!r})\n"
    setup += '''INPUT=Path('/kaggle/input');PINNED=PROJECT/'pinned'
dirs=sorted({str(p.parent) for p in INPUT.rglob('rdkit-2026.3.3-*.whl')});assert dirs
subprocess.run([sys.executable,'-m','pip','install','--no-index','--no-deps',*[x for d in dirs for x in ['--find-links',d]],'--target',str(PINNED),'rdkit==2026.3.3'],check=True)
OUT=Path('/kaggle/working/out');OUT.mkdir(exist_ok=True)
''' + args_code
    gpu_flag = ",'--gpu'" if gpu else ""
    run = "".join(f"subprocess.run([sys.executable,str(PROJECT/'isolated_catalog_runtime.py'),'--worker',str(PROJECT/{worker!r}),"
                  f"'--pinned',str(PINNED),'--extra-packages-json',{TORCH!r},'--timeout-seconds','{timeout}'{gpu_flag},"
                  f"'--args-json',json.dumps({r})],check=True,timeout={timeout+300})\n" for r in runs) + \
        "(OUT/'source_manifest.json').write_text(json.dumps({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in PROJECT.glob('*.py')},indent=2))\n"
    for s in (setup, run):
        ast.parse(s)
    folder = BASE/'kaggle'/slug; folder.mkdir(parents=True, exist_ok=True)
    md = {'kernelspec': {'name': 'python3', 'language': 'python', 'display_name': 'Python 3'}}
    if gpu:
        md['accelerator'] = 'GPU'
    (folder/'notebook.ipynb').write_text(json.dumps({'nbformat': 4, 'nbformat_minor': 5, 'metadata': md,
        'cells': [cell('markdown', f'# {title}\n'), cell('code', setup), cell('code', run)]}, indent=1))
    (folder/'kernel-metadata.json').write_text(json.dumps({'id': f'develuse/{slug}', 'title': slug.replace('-', ' '), 'code_file': 'notebook.ipynb',
        'language': 'python', 'kernel_type': 'notebook', 'is_private': True, 'enable_gpu': gpu, 'enable_tpu': False, 'enable_internet': False,
        'dataset_sources': ['develuse/casmi26-ensemble-assets', *datasets], 'competition_sources': ['enveda-CASMI26-molecule-id-mass-spectra'],
        'kernel_sources': list(kernel_sources)}, indent=2))
    print(folder)


targets = set(sys.argv[1:])
if 't1-cc' in targets:   # pre-registered 24-11 18:21 UTC (AUDIT): mechanism check of the chance-corrected score on the saved T1-v2 model
    write_job('casmi26-t1-cc-check', 't1_cc_check.py', {'t1_cc_check.py': BASE/'t1_cc_check.py', **T1F},
              "TRAIN=next(INPUT.rglob('train.parquet'))\n"
              "F=[p.parent for p in INPUT.rglob('fpnet_config.json')];assert len(F)==1,F;FPNET=F[0]\n"
              "T=[p.parent for p in INPUT.rglob('t1_model.pt')];assert len(T)==1,T;T1D=T[0]\n"
              "args=['--train',str(TRAIN),'--fpnet',str(FPNET),'--t1',str(T1D),'--out',str(OUT),'--workers','4','--budget','30000']\n",
              ['develuse/casmi26-fpnet-foldsafe-v4', 'develuse/casmi26-t1-train-v2'], 31000,
              'CASMI26 T1-cc: chance-corrected forward score on the saved T1-v2 model (CPU mechanism check, pre-registered 24-11)')

V3_ARGS = ("TRAIN=next(INPUT.rglob('train.parquet'))\n"
           "F=[p.parent for p in INPUT.rglob('fpnet_config.json')];assert len(F)==1,F;FPNET=F[0]\n"
           "FR=[p.parent for p in INPUT.rglob('fresh_np_manifest.parquet')];assert len(FR)==1,FR;FRESH=FR[0]\n")
V3_SRC = ['develuse/casmi26-fpnet-foldsafe-v5', 'develuse/casmi26-fresh-np-manifest']
PIN = json.loads((ROOT/'experiments/checkpoint_guard_20261124/foldsafe_v5_manifest.json').read_text())['files']
PIN_CODE = (f"PIN={PIN!r}\n"
            "got={n:hashlib.sha256((FPNET/n).read_bytes()).hexdigest() for n in PIN};assert got==PIN,('v5 bundle differs from the pinned manifest',got)\n"
            "assert sorted(p.name for p in FPNET.glob('fpnet_*.pt'))==['fpnet_mlp.pt']\n")
if 't1v3-smoke' in targets:   # CPU plumbing: parity, folds, training step, DEV-only evaluation on 60 identities (no GPU quota)
    write_job('casmi26-t1v3-smoke', 'train_t1v3.py', {**T1V3, **T1F},
              V3_ARGS + "args=['--train',str(TRAIN),'--fpnet',str(FPNET),'--fresh',str(FRESH),'--out',str(OUT),'--smoke','600','--score','raw','--workers','4','--budget','9000']\n",
              V3_SRC, 10000, 'CASMI26 T1-v3 smoke (CPU): batched forward model, parity, folds, DEV-only evaluation')
if 't1v3' in targets:   # full GPU run; --score is fixed from the T1-cc result before the push (AUDIT)
    SCORE = next(x.split('=')[1] for x in sys.argv if x.startswith('score='))
    write_job('casmi26-t1v3-train', 'train_t1v3.py', {**T1V3, **T1F},
              V3_ARGS + f"args=['--train',str(TRAIN),'--fpnet',str(FPNET),'--fresh',str(FRESH),'--out',str(OUT),'--score','{SCORE}','--max-structures','150000','--epochs','6','--workers','4','--budget','27000']\n" + PIN_CODE,
              V3_SRC, 30000, 'CASMI26 T1-v3 (GPU): fold-safe generative forward model, two scaffold folds, DEV-only evaluation', gpu=True)

# Amendment 24-11 (zcode #350/#352): v5 bundle pinned by hash (G), plan count on full data (D), and a CPU smoke of the amended evaluation in
# training mode followed by --eval-only on the smoke's own checkpoints (keys/folds/sha asserts). Kaggle budget <= 27,000 s (C).
BASE_ARGS = "['--train',str(TRAIN),'--fpnet',str(FPNET),'--fresh',str(FRESH),'--score','raw','--workers','4'"
if 't1v3-amend-check' in targets:
    write_job('casmi26-t1v3-amend-check', 'train_t1v3.py', {**T1V3, **T1F},
              V3_ARGS + PIN_CODE +
              f"plan={BASE_ARGS},'--out',str(OUT/'plan'),'--plan-only','--max-structures','150000','--budget','27000']\n"
              f"smk={BASE_ARGS},'--out',str(OUT/'smoke'),'--smoke','600','--budget','9000']\n"
              f"smk_eval={BASE_ARGS},'--out',str(OUT/'smoke_eval'),'--smoke','600','--budget','9000','--eval-only','--ckpt-dir',str(OUT/'smoke')]\n",
              V3_SRC, 12000, 'CASMI26 T1-v3 amendment check (CPU): plan count on full data, smoke of the amended evaluation, eval-only on the smoke checkpoints',
              runs=('plan', 'smk', 'smk_eval'))
if 't1v3-eval' in targets:   # decisive: amended evaluation of the Colab fold models (call with ckpt_sha=<json>)
    CK = next(x.split('=', 1)[1] for x in sys.argv if x.startswith('ckpt_sha='))
    write_job('casmi26-t1v3-eval', 'train_t1v3.py', {**T1V3, **T1F},
              V3_ARGS + PIN_CODE +
              "CK=[p.parent for p in INPUT.rglob('t1v3_fold0.pt')];assert len(CK)==1,CK;CK=CK[0]\n"
              f"args={BASE_ARGS},'--out',str(OUT),'--max-structures','150000','--budget','27000','--eval-only','--ckpt-dir',str(CK),'--ckpt-sha',{CK!r}]\n",
              V3_SRC, 27500, 'CASMI26 T1-v3 decisive evaluation (CPU): amended evaluation of the saved Colab fold models', datasets=('develuse/casmi26-t1v3-colab',))
