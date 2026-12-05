"""Kaggle kernels for fpnet: CPU smoke (pipeline check, no GPU quota) and GPU training."""
from pathlib import Path
import ast, hashlib, json, sys
BASE = Path(__file__).parent


def cell(kind, text):
    c = {'cell_type': kind, 'metadata': {}, 'source': text.splitlines(True), 'id': hashlib.sha256(text.encode()).hexdigest()[:12]}
    if kind == 'code':
        c.update(execution_count=None, outputs=[])
    return c


import csv
ROOT=BASE.parents[1]
audit=json.dumps([r['molecule_id'].split('_')[-1] for r in csv.DictReader((ROOT/'reports/kaggle_ablation_v1/fragment_ablation/audit_per_molecule.csv').open())])


def write(slug, gpu, extra_args, timeout, kernel_sources=(), exclude_v4=False, exclude_fresh=False, ckpt=False):
    worker = (BASE/'fpnet_train.py').read_text(); ast.parse(worker)
    wmsrc = (BASE/'world_model.py').read_text(); ast.parse(wmsrc)
    setup = f'''from pathlib import Path
import sys,subprocess,json,hashlib,os
PROJECT=Path('/tmp/fpnet');PROJECT.mkdir(exist_ok=True)
(PROJECT/'fpnet_train.py').write_text({worker!r})
(PROJECT/'world_model.py').write_text({wmsrc!r})
INPUT=Path('/kaggle/input');PINNED=PROJECT/'pinned'
dirs=sorted({{str(p.parent) for p in INPUT.rglob('rdkit-2026.3.3-*.whl')}});assert dirs
subprocess.run([sys.executable,'-m','pip','install','--no-index','--no-deps',*[x for d in dirs for x in ['--find-links',d]],'--target',str(PINNED),'rdkit==2026.3.3'],check=True)
TRAIN=next(INPUT.rglob('train.parquet'));VAL=next(INPUT.rglob('validation_manifest.parquet'));OUT=Path('/kaggle/working/fpnet');OUT.mkdir(exist_ok=True)
EXF=[str(p) for p in INPUT.rglob('v4_identities.json')]
if {exclude_fresh!r}:   # v5: union of the v4 harness identities and Codex's frozen fresh DEV-1000/CONFIRM-200 (explicit exclusion)
    FR=[p for p in INPUT.rglob('fresh_np_exclude_keys.json')];assert len(EXF)==1 and len(FR)==1
    U=sorted(set(json.load(open(EXF[0])))|set(json.load(open(FR[0]))));assert len(U)>=len(json.load(open(EXF[0])))+1000
    (PROJECT/'v5_excl.json').write_text(json.dumps(U));EXF=[str(PROJECT/'v5_excl.json')];print('v5 exclusion',len(U))
env={{**os.environ,'PYTHONPATH':str(PINNED),'PYTHONUNBUFFERED':'1'}}
AUDIT={audit!r}
'''
    if ckpt:   # checkpoint audit (owner 24-11): exactly one mounted fpnet bundle, evaluated without training
        setup += "CK=[p.parent for p in INPUT.rglob('fpnet_config.json')];assert len(CK)==1,CK;CK=CK[0];print('ckpt',CK,sorted(p.name for p in CK.glob('fpnet_*.pt')))\n"
        extra_args = [*extra_args, '--ckpt-dir', '@CK@']
    run = f'''with open(OUT/'worker.log','w') as log:
    p=subprocess.run([sys.executable,str(PROJECT/'fpnet_train.py'),'--train',str(TRAIN),'--out',str(OUT),'--validation-manifest',str(VAL),'--audit-keys-json',AUDIT,*{extra_args!r},*(['--exclude-file',EXF[0]] if ({exclude_v4!r} or {exclude_fresh!r}) else [])],env=env,stdout=log,stderr=subprocess.STDOUT,timeout={timeout})
print(open(OUT/'worker.log').read()[-6000:])
(OUT/'source_manifest.json').write_text(json.dumps({{'fpnet_train.py':hashlib.sha256((PROJECT/'fpnet_train.py').read_bytes()).hexdigest()}}))
assert p.returncode==0,'worker failed'
'''
    if ckpt:
        assert run.count("'@CK@'") == 1; run = run.replace("'@CK@'", 'str(CK)')
    for s in (setup, run):
        ast.parse(s)
    folder = BASE/'kaggle'/slug; folder.mkdir(parents=True, exist_ok=True)
    md = {'kernelspec': {'name': 'python3', 'language': 'python', 'display_name': 'Python 3'}}
    if gpu:
        md['accelerator'] = 'GPU'
    (folder/'notebook.ipynb').write_text(json.dumps({'nbformat': 4, 'nbformat_minor': 5, 'metadata': md, 'cells': [
        cell('markdown', (f'# CASMI26 fpnet checkpoint gap audit ({slug})\n\nNo training. Isomer MRR@25, top-1 and bit RMSE of the mounted checkpoints on a fixed TRAIN sample and on the identity-disjoint VAL set, with the relative gap in % (owner 24-11).\n') if ckpt else
             f'# CASMI26 fpnet ({slug})\n\nSpectrum to 4096-bit Morgan fingerprint: MLP and peak-set transformer on the full train set; enveda identities excluded (fold-safe for the harness). Identity-disjoint VAL; isomer MRR@25, bit RMSE/Brier, fp16/fp32 parity.\n'),
        cell('code', setup), cell('code', run)]}, indent=1))
    (folder/'kernel-metadata.json').write_text(json.dumps({'id': 'develuse/'+slug, 'title': slug.replace('-', ' '), 'code_file': 'notebook.ipynb',
        'language': 'python', 'kernel_type': 'notebook', 'is_private': True, 'enable_gpu': gpu, 'enable_tpu': False, 'enable_internet': False,
        'dataset_sources': ['develuse/casmi26-ensemble-assets'], 'competition_sources': ['enveda-CASMI26-molecule-id-mass-spectra'],
        'kernel_sources': list(kernel_sources)}, indent=2))
    print(folder)


