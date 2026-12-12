#!/usr/bin/env python3
"""Data for the composer in 00_index.html: per open case the scores of every model block, so the page can rank the candidates again with other
blocks and weights. Claude 0440f7, 12-12-2026.

  blokken_node2.py score --set U|R [--procs N]     the fingerprint networks (FPNet versions and parts) on the saved candidate pools, and the 15
                                                   LightGBM models of the E5 blend again for each of them. Nothing is trained.
  blokken_node2.py pakket --set U,R --out DIR      everything `score` needs for the shards that are not done, as DIR/pak.tar (networks, rankers, code) and
                                                   one DIR/tabel_<name>.tar per shard, for Colab CPU machines; no labels inside
  BLOKKEN_PAK=DIR blokken_node2.py score ...       the same scoring from such a folder
  blokken_node2.py z3 --procs N                    out-of-fold scores of the Z3 zoo ranker on the R3DEV views, per candidate (saved fold models)
  blokken_node2.py z4 --arm Z4be --procs N         out-of-fold scores of a Z4 ranker for the open cases and R3DEV, and the ranks that z4_train.py measured with them
  blokken_node2.py pack  --set U|R --out DIR       candidates that can matter per case, columns and pool statistics -> DIR/blokken_<SET>.js
U = the open cases of set U (closed() and RESERVED of export_node2.py decide; the closed ones are dropped before anything is computed).
R = the 679 R3DEV views: the second opinion, with natural products but without timsTOF.
Control: variant 'v7' must give back the fp_mlp and ranker scores that the notebook saved (largest difference in the receipt)."""
import argparse
import concurrent.futures as cf
import hashlib
import json
import multiprocessing as mp
import os
import sys
import time
from pathlib import Path

import numpy as np

K = Path('/media/knight2/claude-data/knight1')
N, STAGE = K / 'testcases15k_20261212', K / 'kaggle_input_stage_20261211'
RUN, INP = Path('/dev/shm/testcases15k/runs/V39cp_v2_U'), Path('/mnt/pmem1/casmi26/tc15k_inputs/V39cp_v2_U/shard_01')
PRJ, NB = RUN / 'shard_01/project', INP / 'notebooks/develuse'
R3, Z4 = K / 'zoo_20261211/inputs_prodpool', Path('/dev/shm/testcases15k/z4')
TMP = Path('/dev/shm/index15k_20261212/blokken')
NETS = {'v7': STAGE / 'casmi26-fpnet-v7-node2-a5000-20261128', 'v8': STAGE / 'casmi26-fpnet-v8-node2-a5000-20261128', 'v6': K / 'casmi26/data/v6/out',
        'lw': STAGE / 'casmi26-fpnet-v7-lwft2-20261130', 'nas': STAGE / 'casmi26-fpnet-nas-colab'}
# variant: ([(network, part)], CSI log-odds blended in as in the notebook). Parts of one family are averaged first, then the families
VAR = {'v7': ([('v7', 'tf'), ('v7', 'mlp')], True), 'v7_geen_csi': ([('v7', 'tf'), ('v7', 'mlp')], False), 'v7_tf': ([('v7', 'tf')], True), 'v7_mlp': ([('v7', 'mlp')], True),
       'v8': ([('v8', 'tf'), ('v8', 'mlp')], True), 'v7v8': ([('v7', 'tf'), ('v8', 'tf'), ('v7', 'mlp')], True), 'v6': ([('v6', 'tf'), ('v6', 'mlp')], True),
       'lw': ([('lw', 'tf'), ('lw', 'mlp')], True), 'nas': ([('nas', 'tf'), ('nas', 'mlp')], True), 'uit': ([], False)}
RK = ('P', 'B', 'S', 'R4b', 'R4s')
FPC = ('fp_mlp', 'fp_mlp_gap', 'st_fp_mlp_gap', 'st_fp_mlp_z')
_G = {}
PAK = os.environ.get('BLOKKEN_PAK')                         # on Colab: the unpacked package; node2 needs no setting
if PAK:
    PAK = Path(PAK)
    TMP = PAK / 'uit'


