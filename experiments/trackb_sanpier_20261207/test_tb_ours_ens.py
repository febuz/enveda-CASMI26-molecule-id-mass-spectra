"""Harness test of the Track B ours2 seed-ensemble cells (Claude, 8 December 2026). CPU only, synthetic tables.

Builds the notebook with build_tb_ours_ens.py into a temp dir, then executes, with stubs for the upstream stages:
1. the `tb-own-bundle` cell's _tb_seed_zmean against an independent reference (tb_eval_strata.py's per-molecule
   (sc - mean) / (std + 1e-9) summed over arms), with arm tables in different row orders and some null scores;
2. the inserted K9 lines after A2 (final lists) and A3 (outside candidates), with score_final_lists / run_stage stubs
   that write a per-arm table; checks the files written, that BUNDLE is restored, and the hard failure paths.
Usage: uv run --with pyarrow --with numpy python3 test_tb_ours_ens.py ARM1,ARM2[,ARM3]
"""
import json, shutil, subprocess, sys, tempfile, textwrap
from pathlib import Path

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_tb_ours_ens as E   # noqa: E402

RNG = np.random.default_rng(20261208)
MOLS = [f'm{i:03d}' for i in range(12)]


def table(arm_seed, order_seed, null_frac=0.05, bad_ok=0.02):
    r = np.random.default_rng(arm_seed)
    rows = [(m, f'C{"C" * j}O') for m in MOLS for j in range(5 + int(m[1:]) % 7)]
    o = np.random.default_rng(order_seed).permutation(len(rows)); rows = [rows[i] for i in o]
    n = len(rows); sc = r.normal(0, 3, n); sc[r.random(n) < null_frac] = np.nan
    ok = r.random(n) > bad_ok
    return pa.table({'molecule_id': [a for a, _ in rows], 'smiles': [b for _, b in rows],
                     'neural_score': pa.array(sc, mask=np.isnan(sc)), 'neural_cos': r.random(n), 'neural_fp': r.random(n),
                     'neural_std': r.random(n), 'neural_ok': ok, 'processed': np.ones(n, bool), 'n_spectra': np.full(n, 2)})


def reference(ts):
    key = lambda t: {(a, b): i for i, (a, b) in enumerate(zip(t.column('molecule_id').to_pylist(), t.column('smiles').to_pylist()))}
    k0 = sorted(key(ts[0]))
    tot = {}
    for t in ts:
        ix = key(t); s = np.nan_to_num(t.column('neural_score').to_numpy(zero_copy_only=False).astype(float), nan=0.0)
        for m in MOLS:
            ks = [k for k in k0 if k[0] == m]; v = np.array([s[ix[k]] for k in ks])
            for k, z in zip(ks, (v - v.mean()) / (v.std() + 1e-9)):
                tot[k] = tot.get(k, 0.0) + z / len(ts)
    return tot


