"""Own ICEBERG + GLACIER inference environment from primary sources only (Claude, 01-12; owner: "doe de ICEBERG en GLACIER",
"gebruik ook de colab gpu en kaggle gpu tijd"; issue #15). Runs as a Kaggle generator kernel (internet ON, GPU ON).
Why: V27b (28-11) used third-party runner code + pure-PyTorch DGL shims from ahmedberatozer datasets and both re-scorers failed silently
on the Python 3.13 Kaggle image (n_scored 0). Here nothing third-party is used:
  * a conda-forge environment (micromamba 2.0.5 from the mamba-org GitHub release): python 3.12, pytorch 2.3.1 cuda120, dgl 2.1.0 cuda120,
    pytorch_scatter 2.1.2 cuda120, rdkit 2025.03 (data.dgl.ai, the DGL wheel server, is offline); linsatnet/pygmtools from PyPI;
  * ms-pred source at commit 708148c2a8eb (MIT) from codeload.github.com, used from PYTHONPATH (not pip-installed);
  * weights = the ms-pred README Dropbox MassSpecGym releases, file sha256 pinned to the 28-11 verification (reports/v27_extlib_20261128/ckpt_verify.json);
    the GLACIER folder linked from the README at the pinned commit is downloaded too and compared (recorded, not used unless identical).
Smoke test on GPU with full stderr; the environment is packed into one tar with one sha256 (msp_env.tar + msp_env_manifest.json)."""
import hashlib, io, json, os, shutil, subprocess, sys, tarfile, time, urllib.request, zipfile
from pathlib import Path

T = Path('/kaggle/tmp/msp'); W = Path('/kaggle/working'); T.mkdir(parents=True, exist_ok=True)
MSP_COMMIT = '708148c2a8eb0c32120644436fefd2fe90cd2214'
URLS = {'iceberg_msg_all': 'https://www.dropbox.com/scl/fo/kwm35ih8tlfnshfrcq8ot/AOeS4M0_v9MhqeEZys9sCRQ?rlkey=f1n6pbzx94g1k2el2wcbmee61&st=dcl9pbyp&dl=1',
        'glacier': 'https://www.dropbox.com/scl/fo/r82eluc6qhm48h9b4xgze/AK_SVKXUOcJlGk8TnC6na9I?rlkey=c4upk39c21h6go4rbzxfmd9jo&st=ej5jyzdp&dl=1',
        'glacier_readme_708148': 'https://www.dropbox.com/scl/fo/ta99j0mp1w7qzek5zvy3w/AFCLQNO8W2EP7ZDMOj9nxWI?rlkey=563zxtyvvhwfu1uyz6n10n2ui&st=k8km33p3&e=1&dl=1'}
PIN = {'iceberg_msg_all/gen/best.ckpt': '2752e31fb7acbc51ce7c7b4de089fd57dbb66ce93349a4fb8521108ffc933109',
       'iceberg_msg_all/inten_contr/best.ckpt': 'b0d87deabc470dfa8379287f443067cfc2bec4999f17ef0f507702b3e4640b5b',
       'glacier/best.ckpt': '59c8d1d7f8838fda53282bed99af3988d070f1c9928a4d78d8a96b4d7265dd2a'}
CONDA = ['python=3.12', 'pytorch=2.3.1=cuda120_py312*', 'dgl=2.1.0=cuda120py312*', 'pytorch_scatter=2.1.2=cuda120py312*', 'rdkit=2025.03',
         'numpy', 'pandas', 'scipy', 'h5py', 'pyyaml', 'tqdm', 'pytorch-lightning', 'omegaconf', 'einops', 'multiprocess', 'pathos', 'scikit-learn', 'torchdata<0.10', 'seaborn', 'platformdirs', 'packaging', 'joblib',
         'pydantic', 'networkx', 'requests', 'psutil', 'matplotlib-base', 'pip']
PIP_EXTRA = ['linsatnet', 'pygmtools']
PKGS = CONDA + PIP_EXTRA
REP = {'what': __doc__.splitlines()[0], 'steps': [], 'started': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}


def save():
    (W/'msp_env_report.json').write_text(json.dumps(REP, indent=1))