def rankers():
    """Folder with the three models and feature list per ranker."""
    if PAK:
        return {k: PAK / 'rankers' / k for k in RK}
    cfg = json.loads(next(NB.rglob('final_config.json')).read_text())
    h2e, h2g = NB / 'casmi26-h2e-rkfix/out/rankers', NB / 'casmi26-h2g-regularized-ranker/out/rankers'
    return {'P': NB / 'casmi26-audit-v4-analysis/out/rankers' / cfg['ranker_subdir'], 'B': h2e / 'E_bal', 'S': h2e / 'E_spec', 'R4b': h2g / 'R4_extratrees_bal', 'R4s': h2g / 'R4_extratrees_spec'}


def features(k, d):
    if k == 'P' and not PAK:
        return json.loads(next(NB.rglob('final_config.json')).read_text())['features']
    return json.loads((d / 'features.json').read_text())


def sha16(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()[:16]


def open_cases():
    """{molecule_id: shard} of set U without the closed classes and the reserved shards: the same rule as the page."""
    import polars as pl
    import export_node2 as E
    lab = pl.read_parquet(N / 'U/U_labels.parquet', columns=['molecule_id', 'inchikey14_raw'])
    ok = {m for m, k in lab.iter_rows() if not E.closed('U', k)}
    out = {}
    for d in sorted(Path('/dev/shm/testcases15k/shardsU').glob('shard_*')):
        if d.name not in E.RESERVED['U']:
            out.update((m, d.name) for m in pl.read_parquet(d / 'test.parquet', columns=['molecule_id'])['molecule_id'].unique().to_list() if m in ok)
    return out


def csi_prior():
    """The bit prior of casmi_final.py (25,000 sampled SMILES of the capped library, seed 42)."""
    import polars as pl
    from rdkit import Chem, RDLogger
    from rdkit.Chem import rdFingerprintGenerator
    RDLogger.DisableLog('rdApp.*')
    lib, cap = NB / 'casmi26-library-asset-all/library_all/refs.parquet', NB / 'casmi26-library-asset/library/refs.parquet'
    ra, rc = pl.read_parquet(lib), pl.read_parquet(cap, columns=['row_id'])['row_id'].to_numpy()
    mask = np.isin(ra['row_id'].to_numpy(), rc)
    u = sorted({s for s, m in zip(ra['normalized_smiles'].to_list(), mask) if m and isinstance(s, str) and s})
    if len(u) > 25000:
        u = [u[int(i)] for i in np.random.default_rng(42).choice(len(u), size=25000, replace=False)]
    g, cnt, ok = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=4096, includeChirality=False), np.zeros(4096), 0
    for s in u:
        m = Chem.MolFromSmiles(s)
        if m is not None:
            cnt[list(g.GetFingerprint(m).GetOnBits())] += 1.0
            ok += 1
    return np.clip((cnt + 1.0) / (ok + 2.0), 1e-4, 0.999).astype(np.float64)


def init():
    """Models once per worker process: fingerprint networks and rankers of the notebook, one thread each."""
    os.environ.update(OMP_NUM_THREADS='1', POLARS_MAX_THREADS='1')
    sys.path[:0] = [str(PAK / 'code')] if PAK else [str(PRJ), str(RUN / 'shard_01/work'), str(Path(__file__).resolve().parent)]
    from shared_matrix_runtime import install_zero_pandas_guard     # the notebook's own rule: no pandas in this process
    install_zero_pandas_guard()
    import torch
    torch.set_num_threads(1)
    import lightgbm as lgb
    import casmi_final
    _G['cf'] = casmi_final
    _G['nets'] = {n: (PAK or TMP) / 'nets' / n for n in NETS}       # links to the weights, without the CNN part that no notebook uses
    _G['rk'] = {k: ([lgb.Booster(model_file=str(p)) for p in sorted(x.glob('classmixed_ranker_seed*.txt'))], features(k, x)) for k, x in rankers().items()}
    pi = np.load((PAK or TMP) / 'csi_prior.npy')
    _G['lp'], _G['l1'] = np.log(pi), np.log(1.0 - pi)


