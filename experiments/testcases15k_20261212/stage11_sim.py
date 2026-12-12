#!/usr/bin/env python3
"""The notebook's last ranking step (finalize_cascade_and_late_dedup, V39co/V39cp base) recomputed from the saved stage-10 table of every molecule
of set U, shards 0-34, with other settings. The first variant must give back the notebook's own lists. Also on the R3DEV views of the replay of
9 December (smaller pools, channels of that version). Claude 0440f7, 12-12-2026.

  stage11_sim.py [NPROC]                    the comparison on set U and R3DEV (reads labels)
  stage11_sim.py lists RUN OUTDIR [NPROC]   BLIND: for every finished shard of a run the lists of V39cu (E5 as the last step), one parquet per shard
                                            (molecule_id, keys). Reads no labels; stops when the production settings do not give back the notebook's lists."""
import concurrent.futures as cf
import json
import sys
from pathlib import Path

import numpy as np
import polars as pl

import z4_train as z

N = Path(__file__).resolve().parent
W = {'e5_unbiased': 0.24, 'ev_c104_lib_t2_guard': 0.06, 'ev_peel_xlib_consensus': 0.09, 'ev_bruker_timstof_cal': 0.07, 'ev_bit_loglik': 0.05, 'ev_neighbor_net': 0.07, 'ev_formula_docs': 0.08,
     'ev_aprior_adduct': 0.03, 'ev_vt0_parent': 0.02, 'ev_stability_peel': 0.01, 'ev_bio5_feedback': 0.02}
no = lambda *k: {a: b for a, b in W.items() if a not in k}
VARIANTS = {'productie': (W, 1.25, None), 'zonder wissel op plaats 1': (W, 1e9, None), 'zonder consensus': (no('ev_peel_xlib_consensus'), 1.25, None), 'zonder consensus en zonder wissel': (no('ev_peel_xlib_consensus'), 1e9, None),
            'consensus begrensd op 3': (W, 1.25, 3.0), 'zonder consensus en lib_t2_guard': (no('ev_peel_xlib_consensus', 'ev_c104_lib_t2_guard'), 1.25, None), 'alleen E5': ({'e5_unbiased': 1.0}, 1e9, None)}


def zn(v):
    s = v.std()
    return (v - v.mean()) / s if s > 1e-12 else np.zeros_like(v)


def final(col, keys, smi, w, gate, clip):
    """Same steps as the notebook: RRF of leader rank and evidence rank, best row per key, gated swap at rank 1, diverse tail from place 15."""
    ev = np.zeros(len(keys))
    for c, x in w.items():
        if c in col:
            v = np.nan_to_num(col[c], nan=0.0)
            ev += x * (np.clip(v, -clip, clip) if clip and c == 'ev_peel_xlib_consensus' else v)
    e, l = zn(ev), zn(col['e5_unbiased'])
    r_l, r_e = (np.argsort(np.argsort(-q, kind='mergesort')) + 1 for q in (l, e))
    rrf = 1.0 / (3.0 + r_l) + 0.75 / (3.0 + r_e)
    best = {}
    for i, k in enumerate(keys):
        if k and smi[i]:
            t = (rrf[i], e[i], l[i])
            if k not in best or (-t[0], -t[1]) < (-best[k][0], -best[k][1]):
                best[k] = t
    reps = [(*v, k) for k, v in best.items()]
    if not reps:
        return []
    lb, eb = max(reps, key=lambda x: x[2]), max(reps, key=lambda x: x[1])
    r1 = eb[3] if eb[3] != lb[3] and eb[1] - lb[1] >= gate else lb[3]
    reps.sort(key=lambda x: (-x[0], -x[1]))
    top = [r1] + [r[3] for r in reps if r[3] != r1][:13]
    used, pre = set(top), {k[:8] for k in top}
    rem = [r[3] for r in reps if r[3] not in used]
    for first in (True, False):
        for k in rem:
            if len(top) == 25:
                break
            if k not in used and (not first or k[:8] not in pre):
                used.add(k), pre.add(k[:8]), top.append(k)
    return top


def shard(s):
    class A:
        cmd, z4, runs = 'sim', '/dev/shm/testcases15k/z4', '/dev/shm/testcases15k/runs/V39cp_v2_U'
    labels = z.load_labels(str(N / 'U/U_labels.parquet'))
    b = z.open_blocks(A, [s], r3dev=False)[0][0]
    need = sorted(set(W))
    c = pl.read_parquet(Path(A.runs) / b.name / 'work/ctx_candidates_stage10.parquet')
    smi = 'canonical_isomeric_smiles' if 'canonical_isomeric_smiles' in c.columns else 'output_smiles'
    out = []
    G = {str(k[0]): v for k, v in c.group_by('molecule_id', maintain_order=True)}
    for i, m in enumerate(b.mids):
        d, t = G[m], z.truth_keys(b, i, labels)
        col = {x: d[x].to_numpy().astype(np.float64) for x in need if x in d.columns}
        keys, sm = d['cand_key'].cast(pl.Utf8).fill_null('').to_list(), d[smi].fill_null('').to_list()
        r = {'molecule_id': m, 'metric_key': b.metric[i], 'pool': d.height}
        for n, (w, g, cl) in VARIANTS.items():
            L = final(col, keys, sm, w, g, cl)
            r[n] = z.rr_of(L, t)
            if n == 'productie':
                r['gelijk'] = L == b.prod.get(m, [])
                r['notebook'] = z.rr_of(b.prod.get(m, []), t)
        out.append(r)
    return out