def sh(cmd, env=None, timeout=5400, cwd=None):
    r = subprocess.run(cmd, shell=isinstance(cmd, str), capture_output=True, text=True, env={**os.environ, **(env or {})}, timeout=timeout, cwd=cwd)
    REP['steps'].append({'cmd': cmd if isinstance(cmd, str) else ' '.join(map(str, cmd)), 'rc': r.returncode, 'stdout': r.stdout[-6000:], 'stderr': r.stderr[-12000:]})
    print(json.dumps({k: v for k, v in REP['steps'][-1].items()})[:4000], flush=True); save()
    return r


def sha(p):
    with open(p, 'rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'}), timeout=600).read()


# 1 conda-forge environment (data.dgl.ai is offline since 01-12, so DGL comes from conda-forge): micromamba from the mamba-org GitHub release
MM = T/'micromamba'
if not MM.exists():
    MM.write_bytes(get('https://github.com/mamba-org/micromamba-releases/releases/download/2.0.5-0/micromamba-linux-64')); MM.chmod(0o755)
REP['micromamba_sha256'] = sha(MM)
ENVP = T/'env'
r = sh([str(MM), 'create', '-y', '-p', str(ENVP), '--override-channels', '-c', 'conda-forge', '--strict-channel-priority', *CONDA], env={'MAMBA_ROOT_PREFIX': str(T/'mamba'), 'CONDA_OVERRIDE_CUDA': '12.4'})   # CUDA builds on a CPU builder; CUDA 12 minor-version compatible
assert r.returncode == 0, 'micromamba create failed'
PY = ENVP/'bin/python3.12'; REP['python'] = str(PY); SITE = T/'site'
r = sh([str(PY), '-m', 'pip', 'install', '--no-cache-dir', *PIP_EXTRA])
assert r.returncode == 0, 'pip extras failed'
sh([str(MM), 'list', '-p', str(ENVP)], env={'MAMBA_ROOT_PREFIX': str(T/'mamba')})
shutil.rmtree(T/'mamba/pkgs', ignore_errors=True)

# 2 ms-pred source at the pinned commit (MIT), PYTHONPATH only
tb = get(f'https://codeload.github.com/coleygroup/ms-pred/tar.gz/{MSP_COMMIT}'); REP['ms_pred_tar_sha256'] = hashlib.sha256(tb).hexdigest(); REP['ms_pred_tar_bytes'] = len(tb)
with tarfile.open(fileobj=io.BytesIO(tb), mode='r:gz') as tf:
    pre = f'ms-pred-{MSP_COMMIT}/'
    mem = [m for m in tf.getmembers() if m.name.startswith(pre + 'src/ms_pred/') or m.name in (pre + 'LICENSE', pre + 'README.md')]
    for m in mem:
        m.name = m.name[len(pre):]
    tf.extractall(T/'ms-pred', members=mem, filter='data')
SRC = T/'ms-pred/src'

# 3 weights (primary Dropbox releases), sha256-pinned
CK = T/'ckpt'
for k, u in URLS.items():
    b = get(u); d = CK/k; d.mkdir(parents=True, exist_ok=True); REP.setdefault('zips', {})[k] = {'bytes': len(b), 'sha256': hashlib.sha256(b).hexdigest()}
    zipfile.ZipFile(io.BytesIO(b)).extractall(d)
    for f in list(d.rglob('*.zip')):
        zipfile.ZipFile(f).extractall(f.parent/f.stem)
REP['ckpt_sha256'] = {str(p.relative_to(CK)): sha(p) for p in CK.rglob('*.ckpt')}
for rel, h in PIN.items():
    hit = [k for k, v in REP['ckpt_sha256'].items() if v == h and k.startswith(rel.split('/')[0] + '/')]
    assert hit, f'pinned checkpoint not found: {rel}'
    REP.setdefault('pinned_paths', {})[rel] = hit[0]
REP['glacier_readme_equals_verified'] = any(v == PIN['glacier/best.ckpt'] for k, v in REP['ckpt_sha256'].items() if k.startswith('glacier_readme_708148/'))
save()
GEN = CK/REP['pinned_paths']['iceberg_msg_all/gen/best.ckpt']; INT = CK/REP['pinned_paths']['iceberg_msg_all/inten_contr/best.ckpt']; GLC = CK/REP['pinned_paths']['glacier/best.ckpt']

