"""Runtime profile of the exact V26e driver on node2 (Claude, 29-11; owner: measure CPU vs GPU instead of estimating).
Driver sources are written from the V26e notebook cell 1 (casmi_final.py a0436cf7, byte-identical); asset paths are resolved with the
notebook's own cell-3 rglob rules on a /kaggle/input mirror of symlinks (node2 copies of the same Kaggle kernel outputs). The worker runs
like isolated_catalog_runtime (python -S, allowlisted package symlinks, same thread env) under cProfile, pinned to 4 cores (Kaggle CPU),
on the first N test molecules. Modes: cpu (CUDA hidden) | gpu (one CUDA device; GpuLibrary path). Diagnostic only - no submission output.
Usage (node2): python3 profile_v26e_node2.py --mode cpu|gpu --n 12 [--cores 88-91] [--cuda 0]"""
from __future__ import annotations
import argparse, hashlib, importlib.util, json, os, pstats, subprocess, sys, time
from pathlib import Path

RT = Path('/mnt/pmem1/casmi26/runs/rt'); INP = RT/'input'; NB = RT/'v26e_notebook.ipynb'
LINKS = {  # mirror name -> node2 path (same Kaggle outputs/datasets as the V26e inputs)
    'casmi26-ensemble-assets': '/mnt/pmem1/casmi26/data/ensemble_assets',
    'casmi26-fpnet-v7-node2-a5000-20261128': '/home/knight2/casmi26/runs/fpnet_v7/out',
    'casmi26-fragment-ablation-and-audit': '/mnt/pmem1/casmi26/runs/s1v7/data/casmi26-fragment-ablation-and-audit',
    'casmi26-audit-v4-analysis': '/mnt/pmem1/casmi26/runs/s1v7/data/casmi26-audit-v4-analysis',
    'casmi26-h2e-rkfix': '/mnt/pmem1/casmi26/runs/s1v7/data/casmi26-h2e-rkfix',
    'casmi26-h2g-regularized-ranker': '/mnt/pmem1/casmi26/runs/s1v7/data/casmi26-h2g-regularized-ranker',
    'casmi26-own-prior-fast': '/mnt/pmem1/casmi26/runs/s1v7/data/casmi26-own-prior-fast',
    'casmi26-quantized-np-library': '/mnt/pmem1/casmi26/runs/s1v7/data/casmi26-quantized-np-library',
    'casmi26-canonical-structure-cache': '/mnt/pmem1/casmi26/runs/r3/data/casmi26-canonical-structure-cache',
    'casmi26-own-pubchem': '/mnt/pmem1/casmi26/runs/r3/data/casmi26-own-pubchem'}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--mode', choices=['cpu', 'gpu'], required=True); ap.add_argument('--n', type=int, default=12)
    ap.add_argument('--cores', default='88-91'); ap.add_argument('--cuda', default='0'); ap.add_argument('--patch', choices=['none', 'f1'], default='none'); ap.add_argument('--nb', default=None); ap.add_argument('--tag', default=None)
    ap.add_argument('--drop-args', default=''); a = ap.parse_args()
    import polars as pl
    for k, v in LINKS.items():
        p = INP/k
        if not p.exists():   # real dirs with symlinked files: Python 3.12 rglob does not descend into symlinked directories
            subprocess.run(['cp', '-rs', v.rstrip('/'), str(p)], check=True)
    for k in ('casmi26-library-asset', 'casmi26-np-expansion-full'):
        assert (INP/k/'.complete').exists(), f'{k} not downloaded'
    comp = INP/'comp'; comp.mkdir(exist_ok=True)
    te = pl.read_parquet('/home/knight2/casmi26/data/test.parquet'); mids = sorted(te['molecule_id'].unique().to_list())[:a.n]
    te.filter(pl.col('molecule_id').is_in(mids)).write_parquet(comp/'test.parquet')
    nb = json.loads(Path(a.nb).read_text() if a.nb else NB.read_text()); cells = [''.join(c['source']) for c in nb['cells']]
    tag = a.tag or (a.mode + ('' if a.patch == 'none' else '_'+a.patch)); src = RT/f'src_{tag}'; work = RT/f'work_{tag}'; src.mkdir(exist_ok=True); work.mkdir(exist_ok=True)
    ns = {}
    exec(compile(cells[1].replace("PROJECT=Path('/tmp/casmi_final')", f"PROJECT=Path('{src}')"), 'cell1', 'exec'), ns)
    assert a.nb or hashlib.sha256((src/'casmi_final.py').read_bytes()).hexdigest().startswith('a0436cf7')
    if a.patch == 'f1':   # F1a: official_key consults the checksummed structure cache first (same value by construction), with hit/miss counters
        pci = src/'polars_catalogue_inference.py'; t = pci.read_text()
        old_ok = "def official_key(smiles):\n    molecule = Chem.MolFromSmiles(smiles)"
        new_ok = ("def official_key(smiles):\n    hit = KNOWN_IDENTITIES.get(smiles)\n    if hit is not None:\n        _F1[0] += 1\n        return hit[0]\n"
                  "    _F1[1] += 1\n    molecule = Chem.MolFromSmiles(smiles)")
        assert t.count(old_ok) == 1; t = t.replace(old_ok, new_ok)
        t = t.replace("MODEL_SHA = ", "_F1 = [0, 0]\nimport atexit as _ax\n_ax.register(lambda: Path(os.environ.get('F1_COUNTS', '/tmp/f1_counts.json')).write_text(json.dumps({'hits': _F1[0], 'misses': _F1[1]})))\nMODEL_SHA = ", 1)
        pci.write_text(t)
    c3 = '\n'.join(l for l in cells[3].splitlines() if not l.startswith(('dirs=sorted', 'subprocess.run([sys.executable,\'-m\',\'pip\'')))
    ns.update(INPUT=INP, WORK=work, Path=Path, hashlib=hashlib, json=json, PROJECT=src)
    exec(compile(c3, 'cell3', 'exec'), ns)
    TEST = next(INP.rglob('test.parquet')); ns.update(TEST=TEST, FULL_LIMIT=0)
    c5 = cells[5]; args_src = c5[c5.index('args=['):c5.index('t=time.time()')]
    exec(compile(args_src, 'cell5args', 'exec'), ns); args = ns['args']   # the driver auto-detects CUDA (torch.cuda.is_available); --gpu is only a runtime-wrapper flag
    for flag in [x for x in a.drop_args.split(',') if x]:   # drop a flag and its value (e.g. --e5-weights) to test default behaviour
        i = args.index(flag); args = args[:i] + args[i+2:]
    # isolated runtime: allowlisted symlinks + python -S (copied logic, minus the Kaggle-only path assert)
    root = src/'allowed_packages'; root.mkdir(exist_ok=True)
    pk = ['numpy', 'polars', '_polars_runtime_32', '_polars_runtime_64', '_polars_runtime_compat', 'pyarrow', 'rdkit', 'typing_extensions', 'packaging',
          'scipy', 'lightgbm', 'torch', 'sympy', 'mpmath', 'networkx', 'jinja2', 'markupsafe', 'filelock', 'fsspec', 'nvidia', 'triton', 'functorch', 'torchgen']
    for name in pk:
        sp = importlib.util.find_spec(name)
        if sp is None or not (sp.origin or sp.submodule_search_locations):
            continue
        s = Path(sp.origin).parent if sp.submodule_search_locations and sp.origin else (Path(sp.origin) if sp.origin else Path(next(iter(sp.submodule_search_locations))))
        t = root/s.name
        if not t.exists():
            t.symlink_to(s, target_is_directory=s.is_dir())
        for sib in list(s.parent.glob(name.lstrip('_')+'*.dist-info'))+list(s.parent.glob(name.lstrip('_')+'.libs')):
            d = root/sib.name
            if not d.exists():
                d.symlink_to(sib, target_is_directory=sib.is_dir())
    assert not (root/'pandas').exists()
    env = {**os.environ, 'PYTHONPATH': f'{root}:{src}', 'PYTHONNOUSERSITE': '1', 'POLARS_MAX_THREADS': '2', 'OMP_NUM_THREADS': '2', 'OPENBLAS_NUM_THREADS': '1',
           'MKL_NUM_THREADS': '1', 'NUMEXPR_NUM_THREADS': '1', 'CUDA_VISIBLE_DEVICES': a.cuda if a.mode == 'gpu' else '', 'F1_COUNTS': str(RT/f'f1_counts_{tag}.json')}
    prof = RT/f'profile_{tag}.pstats'; t0 = time.time()
    r = subprocess.run(['nice', '-n', '10', 'taskset', '-c', a.cores, sys.executable, '-S', '-m', 'cProfile', '-o', str(prof), str(src/'casmi_final.py'), *args],
                       env=env, cwd=str(src), capture_output=True, text=True)
    wall = time.time()-t0
    (RT/f'run_{tag}.log').write_text(r.stdout[-20000:] + '\nSTDERR\n' + r.stderr[-8000:])
    rep = {'mode': a.mode, 'patch': a.patch, 'molecules': a.n, 'cores': a.cores, 'rc': r.returncode, 'wall_s': round(wall, 1), 'per_molecule_s': round(wall/a.n, 1)}
    if prof.exists():
        st = pstats.Stats(str(prof)); top = []
        for (f, ln, fn), (cc, nc, tt, ct, _) in st.stats.items():
            top.append((ct, tt, nc, f'{Path(f).name}:{ln}:{fn}'))
        top.sort(reverse=True)
        rep['cumulative_top'] = [{'fn': x[3], 'cum_s': round(x[0], 1), 'self_s': round(x[1], 1), 'calls': x[2]} for x in top[:45]]
        top.sort(key=lambda x: -x[1]); rep['self_top'] = [{'fn': x[3], 'self_s': round(x[1], 1), 'calls': x[2]} for x in top[:25]]
    (RT/f'profile_{tag}.json').write_text(json.dumps(rep, indent=1)); print(json.dumps({k: v for k, v in rep.items() if not k.endswith('_top')}))


if __name__ == '__main__':
    main()
