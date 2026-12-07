"""FraGNNet stage-03 DAG cost on Kaggle-like CPUs (Claude, 6 December 2026).

Question: how many candidates per test molecule (K) can a 9 h Kaggle notebook (4 vCPUs) fragment with FraGNNet's DAG
step? The training prep (node2, 40 workers) gave 4.58 core-s per train molecule; test-time candidates are different
molecules, and Kaggle's 4 vCPUs are 2 physical cores with hyperthreads.
Two stages (one file):
* `select` (system python with polars): FRESHDEV top-K candidates by E0 baseline, dedup per (view, cand_key) as
  e_arms, SMILES from the U score file (same cand_smiles); random sample of N unique SMILES (seed 0) -> TXT. Also
  reports the share of FRESHDEV views with the truth within the top 5/10/15/25/40 (labels already read; no new info).
* `bench` (FraGNNet venv): mol_from_smiles (stage-02 defaults: ml_standardize, canonical tautomers) then
  frag_utils.timed_get_dags with the training flags (max_depth 3, h_prior, max_h_transfer 4, max_time 30, rest
  defaults), in a Pool(W). Run it under `taskset -c` on 2 cores + their siblings to mimic Kaggle.
Usage:
  python3 bench_fgn_dag.py select E5FULL U_FD K N OUT.txt
  taskset -c 40,88,41,89 fv/bin/python bench_fgn_dag.py bench IN.txt W OUT.json
"""
import json, os, sys, time


def select(e5f, u_fd, k, n, out):
    import glob, random
    import polars as pl
    fs = [f for f in sorted(glob.glob(f'{e5f}/FRESHDEV_*_p*.parquet')) if not f.endswith('_universe.parquet')]
    d = pl.concat([pl.read_parquet(f, columns=['_group', 'mid', 'cohort', 'cand_key', 'baseline', 'label']) for f in fs],
                  how='vertical_relaxed').filter(pl.col('cohort') == 'FRESHDEV')
    d = d.sort(['_group', 'baseline', 'cand_key'], descending=[False, True, False], maintain_order=True) \
         .unique(subset=['_group', 'cand_key'], keep='first', maintain_order=True) \
         .with_columns(pl.col('baseline').rank('ordinal', descending=True).over('_group').alias('r'))
    tr = d.filter(pl.col('label') > 0).group_by('_group').agg(pl.col('r').min()); nv = d['_group'].n_unique()
    share = {K: round(tr.filter(pl.col('r') <= K).height / nv, 4) for K in (1, 5, 10, 15, 25, 40)}
    sm = pl.read_parquet(u_fd, columns=['mid', 'cand_key', 'cand_smiles']).unique()
    top = d.filter(pl.col('r') <= k).join(sm, on=['mid', 'cand_key'], how='left')
    smis = sorted(set(top['cand_smiles'].drop_nulls().to_list()))
    random.Random(0).shuffle(smis)
    open(out, 'w').write('\n'.join(smis[:n]) + '\n')
    print(json.dumps({'views': nv, 'truth_within_topK_share': share, 'topK': k, 'rows_topK': top.height,
                      'smiles_missing': int(top['cand_smiles'].null_count()), 'unique_smiles_topK': len(smis),
                      'sampled': min(n, len(smis))}))


def _one(a):
    i, smi = a
    import fragnnet.utils.data_utils as du
    import fragnnet.utils.frag_utils as fu
    t0 = time.process_time(); w0 = time.monotonic()
    mol = du.mol_from_smiles(smi)
    ok, nodes = False, 0
    if mol is not None and not isinstance(mol, float):
        _, dd = fu.timed_get_dags(mol, i, 3, True, 4, 30, False, False, 3, False, 2, False, 0)
        ok = len(dd) > 0; nodes = int(dd['dag'].num_nodes) if ok else 0
    return {'cpu': time.process_time() - t0, 'wall': time.monotonic() - w0, 'ok': ok, 'nodes': nodes}


def bench(inp, w, out):
    import multiprocessing as mp
    import numpy as np
    smis = [s for s in open(inp).read().split('\n') if s]
    T0 = time.monotonic()
    with mp.get_context('fork').Pool(w) as p:
        res = p.map(_one, list(enumerate(smis)), chunksize=1)
    wall = time.monotonic() - T0
    c = np.array([r['cpu'] for r in res]); x = np.array([r['wall'] for r in res])
    rep = {'n': len(smis), 'workers': w, 'affinity': sorted(os.sched_getaffinity(0)), 'wall_s': round(wall, 1),
           'mol_per_s': round(len(smis) / wall, 4), 'cpu_s_mean': round(float(c.mean()), 3),
           'cpu_s_q': {q: round(float(np.quantile(c, q)), 3) for q in (.5, .9, .99)},
           'wall_s_max': round(float(x.max()), 1), 'hit_max_time_ge29s': int((x >= 29).sum()),
           'failed': int(sum(not r['ok'] for r in res)), 'nodes_median': float(np.median([r['nodes'] for r in res]))}
    json.dump(rep, open(out, 'w'), indent=1); print(json.dumps(rep))


if __name__ == '__main__':
    if sys.argv[1] == 'select':
        select(sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5]), sys.argv[6])
    else:
        bench(sys.argv[2], int(sys.argv[3]), sys.argv[4])
