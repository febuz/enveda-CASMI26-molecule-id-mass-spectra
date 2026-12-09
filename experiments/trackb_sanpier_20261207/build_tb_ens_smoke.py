"""Kaggle CPU smoke of the Track B ours2 seed-ensemble code on the real TB image (Claude, 8 December 2026).

Why: the TB-ours2 cells run for the first time in the scoring rerun (fast commit runs skip Stage 2), where an error costs
a slot. This CPU kernel (no GPU quota, no competition data) runs on the same pinned TB docker image:
1. the exact `tb-own-bundle` cell of a built TB-531-ours-<NAME> notebook (sha-asserted): dataset discovery by
   glob('/kaggle/input/**/tb_scorer_manifest.json') as in the rerun, sha + adduct-id asserts per arm;
2. real scores of each arm (the sanpier kit's inference.Scorer, one subprocess per arm) on seeded synthetic spectra
   against 25 public structures, written as neural_scores-shaped tables in arm-specific row orders, one null score;
3. the exact inserted K9 lines I2 (final lists) and I3 (outside candidates) from build_tb_ours_ens.py, with stubs for
   score_final_lists / run_stage that hand back the arm's table; the outputs are compared with an independent numpy
   per-molecule z-mean.
Prints library versions and 'TB ENS SMOKE PASS'. Private (test kernel, no score).
Usage: python3 build_tb_ens_smoke.py NAME   (reads kaggle/casmi26-tb-531-ours-NAME/notebook.ipynb)
"""
import hashlib, json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_tb_ours_ens as E   # noqa: E402

sha = lambda s: hashlib.sha256(s.encode()).hexdigest()
IMAGE = 'gcr.io/kaggle-private-byod/python@sha256:fc720c15545eb096a510e1f085b17fc118387a007599424d953a4f327b71cacf'

CFG = r'''import hashlib, json, os, subprocess, sys, time, shutil
from pathlib import Path
INP = Path('/kaggle/input'); WORK = Path('/kaggle/working')
def _find(pattern, must=None):
    hits = sorted(Path(d) / pattern for d, _, fs in os.walk(INP, followlinks=True) if pattern in fs)
    hits = [p for p in hits if must is None or must(p)]
    assert hits, f'input not found: {pattern}'
    return hits[0]
KIT = _find('inference.py', lambda p: (p.parent / 'prepare.py').exists() and (p.parent / 'train.py').exists()).parent
print('kit', KIT, '| python', sys.version.split()[0])
try:
    import rdkit
except ImportError:
    tag = f'cp{sys.version_info.major}{sys.version_info.minor}'
    whl = sorted(Path(d) / f for d, _, fs in os.walk(INP, followlinks=True) for f in fs if f.startswith('rdkit') and f.endswith('.whl') and tag in f)
    assert whl, f'no RDKit wheel for {tag}'
    subprocess.run([sys.executable, '-m', 'pip', 'install', '--no-index', '--no-deps', '-q', str(whl[0])], check=True)
    import rdkit
import numpy, pyarrow, torch
VERSIONS = {'python': sys.version.split()[0], 'rdkit': rdkit.__version__, 'numpy': numpy.__version__, 'pyarrow': pyarrow.__version__, 'torch': torch.__version__}
print(VERSIONS)
import glob as _g
print('glob /kaggle/input/**/tb_scorer_manifest.json ->', sorted(_g.glob('/kaggle/input/**/tb_scorer_manifest.json', recursive=True)))
'''