def net_scores(C, probs, parts, csi):
    """fp_mlp of one molecule as casmi_final.py makes it: probability-Tanimoto per family, then half of it replaced by the CSI log-odds."""
    fam = {}
    for n, f in parts:
        fam.setdefault(f, []).append(probs[n][f])
    fam = {f: np.mean(v, axis=0) for f, v in fam.items()}
    tan = lambda pr: ((i := C @ pr) / (pr.sum() + C.sum(1) - i + 1e-6)).astype(np.float32)
    s = np.mean([tan(p) for p in fam.values()], axis=0).astype(np.float32)
    if csi and len(C) > 1:
        p = np.clip(np.mean(list(fam.values()), axis=0), 1e-4, 1.0 - 1e-4).astype(np.float64)
        lp, l1 = np.log(p), np.log(1.0 - p)
        llr = C.astype(np.float64) @ ((lp - l1) - (_G['lp'] - _G['l1'])) + float((l1 - _G['l1']).sum())
        z = (llr - float(llr.mean())) / (float(llr.std()) + 1e-6)
        s = (0.5 * s + 0.5 * np.clip(float(s.mean()) + (float(s.std()) + 1e-6) * z, 0.0, 1.0).astype(np.float32)).astype(np.float32)
    return s


def queries(path, keep):
    """Spectra per molecule through the notebook's own reader (repairs, mean collision energy)."""
    import polars as pl
    from competition_safe_inference import prepare_queries
    q, _ = prepare_queries(path)
    ce = pl.read_parquet(path, columns=['collision_energy_ev'])['collision_energy_ev']
    if isinstance(ce.dtype, (pl.List, pl.Array)):
        ce = ce.list.mean()
    q = q.with_columns(ce.cast(pl.Float64, strict=False).alias('ce'))
    return {g['molecule_id'][0]: g.to_dicts() for g in q.partition_by('molecule_id', maintain_order=True) if g['molecule_id'][0] in keep}


def score(job):
    """One shard (U) or one slice of views (R): Z[variant, ranker, row] z-normalised per pool, FP[variant, row] and the differences with the notebook."""
    import polars as pl
    name, mids, table, test, out = job
    t0, tn = time.time(), {}
    c = pl.scan_parquet(table).with_columns(pl.col('molecule_id').cast(pl.Utf8)).filter(pl.col('molecule_id').is_in(mids)).collect()
    sp = queries(test, set(mids))
    order = list(dict.fromkeys(c['molecule_id'].to_list()))
    probs = {m: {} for m in order}
    for n, d in _G['nets'].items():
        t = time.time()
        with open(os.devnull, 'w') as null:
            old, sys.stdout = sys.stdout, null
            try:
                got = _G['cf'].fp_probabilities([d], {m: sp[m] for m in order})
            finally:
                sys.stdout = old
        for m in order:
            probs[m][n] = got.get(m)
        tn[n] = round(time.time() - t, 2)
    ids, smi = c['molecule_id'].to_numpy(), c['cand_smiles'].to_list()
    cut = np.flatnonzero(np.r_[True, ids[1:] != ids[:-1], True])
    assert len(cut) - 1 == len(order), 'rows of one molecule are not together'
    V = list(VAR)
    F = np.zeros((len(V), 4, c.height), np.float32)
    has = np.zeros(len(order), bool)
    for i, m in enumerate(order):
        a, b = cut[i], cut[i + 1]
        if any(probs[m][n] is None for n in NETS):
            continue                                # no usable peaks: the notebook has no fingerprint score either
        has[i] = True
        C = np.stack([_G['cf']._fp4096(s) for s in smi[a:b]])
        _G['cf']._FPCACHE.clear()
        for v, (parts, csi) in enumerate(VAR.values()):
            if parts:
                s = net_scores(C, probs[m], parts, csi)
                x = np.nan_to_num(s.astype(np.float64))
                F[v, 0, a:b], F[v, 1, a:b], F[v, 2, a:b], F[v, 3, a:b] = s, s - s.max(), x - x.max(), (x - x.mean()) / (x.std() + 1e-9)
    Z, S0 = np.zeros((len(V), len(RK), c.height), np.float32), {}
    diff = {}
    for r, k in enumerate(RK):
        boosters, feats = _G['rk'][k]
        X = np.stack([c[f].to_numpy().astype(np.float32) for f in feats], 1)
        at = [(j, FPC.index(f)) for j, f in enumerate(feats) if f in FPC]
        for v in range(len(V)):
            for j, q in at:
                X[:, j] = F[v, q]
            s = np.mean([b.predict(X, num_threads=1) for b in boosters], axis=0)
            if v == 0:
                diff[k] = float(np.abs(s - c['_s' + k].to_numpy()).max())
            for i in range(len(order)):
                a, b = cut[i], cut[i + 1]
                Z[v, r, a:b] = (s[a:b] - s[a:b].mean()) / (s[a:b].std() + 1e-9)
    diff['fp_mlp'] = float(np.abs(F[0, 0] - c['fp_mlp'].to_numpy()).max())
    np.savez(out, Z=Z, FP=F[:, 0], ids=np.array(order), cut=cut, has=has)
    return {'name': name, 'molecules': len(order), 'rows': c.height, 'zonder_net': int((~has).sum()), 'diff': diff, 'seconds': round(time.time() - t0, 1), 'net_seconds': tn, 'spectra': sum(len(v) for v in sp.values())}