targets = sys.argv[1:] or ['smoke', 'train']
if 'smoke' in targets:
    write('casmi26-fpnet-smoke', False, ['--smoke', '3000', '--models', 'mlp,tf'], 7000)
if 'v4' in targets:   # fold-safe for harness v4: MLP only (fast), exclusion list from casmi26-v4-identity-list
    write('casmi26-fpnet-foldsafe-v4', True, ['--models', 'mlp', '--epochs-mlp', '12', '--budget-min', '60'], 5000, ['develuse/casmi26-v4-identity-list'], exclude_v4=True)
if 'v5' in targets:   # HX-00 (23-11): same recipe as v4, exclusion = v4 identities + fresh DEV/CONFIRM -> fp_mlp fold-safe on the frozen CONFIRM set
    write('casmi26-fpnet-foldsafe-v5', True, ['--models', 'mlp', '--epochs-mlp', '12', '--budget-min', '60'], 5000,
          ['develuse/casmi26-v4-identity-list', 'develuse/casmi26-fresh-np-manifest'], exclude_fresh=True)
if 'v5tf' in targets:   # 24-11 (bus #293/#297): TF partner of v5 MLP, same 3110 exclusions; production TF recipe (default arch, 12 epochs, ~628 s/epoch on T4)
    write('casmi26-fpnet-foldsafe-v5-tf', True, ['--models', 'tf', '--epochs-tf', '12', '--budget-min', '170'], 11500,
          ['develuse/casmi26-v4-identity-list', 'develuse/casmi26-fresh-np-manifest'], exclude_fresh=True)
if 'gap-prod' in targets:   # owner 24-11: train vs validation MRR/top-1/RMSE + gap % of the production MLP+TF (CPU, no GPU quota)
    write('casmi26-fpnet-gap-production', False, ['--eval-only', '--production'], 9000, ['develuse/casmi26-fpnet-production'], ckpt=True)
if 'gap-v5' in targets:   # same audit for the fold-safe v5 MLP (same 3,110 exclusions as its training)
    write('casmi26-fpnet-gap-v5', False, ['--eval-only'], 9000,
          ['develuse/casmi26-fpnet-foldsafe-v5', 'develuse/casmi26-v4-identity-list', 'develuse/casmi26-fresh-np-manifest'], exclude_fresh=True, ckpt=True)
if 'gap-v5tf' in targets:   # same audit for the fold-safe v5 TF (trained before the gap code existed; pinned in foldsafe_v5_tf_manifest.json)
    write('casmi26-fpnet-gap-v5tf', False, ['--eval-only'], 12000,
          ['develuse/casmi26-fpnet-foldsafe-v5-tf', 'develuse/casmi26-v4-identity-list', 'develuse/casmi26-fresh-np-manifest'], exclude_fresh=True, ckpt=True)
if 'production' in targets:
    write('casmi26-fpnet-production', True, ['--production', '--models', 'mlp,tf', '--epochs-mlp', '14', '--epochs-tf', '12', '--budget-min', '235'], 15500)