def main():
    arms = sys.argv[1].split(',')
    tmp = Path(tempfile.mkdtemp(prefix='tb_ens_test_'))
    subprocess.check_call([sys.executable, str(HERE / 'build_tb_ours_ens.py'), 'enstest', ','.join(arms), '--outdir', str(tmp / 'k')])
    nb = json.loads((tmp / 'k' / 'notebook.ipynb').read_text())
    own = next(''.join(c['source']) for c in nb['cells'] if c.get('id') == 'tb-own-bundle')
    g = {}; exec(compile(own, 'tb-own-bundle', 'exec'), g)
    assert [t['arm'] for t in g['TB_OWN_ARMS']] == arms

    # 1. z-mean against the tb_eval_strata reference (rank-equivalent: mean of z with std clip vs sum of z with +1e-9)
    ts = [table(10 + k, 100 + k) for k in range(len(arms))]
    paths = []
    for k, t in enumerate(ts):
        paths.append(tmp / f'a{k}.parquet'); pq.write_table(t, paths[-1])
    out = g['_tb_seed_zmean'](paths, [tmp / 'z.parquet'])
    ref = reference(ts)
    got = {(a, b): v for a, b, v in zip(out.column('molecule_id').to_pylist(), out.column('smiles').to_pylist(), out.column('neural_score').to_pylist())}
    assert set(got) == set(ref) and max(abs(got[k] - ref[k]) for k in ref) < 1e-6, 'z-mean differs from the tb_eval_strata reference'
    okref = {}
    for t in ts:
        for a, b, o in zip(t.column('molecule_id').to_pylist(), t.column('smiles').to_pylist(), t.column('neural_ok').to_pylist()):
            okref[(a, b)] = okref.get((a, b), True) and bool(o)
    assert all(bool(o) == okref[(a, b)] for a, b, o in zip(out.column('molecule_id').to_pylist(), out.column('smiles').to_pylist(), out.column('neural_ok').to_pylist()))
    assert pq.read_table(tmp / 'z.parquet').num_rows == out.num_rows
    # misaligned arm must raise
    bad = ts[1].slice(1); pq.write_table(bad, tmp / 'bad.parquet')
    try:
        g['_tb_seed_zmean']([paths[0], tmp / 'bad.parquet'], [tmp / 'zz.parquet']); raise SystemExit('misaligned arms did not raise')
    except AssertionError:
        pass

    # 2. the inserted K9 lines with upstream stubs
    root = tmp / 'root'; root.mkdir()
    bundles = [f'/kaggle/working/tb_own_bundle_{a}' for a in arms]
    arm_of = {b: k for k, b in enumerate(bundles)}
    st = {'BUNDLE': bundles[0]}

    def score_final_lists():
        pq.write_table(table(10 + arm_of[st['g']['BUNDLE']], 100 + arm_of[st['g']['BUNDLE']]), root / 'neural_candidate_features.parquet'); return True

    def run_stage(cmd, log, title, quiet=False):
        b, outp = cmd[2], Path(cmd[6]); pq.write_table(table(50 + arm_of[b], 200 + arm_of[b]), outp)

    ns = dict(ROOT=root, CODE=Path('/kaggle/working/code'), NB_T0=0.0, shutil=shutil, sys=sys, OURS_OK=True,
              OURS_BUNDLES=bundles, OURS_BUNDLE=bundles[0], BUNDLE=bundles[0], TB_OWN_ARMS=g['TB_OWN_ARMS'],
              _tb_seed_zmean=g['_tb_seed_zmean'], score_final_lists=score_final_lists, run_stage=run_stage)
    st['g'] = ns
    pq.write_table(table(10, 100), root / 'neural_candidate_features.parquet')   # arm 0, as upstream OURS pass left it
    pq.write_table(table(99, 999, 0.0, 0.2), root / 'neural_public.parquet')   # public ok rate about 0.8
    exec(compile(E.I2, 'I2', 'exec'), ns)
    assert ns['BUNDLE'] == bundles[0]
    fin = pq.read_table(root / 'neural_candidate_features.parquet')
    exp = g['_tb_seed_zmean']([root / f'tb_neural_ours_arm{k}.parquet' for k in range(len(arms))], [tmp / 'exp.parquet'])
    assert fin.equals(exp), 'final-list z-mean file differs'
    assert all((root / f'tb_neural_ours_arm{k}.parquet').is_file() for k in range(len(arms)))
    pq.write_table(table(50, 200), root / 'outsider_neural_features.parquet')
    shutil.copyfile(root / 'outsider_neural_features.parquet', root / 'outsider_ours.parquet')   # upstream A3 line
    exec(compile('if True:\n' + E.I3, 'I3', 'exec'), ns)
    o1, o2 = pq.read_table(root / 'outsider_ours.parquet'), pq.read_table(root / 'outsider_neural_features.parquet')
    oexp = g['_tb_seed_zmean']([root / f'tb_outsider_ours_arm{k}.parquet' for k in range(len(arms))], [tmp / 'oexp.parquet'])
    assert o1.equals(oexp) and o2.equals(oexp), 'outsider z-mean files differ'

    # a failing further arm must raise, not fall back
    ns2 = dict(ns); ns2['score_final_lists'] = lambda: False
    pq.write_table(table(10, 100), root / 'neural_candidate_features.parquet')
    try:
        exec(compile(E.I2, 'I2', 'exec'), ns2); raise SystemExit('failed arm did not raise')
    except AssertionError:
        pass
    print(json.dumps({'test': 'tb_ours_ens', 'arms': arms, 'zmean_vs_strata_ref': 'ok', 'k9_final_lists': 'ok', 'k9_outsiders': 'ok',
                      'misaligned_raises': True, 'failed_arm_raises': True, 'rows': fin.num_rows}))
    shutil.rmtree(tmp)


if __name__ == '__main__':
    main()