def jobs(which):
    import polars as pl
    out = TMP / which
    out.mkdir(parents=True, exist_ok=True)
    if PAK:
        return [(n, json.loads((d / 'ids.json').read_text()), d / 'tabel.parquet', d / 'spectra.parquet', out / f'{n}.npz') for d in sorted((PAK / 'tabel' / which).glob('*')) for n in [d.name] if not (out / f'{n}.npz').exists()]
    if which == 'U':
        by = {}
        for m, s in open_cases().items():
            by.setdefault(s, []).append(m)
        return [(s, ms, RUN / s / 'work/ctx_candidates_stage10.parquet', f'/dev/shm/testcases15k/shardsU/{s}/test.parquet', out / f'{s}.npz') for s, ms in sorted(by.items())]
    v = pl.read_parquet(Z4 / 'r3dev_meta.parquet', columns=['molecule_id'])['molecule_id'].unique(maintain_order=True).to_list()
    return [(f'deel_{i:02d}', v[i::24], R3 / 'e5_dump.parquet', R3 / 'dev_test.parquet', out / f'deel_{i:02d}.npz') for i in range(24)]


def pakket(sets, out):
    """Package for other machines: one tar with networks, rankers and code, and one tar per shard or slice that has no result yet."""
    import tarfile

    import polars as pl
    out.mkdir(parents=True, exist_ok=True)
    R, rec = rankers(), {'sets': {}, 'utc': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}
    feats = {k: features(k, d) for k, d in R.items()}
    with tarfile.open(out / 'pak.tar', 'w') as t:
        for n in NETS:
            for f in ('fpnet_config.json', 'fpnet_tf.pt', 'fpnet_mlp.pt'):
                if n == 'v8' and f == 'fpnet_mlp.pt':          # the same file as v7; the runner links it
                    assert sha16(NETS['v8'] / f) == sha16(NETS['v7'] / f)
                    continue
                t.add((TMP / 'nets' / n / f).resolve(), f'nets/{n}/{f}')
        for k, d in R.items():
            for p in sorted(d.glob('classmixed_ranker_seed*.txt')):
                t.add(p.resolve(), f'rankers/{k}/{p.name}')
            q = out / f'features_{k}.json'
            q.write_text(json.dumps(feats[k]))
            t.add(q, f'rankers/{k}/features.json')
            q.unlink()
        for p in [*sorted(PRJ.glob('*.py')), RUN / 'shard_01/work/shared_matrix_runtime.py', Path(__file__).resolve()]:
            t.add(p.resolve(), f'code/{p.name}')
        t.add(TMP / 'csi_prior.npy', 'csi_prior.npy')
    cols = ['molecule_id', 'cand_smiles', 'fp_mlp', *['_s' + k for k in RK], *sorted({f for v in feats.values() for f in v} - {'fp_mlp'})]
    for w in sets:
        for name, mids, table, test, o in jobs(w):
            if Path(o).exists():
                continue
            d = out / 'tmp'
            d.mkdir(exist_ok=True)
            c = pl.scan_parquet(table).with_columns(pl.col('molecule_id').cast(pl.Utf8)).filter(pl.col('molecule_id').is_in(mids)).select(cols).collect()
            c.write_parquet(d / 'tabel.parquet', compression='zstd', compression_level=9)
            pl.read_parquet(test).filter(pl.col('molecule_id').cast(pl.Utf8).is_in(mids)).write_parquet(d / 'spectra.parquet')
            (d / 'ids.json').write_text(json.dumps(mids))
            with tarfile.open(out / f'tabel_{w}_{name}.tar', 'w') as t:
                for f in ('tabel.parquet', 'spectra.parquet', 'ids.json'):
                    t.add(d / f, f'tabel/{w}/{name}/{f}')
            rec['sets'].setdefault(w, {})[name] = {'moleculen': len(mids), 'rijen': c.height, 'mb': round((out / f'tabel_{w}_{name}.tar').stat().st_size / 1e6, 1)}
    rec['pak_mb'] = round((out / 'pak.tar').stat().st_size / 1e6, 1)
    rec['sha256'] = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(out.glob('*.tar'))}
    (out / 'pakket.json').write_text(json.dumps(rec, indent=1))
    print(json.dumps({**rec, 'sha256': len(rec['sha256']), 'sets': {w: [len(v), sum(x['rijen'] for x in v.values()), round(sum(x['mb'] for x in v.values()), 1)] for w, v in rec['sets'].items()}}))