SCORE_PY = r'''import sys, json
import numpy as np, pyarrow as pa, pyarrow.parquet as pq
b, out_final, out_out, k = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
sys.path.insert(0, b); sys.dont_write_bytecode = True
import inference
sc = inference.Scorer(b, 'final_model.pt', device='cpu')
A = ['[M+H]+', '[M+NH4]+', '[M-H2O+H]+', '[M-2H2O+H]+', '[M+Na]+', '[M+K]+', '[M-H]-', '[M-H2O-H]-', '[M+CH2O2-H]-', '[M+Cl]-']
S = __SMILES__
def tab(n_mol, seed, order_seed):
    rng = np.random.default_rng(seed); rows = []
    for m in range(n_mol):
        a = A[m % len(A)]
        mz = np.sort(rng.uniform(50, 450, 40)).round(4).tolist(); it = rng.uniform(0.01, 1, 40).round(4).tolist()
        sp = [dict(mzs=mz, intensities=it, precursor_mz=460.1234, adduct=a, ionization_mode='positive' if a.endswith('+') else 'negative', collision_energy=30.0)]
        s = np.asarray(sc.score_candidates(sp, S), dtype=float)
        rows += [(f'mol{m:02d}', smi, float(v)) for smi, v in zip(S, s)]
    o = np.random.default_rng(order_seed + k).permutation(len(rows)); rows = [rows[i] for i in o]
    score = np.array([r[2] for r in rows]); score[np.random.default_rng(order_seed).integers(len(rows))] = np.nan
    n = len(rows)
    return pa.table({'molecule_id': [r[0] for r in rows], 'smiles': [r[1] for r in rows],
                     'neural_score': pa.array(score, mask=np.isnan(score)), 'neural_cos': np.nan_to_num(score) / 10.0,
                     'neural_fp': np.full(n, 0.5), 'neural_std': np.full(n, 0.1), 'neural_ok': np.ones(n, bool),
                     'processed': np.ones(n, bool), 'n_spectra': np.ones(n, np.int64)})
pq.write_table(tab(6, 20261208, 7), out_final); pq.write_table(tab(4, 20261209, 11), out_out)
print(json.dumps({'arm_index': k, 'bundle': b, 'ok': True}))
'''

SMOKE = r'''import importlib, numpy as np, pyarrow as pa, pyarrow.parquet as pq
OWN_SRC = __OWN_SRC__
assert hashlib.sha256(OWN_SRC.encode()).hexdigest() == '__OWN_SHA__', 'own cell differs from the built notebook'
exec(compile(OWN_SRC, 'tb-own-bundle', 'exec'), globals())
bundles = [_tb_own_bundle('(v80 not attached in this smoke)', t) for t in TB_OWN_ARMS]
ROOT = WORK / 'smoke'; ROOT.mkdir(exist_ok=True); (WORK / 'score_arm.py').write_text(SCORE_PY)
FIN, OUT = {}, {}
for k, b in enumerate(bundles):
    shutil.copy2(KIT / 'inference.py', Path(b) / 'inference.py')
    FIN[b], OUT[b] = ROOT / f'real_final_{k}.parquet', ROOT / f'real_out_{k}.parquet'
    r = subprocess.run([sys.executable, str(WORK / 'score_arm.py'), b, str(FIN[b]), str(OUT[b]), str(k)], capture_output=True, text=True)
    print(r.stdout[-400:], r.stderr[-1500:]); assert r.returncode == 0, ('arm scoring', k)

def reference(paths):
    tot = {}
    for p in paths:
        t = pq.read_table(p); ids = t.column('molecule_id').to_pylist(); sm = t.column('smiles').to_pylist()
        s = np.nan_to_num(np.asarray(t.column('neural_score').to_pylist(), dtype=float), nan=0.0)
        for m in sorted(set(ids)):
            ix = [i for i, x in enumerate(ids) if x == m]; v = s[ix]; z = (v - v.mean()) / max(v.std(), 1e-6)
            for i, zz in zip(ix, z):
                tot[(m, sm[i])] = tot.get((m, sm[i]), 0.0) + zz / len(paths)
    return tot

def check(path, paths):
    t = pq.read_table(path); ref = reference(paths)
    got = dict(zip(zip(t.column('molecule_id').to_pylist(), t.column('smiles').to_pylist()), t.column('neural_score').to_pylist()))
    assert set(got) == set(ref), 'keys differ'
    d = max(abs(got[k] - ref[k]) for k in ref); assert d < 1e-6, ('z-mean differs', d); return d

state = {}
def score_final_lists():
    shutil.copyfile(FIN[state['ns']['BUNDLE']], ROOT / 'neural_candidate_features.parquet'); return True
def run_stage(cmd, log, title, quiet=False):
    shutil.copyfile(OUT[str(cmd[2])], Path(cmd[6]))
ns = dict(ROOT=ROOT, CODE=Path('/kaggle/working/code'), NB_T0=time.time(), shutil=shutil, sys=sys, OURS_OK=True,
          OURS_BUNDLES=bundles, OURS_BUNDLE=bundles[0], BUNDLE=bundles[0], TB_OWN_ARMS=TB_OWN_ARMS,
          _tb_seed_zmean=_tb_seed_zmean, score_final_lists=score_final_lists, run_stage=run_stage)
state['ns'] = ns
shutil.copyfile(FIN[bundles[0]], ROOT / 'neural_candidate_features.parquet')   # as the upstream ours pass leaves it
pq.write_table(pq.read_table(FIN[bundles[0]]), ROOT / 'neural_public.parquet')
I2 = __I2__; I3 = __I3__
assert hashlib.sha256(I2.encode()).hexdigest() == '__I2_SHA__' and hashlib.sha256(I3.encode()).hexdigest() == '__I3_SHA__'
exec(compile(I2, 'I2', 'exec'), ns)
assert ns['BUNDLE'] == bundles[0]
d_fin = check(ROOT / 'neural_candidate_features.parquet', [FIN[b] for b in bundles])
shutil.copyfile(OUT[bundles[0]], ROOT / 'outsider_neural_features.parquet'); shutil.copyfile(OUT[bundles[0]], ROOT / 'outsider_ours.parquet')
exec(compile('if True:\n' + I3, 'I3', 'exec'), ns)
d_out = max(check(ROOT / 'outsider_ours.parquet', [OUT[b] for b in bundles]), check(ROOT / 'outsider_neural_features.parquet', [OUT[b] for b in bundles]))
res = {'smoke': 'tb_ours_ens', 'arms': [t['arm'] for t in TB_OWN_ARMS], 'versions': VERSIONS, 'max_abs_diff_final': d_fin, 'max_abs_diff_outsiders': d_out}
(WORK / 'smoke_result.json').write_text(json.dumps(res, indent=1)); print('TB ENS SMOKE PASS', json.dumps(res))
'''