# 4 smoke test on the GPU, full stderr kept
ENV = {'PYTHONPATH': f'{SRC}', 'PYTHONNOUSERSITE': '1', 'MPLBACKEND': 'Agg', 'DGLBACKEND': 'pytorch'}
sh([str(PY), '-c', "import sys,torch,dgl,rdkit,torch_scatter;print(sys.version.split()[0],torch.__version__,dgl.__version__,rdkit.__version__,torch.cuda.is_available(),"
    "torch.cuda.get_device_name(0) if torch.cuda.is_available() else None,torch.cuda.get_device_capability(0) if torch.cuda.is_available() else None)"], env=ENV)
S = T/'smoke'; S.mkdir(exist_ok=True)
mols = [('caffeine', 'CN1C=NC2=C1C(=O)N(C(=O)N2C)C', 195.0877), ('quercetin', 'C1=CC(=C(C=C1C2=C(C(=O)C3=C(C=C(C=C3O2)O)O)O)O)O', 303.0499),
        ('rutin_aglycone_glc', 'OCC1OC(Oc2c(-c3ccc(O)c(O)c3)oc3cc(O)cc(O)c3c2=O)C(O)C(O)C1O', 465.1028), ('tryptophan', 'N[C@@H](Cc1c[nH]c2ccccc12)C(=O)O', 205.0972),
        ('chlorogenic', 'OC1CC(O)(CC(OC(=O)C=Cc2ccc(O)c(O)c2)C1O)C(=O)O', 355.1024)]
(S/'labels.tsv').write_text('spec\tsmiles\tionization\tinstrument\tcollision_energies\tprecursor\tformula\n' +
                            ''.join(f"{n}\t{s}\t[M+H]+\tOrbitrap\t['30']\t{p}\t\n" for n, s, p in mols))
ice = sh([str(PY), str(SRC/'ms_pred/iceberg/predict_smis.py'), '--gpu', '--sparse-out', '--sparse-k', '100', '--adduct-shift', '--num-cpu-workers', '0',
          '--batch-size', '8', '--save-dir', str(S/'ice'), '--dataset-labels', str(S/'labels.tsv'), '--subset-datasets', 'none',
          '--gen-checkpoint', str(GEN), '--inten-checkpoint', str(INT), '--max-nodes', '100', '--threshold', '0.0'], env=ENV, cwd=S, timeout=1800)
gl = sh([str(PY), str(SRC/'ms_pred/glacier/predict_smis_joint.py'), '--gpu', '--sparse-out', '--sparse-k', '100', '--num-cpu-workers', '0',
         '--batch-size', '8', '--save-dir', str(S/'gl'), '--dataset-labels', str(S/'labels.tsv'), '--subset-datasets', 'none', '--checkpoint', str(GLC)], env=ENV, cwd=S, timeout=1800)
cnt = sh([str(PY), '-c', "import h5py,sys,pathlib\nfor d in sys.argv[1:]:\n    fs=list(pathlib.Path(d).rglob('*.hdf5'))+list(pathlib.Path(d).rglob('*.h5'))\n"
          "    n=0\n    for f in fs:\n        with h5py.File(f,'r') as h:\n            h.visit(lambda k: None); n+=len(list(h.keys()))\n    print(d, [str(f) for f in fs], n)", str(S/'ice'), str(S/'gl')], env=ENV)
REP['smoke'] = {'ice_rc': ice.returncode, 'gl_rc': gl.returncode, 'h5': cnt.stdout}
save()

# 5 pack: one tar, one sha256 (sources/zips and smoke outputs excluded)
shutil.rmtree(S, ignore_errors=True)
for k in URLS:
    for z in (CK/k).rglob('*.zip'):
        z.unlink()
with tarfile.open(W/'msp_env.tar', 'w') as tf:
    tf.add(T, arcname='msp')
man = {'tar': 'msp_env.tar', 'tar_sha256': sha(W/'msp_env.tar'), 'tar_bytes': (W/'msp_env.tar').stat().st_size, 'extract_to': '/kaggle/tmp (gives /kaggle/tmp/msp)',
       'python': str(PY), 'pythonpath': ENV['PYTHONPATH'], 'ckpt': {'gen': str(GEN), 'inten': str(INT), 'glacier': str(GLC)}, 'ms_pred_commit': MSP_COMMIT,
       'ms_pred_tar_sha256': REP['ms_pred_tar_sha256'], 'packages': PKGS, 'smoke': REP['smoke']}
(W/'msp_env_manifest.json').write_text(json.dumps(man, indent=1)); REP['manifest'] = man; save(); print(json.dumps(man, indent=1))