def z3_r3dev(nthread):
    """Per candidate the score of the three Z3 models that did not train on this molecule, in the row order of the Z4 table."""
    sys.path.insert(0, str(N))
    import xgboost as xgb
    import z4_train as z
    b, blank = z.Block(Z4, 'r3dev'), np.array([], dtype=int)
    out = np.full(len(b.y), np.nan, np.float32)
    for k in range(5):
        bst = []
        for f in sorted((z.Z3 / 'models/A2').glob(f'fold{k}_seed*.json')):
            m = xgb.Booster()
            m.load_model(str(f))
            m.set_param({'device': 'cpu', 'nthread': nthread})
            bst.append(m)
        assert len(bst) == 3
        for i, s in z.predict(bst, b, blank, '', [i for i in range(len(b.mids)) if b.fold[i] == k]).items():
            out[b.start[i]:b.stop[i]] = s
    assert np.isfinite(out).all()
    np.save(TMP / 'r3dev_z3_oof.npy', out)
    print(json.dumps({'views': len(b.mids), 'rows': len(out)}))


def z4_oof(arm, nthread):
    """Per candidate the score of the Z4 model that did not train on this molecule, in the row order of the Z4 tables; NaN for cases that are not open."""
    sys.path.insert(0, str(N))
    import polars as pl
    import z4_train as z
    by, out = {}, TMP / 'z4oof'
    out.mkdir(exist_ok=True)
    for m, s in open_cases().items():
        by.setdefault(s, set()).add(m)
    blank, jev = z.columns(arm)
    a = argparse.Namespace(boosters=f'/dev/shm/testcases15k/z4boost_cpu/{arm}', rounds=z.ROUNDS, nthread=nthread)
    bst = [z.booster(a, f'{arm}_fold{k}', None) for k in range(5)]
    n = 0
    for name in [*sorted(by), 'r3dev']:
        b = z.Block(Z4, name, None if name == 'r3dev' else RUN)
        s4 = np.full(len(b.y), np.nan, np.float32)
        for k in range(5):
            for i, s in z.predict([bst[k]], b, blank, jev, [i for i, m in enumerate(b.mids) if b.fold[i] == k and (name == 'r3dev' or m in by[name])]).items():
                s4[b.start[i]:b.stop[i]] = s
                n += 1
        np.save(out / f'{name}.npy', s4)
    c = pl.read_parquet(f'/dev/shm/testcases15k/z4out/cv_{arm}.parquet')
    ok = set().union(*by.values())
    rank = lambda v: [round(1 / x) if x else 0 for x in v]
    (out / 'controle.json').write_text(json.dumps({'arm': arm, **{s: {r['molecule_id']: rank([r[m] for m in z.MODES]) for r in c.filter(pl.col('set') == s).to_dicts() if s == 'R' or r['molecule_id'] in ok} for s in 'UR'}, 'standen': list(z.MODES)}))
    print(json.dumps({'arm': arm, 'cases': n, 'shards': len(by)}))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('cmd', choices=('score', 'z3', 'z4', 'pack', 'pakket'))
    ap.add_argument('--set', default='U', help='U, R or, for pakket, U,R')
    ap.add_argument('--procs', type=int, default=10)
    ap.add_argument('--arm', default='Z4be')
    ap.add_argument('--only', default=None, help='one shard or slice, to time it')
    ap.add_argument('--out', default='/dev/shm/index15k_20261212/out')
    ap.add_argument('--basis', action='store_true', help='pack: only the running version, when the networks have not been scored yet')
    a = ap.parse_args()
    if a.cmd == 'pack':
        import blokken_pak
        return blokken_pak.main(a)
    TMP.mkdir(parents=True, exist_ok=True)
    if a.cmd == 'z3':
        return z3_r3dev(a.procs)
    if a.cmd == 'z4':
        return z4_oof(a.arm, a.procs)
    if a.cmd == 'pakket':
        return pakket(a.set.split(','), Path(a.out))
    if PAK:
        todo, got = [j for j in jobs(a.set) if a.only in (None, j[0])], 0
        with cf.ProcessPoolExecutor(min(a.procs, len(todo) or 1), mp_context=mp.get_context('spawn'), initializer=init) as ex:
            for f in cf.as_completed([ex.submit(score, j) for j in todo]):
                r = f.result()
                (TMP / a.set / f"{r['name']}.json").write_text(json.dumps(r))
                print(json.dumps(r), flush=True)
        return
    for n, d in NETS.items():
        t = TMP / 'nets' / n
        t.mkdir(parents=True, exist_ok=True)
        for f in ('fpnet_config.json', 'fpnet_tf.pt', 'fpnet_mlp.pt'):
            if not (t / f).exists():
                (t / f).symlink_to(d / f)
    if not (TMP / 'csi_prior.npy').exists():
        np.save(TMP / 'csi_prior.npy', csi_prior())
    pi = np.load(TMP / 'csi_prior.npy')
    audit = json.loads((RUN / 'shard_01/work/submission_audit.json').read_text())['csi_prior']['prior_vector_sha256']
    got = hashlib.sha256(pi.tobytes()).hexdigest()
    print(json.dumps({'csi_prior_gelijk_aan_notebook': got == audit}), flush=True)
    todo = [j for j in jobs(a.set) if a.only in (None, j[0])]
    t0, res = time.time(), []
    with cf.ProcessPoolExecutor(min(a.procs, len(todo)), mp_context=mp.get_context('spawn'), initializer=init) as ex:
        for r in ex.map(score, todo):
            res.append(r)
            print(json.dumps(r), flush=True)
    worst = {k: max(r['diff'][k] for r in res) for k in res[0]['diff']}
    rec = {'set': a.set, 'molecules': sum(r['molecules'] for r in res), 'rows': sum(r['rows'] for r in res), 'spectra': sum(r['spectra'] for r in res), 'zonder_net': sum(r['zonder_net'] for r in res), 'grootste_verschil_met_notebook': worst,
           'net_seconden': {n: round(sum(r['net_seconds'][n] for r in res), 1) for n in NETS}, 'varianten': {k: {'delen': [f'{x}:{y}' for x, y in p], 'csi': c} for k, (p, c) in VAR.items()},
           'csi_prior_gelijk': got == audit, 'gewichten': {n: {f: sha16(d / f) for f in ('fpnet_tf.pt', 'fpnet_mlp.pt')} for n, d in NETS.items()}, 'seconds': round(time.time() - t0, 1)}
    if a.only is None:
        (TMP / f'score_{a.set}.json').write_text(json.dumps(rec, indent=1))
    print(json.dumps(rec))


if __name__ == '__main__':
    main()