def main():
    name = sys.argv[1]
    src = HERE / 'kaggle' / f'casmi26-tb-531-ours-{name}'
    nb = json.loads((src / 'notebook.ipynb').read_text())
    own = next(''.join(c['source']) for c in nb['cells'] if c.get('id') == 'tb-own-bundle')
    meta_src = json.loads((src / 'kernel-metadata.json').read_text())
    import repro_verify_scorer as R
    smoke = (SMOKE.replace('__OWN_SRC__', json.dumps(own)).replace('__OWN_SHA__', sha(own))
             .replace('__I2__', json.dumps(E.I2)).replace('__I3__', json.dumps(E.I3))
             .replace('__I2_SHA__', sha(E.I2)).replace('__I3_SHA__', sha(E.I3)))
    score_py = SCORE_PY.replace('__SMILES__', json.dumps(R.PUBLIC_SMILES))
    for s, n in ((CFG, 'cfg'), (smoke, 'smoke'), (score_py, 'score')):
        compile(s, n, 'exec')
    code = lambda s: {'cell_type': 'code', 'metadata': {}, 'execution_count': None, 'outputs': [], 'source': s}
    md = {'cell_type': 'markdown', 'metadata': {}, 'source': f'# TB ours2 seed-ensemble smoke (`{name}`), CPU\n\n' + __doc__.split('\n\n')[1]}
    out_nb = {'nbformat': 4, 'nbformat_minor': 5, 'metadata': {'kernelspec': {'name': 'python3', 'display_name': 'Python 3', 'language': 'python'}},
              'cells': [md, code(CFG), code('SCORE_PY = ' + json.dumps(score_py) + '\n'), code(smoke)]}
    arms_ds = [d for d in meta_src['dataset_sources'] if d.startswith('develuse/casmi26-tb-scorer-')]
    meta = {'id': f'develuse/casmi26-tb-ours-{name}-smoke', 'title': f'CASMI26 TB ours {name} smoke', 'code_file': 'notebook.ipynb',
            'language': 'python', 'kernel_type': 'notebook', 'is_private': True, 'enable_gpu': False, 'enable_tpu': False,
            'enable_internet': False, 'docker_image': IMAGE,
            'dataset_sources': arms_ds + ['sanpier/casmi-spectrum-model-v1', 'metric/rdkit-2026-3-3-wheel'],
            'competition_sources': [], 'kernel_sources': [], 'model_sources': []}
    out = HERE / 'kaggle' / f'casmi26-tb-ours-{name}-smoke'; out.mkdir(parents=True, exist_ok=True)
    (out / 'notebook.ipynb').write_text(json.dumps(out_nb, indent=1) + '\n')
    (out / 'kernel-metadata.json').write_text(json.dumps(meta, indent=2) + '\n')
    print(json.dumps({'out': str(out), 'own_sha': sha(own)[:16], 'datasets': meta['dataset_sources']}))


if __name__ == '__main__':
    main()