def blind(job):
    run, name, out = job
    w = Path('/dev/shm/testcases15k/runs') / run / name / 'work'
    c = pl.read_parquet(w / 'ctx_candidates_stage10.parquet').with_columns(pl.col('molecule_id').cast(pl.Utf8))
    smi = 'canonical_isomeric_smiles' if 'canonical_isomeric_smiles' in c.columns else 'output_smiles'
    nb = {str(r['molecule_id']): list(r['keys']) for r in map(json.loads, filter(str.strip, (w / 'pre_compose_lists.jsonl').read_text().splitlines()))}
    rows, same = [], 0
    for (m,), d in c.group_by('molecule_id', maintain_order=True):
        col = {x: d[x].to_numpy().astype(np.float64) for x in W if x in d.columns}
        keys, sm = d['cand_key'].cast(pl.Utf8).fill_null('').to_list(), d[smi].fill_null('').to_list()
        same += final(col, keys, sm, *VARIANTS['productie']) == nb[m]
        rows.append({'molecule_id': m, 'keys': final(col, keys, sm, *VARIANTS['alleen E5'])})
    assert same == len(rows) == len(nb), (name, same, len(rows), len(nb))
    pl.DataFrame(rows).write_parquet(Path(out) / f'{name}_e5final.parquet')
    return name, len(rows)


def replay():
    c = pl.read_parquet('/media/knight2/claude-data/knight1/finalist_replay_20261209/replay_r4_riskon/scored.parquet')
    cls = dict(pl.read_parquet('/media/knight2/claude-data/knight1/finalist_replay_20261209/replay_r4_riskon/ranks.parquet').select('_group', 'cls').iter_rows())
    key = dict(pl.read_parquet('/media/knight2/claude-data/knight1/finalist_replay_20261209/replay_r4_riskon/ranks.parquet').select('_group', 'key').iter_rows())
    out = []
    for (m,), d in c.group_by('molecule_id', maintain_order=True):
        col = {x: d[x].to_numpy().astype(np.float64) for x in W if x in d.columns}
        keys = d['cand_key'].cast(pl.Utf8).fill_null('').to_list()
        t = {k for k, y in zip(keys, d['label'].to_list()) if y}
        out.append({'molecule_id': str(m), 'metric_key': key.get(m, str(m)), 'cls': cls.get(m, '?'), 'pool': d.height, **{n: z.rr_of(final(col, keys, d['canonical_isomeric_smiles'].fill_null('').to_list(), *v), t) for n, v in VARIANTS.items()}})
    return out


if __name__ == '__main__':
    import multiprocessing as mp
    if sys.argv[1:2] == ['lists']:
        run, out = sys.argv[2:4]
        todo = [(run, p.name, out) for p in sorted(Path('/dev/shm/testcases15k/runs', run).glob('shard_*')) if (p / 'work/runner_receipt.json').is_file() and not (Path(out) / f'{p.name}_e5final.parquet').is_file()]
        Path(out).mkdir(parents=True, exist_ok=True)
        with cf.ProcessPoolExecutor(int(sys.argv[4]) if len(sys.argv) > 4 else 4, mp_context=mp.get_context('spawn')) as ex:
            done = list(ex.map(blind, todo))
        print(json.dumps({'run': run, 'shards': len(done), 'molecules': sum(n for _, n in done), 'production_lists_equal': True}))
        sys.exit(0)
    S = [s for s in range(35) if Path(f'/dev/shm/testcases15k/z4/shard_{s:02d}.json').is_file()]
    with cf.ProcessPoolExecutor(int(sys.argv[1]) if len(sys.argv) > 1 else 4, mp_context=mp.get_context('spawn')) as ex:
        rows = [r for x in ex.map(shard, S) for r in x]
    U = pl.DataFrame(rows)
    res = {'U_molecules': U.height, 'lists_equal_to_notebook': round(float(U['gelijk'].mean()), 4), 'median_pool': float(U['pool'].median()), 'mrr_U': {}, 'R3DEV_views': 0, 'mrr_R3DEV': {}}
    R = pl.DataFrame(replay())
    res.update(R3DEV_views=R.height, median_pool_R3DEV=float(R['pool'].median()))
    for n in ['notebook', *VARIANTS]:
        d = (U[n] - U['productie']).to_numpy()
        res['mrr_U'][n] = {'mrr': round(float(U[n].mean()), 4), 'top1': round(float((U[n] == 1).mean()), 4), 'delta': round(float(d.mean()), 4), 'ci95': z.boot(U['metric_key'].to_list(), d)}
        if n in VARIANTS:
            d = (R[n] - R['productie']).to_numpy()
            res['mrr_R3DEV'][n] = {'mrr': round(float(R[n].mean()), 4), 'delta': round(float(d.mean()), 4), 'ci95': z.boot(R['metric_key'].to_list(), d), **{k: round(float(R.filter(pl.col('cls') == k)[n].mean()), 4) for k in sorted(R['cls'].unique())}}
    U.write_parquet('/dev/shm/testcases15k/stage11_U.parquet')
    (N / 'receipts/stage11_sim.json').write_text(json.dumps(res, indent=1, ensure_ascii=False) + '\n')
    print(json.dumps({k: v for k, v in res.items() if not k.startswith('mrr')}))
    for k in ('mrr_U', 'mrr_R3DEV'):
        print(k)
        for n, v in res[k].items():
            print(f'  {n:38s}', v)