if 'train' in targets:
    write('casmi26-fpnet-train', True, ['--models', 'mlp,tf', '--epochs-mlp', '12', '--epochs-tf', '6', '--budget-min', '170'], 11500)
if 'nas-smoke' in targets:   # CPU plumbing check of the automatic architecture search (no GPU quota)
    write('casmi26-fpnet-nas-smoke', False, ['--smoke', '3000', '--models', 'mlp,tf,cnn', '--nas-family', 'mlp,tf,cnn', '--nas-trials', '6', '--nas-eta', '3',
                                             '--nas-min-epochs', '1', '--nas-data-frac', '0.34', '--nas-budget-min', '25', '--budget-min', '60'], 7000)
if 'nas' in targets:   # full search: run on Colab / own GPU, or Kaggle T4 after the weekly quota refresh (owner decision)
    write('casmi26-fpnet-nas', True, ['--production', '--models', 'mlp,tf', '--nas-trials', '27', '--nas-eta', '3', '--nas-min-epochs', '1',
                                      '--nas-data-frac', '0.111', '--nas-budget-min', '150', '--epochs-mlp', '14', '--epochs-tf', '12',
                                      '--budget-min', '330'], 32000)
if 'server-smoke' in targets:   # end-to-end CPU check of the multi-GPU server launcher (shards -> winners -> final -> merge)
    files = {n: (BASE/n).read_text() for n in ('server_nas.py', 'fpnet_train.py', 'server_audit_keys.json')}
    setup = "from pathlib import Path\nimport sys,subprocess,os,json\nP=Path('/tmp/srv');P.mkdir(exist_ok=True)\n"
    setup += ''.join(f"(P/{n!r}).write_text({t!r})\n" for n, t in files.items())
    setup += '''INPUT=Path('/kaggle/input');PINNED=P/'pinned'
dirs=sorted({str(p.parent) for p in INPUT.rglob('rdkit-2026.3.3-*.whl')});assert dirs
subprocess.run([sys.executable,'-m','pip','install','--no-index','--no-deps',*[x for d in dirs for x in ['--find-links',d]],'--target',str(PINNED),'rdkit==2026.3.3'],check=True)
os.environ['PYTHONPATH']=str(PINNED)
TRAIN=next(INPUT.rglob('train.parquet'));VAL=next(INPUT.rglob('validation_manifest.parquet'))
'''
    run = '''r=subprocess.run([sys.executable,str(P/'server_nas.py'),'--smoke','3000','--train',str(TRAIN),'--val',str(VAL),'--work','/kaggle/working/nas'],capture_output=True,text=True)
print(r.stdout[-6000:]);print(r.stderr[-3000:])
for f in sorted(Path('/kaggle/working/nas').rglob('*.log')):
    print('==',f);print(f.read_text()[-1500:])
assert r.returncode==0,'server launcher smoke failed'
'''
    for s_ in (setup, run):
        ast.parse(s_)
    folder = BASE/'kaggle'/'casmi26-fpnet-server-smoke'; folder.mkdir(parents=True, exist_ok=True)
    (folder/'notebook.ipynb').write_text(json.dumps({'nbformat': 4, 'nbformat_minor': 5, 'metadata': {'kernelspec': {'name': 'python3', 'language': 'python', 'display_name': 'Python 3'}},
        'cells': [cell('markdown', '# CASMI26 server launcher smoke (CPU)\n\nEnd-to-end check of server_nas.py: two search shards (--nas-only, own seeds), global winners, final training (--arch-json), merge.\n'),
                  cell('code', setup), cell('code', run)]}, indent=1))
    (folder/'kernel-metadata.json').write_text(json.dumps({'id': 'develuse/casmi26-fpnet-server-smoke', 'title': 'casmi26 fpnet server smoke', 'code_file': 'notebook.ipynb',
        'language': 'python', 'kernel_type': 'notebook', 'is_private': True, 'enable_gpu': False, 'enable_tpu': False, 'enable_internet': False,
        'dataset_sources': ['develuse/casmi26-ensemble-assets'], 'competition_sources': ['enveda-CASMI26-molecule-id-mass-spectra'], 'kernel_sources': []}, indent=2))
    print(folder)
if 'wm-smoke' in targets:   # CPU plumbing check of the JEPA-style world model incl. both world tests (owner 21-11)
    write('casmi26-fpnet-wm-smoke', False, ['--smoke', '3000', '--models', 'wm', '--budget-min', '45'], 7000)
