"""FraGNNet DAGs for the dev top-K candidates (A1 arm inputs) on node2 CPU (Claude, 6 December 2026).

Stage `select` (system python, polars): for R3TRAIN, R3DEV and FRESHDEV, the top-K candidates per view by the E0
baseline (dedup per (view, cand_key) as e_arms), SMILES from the U score files. Writes cands_topK.parquet
(cohort, _group, mid, cand_key, cand_smiles, r) and smiles_topK.txt (sorted unique SMILES; line index = mol_id).
Stage `run` (FraGNNet venv): stage-02 mol standardisation + frag_utils.timed_get_dags with the training flags
(max_depth 3, h_prior, max_h_transfer 4, max_time 30, rest defaults), one dags/{mol_id}.pkl.bz2 per molecule written
by the worker (frag_utils.get_dag_output_path / dump_dag_pickle, as stage 03). Resumable: molecules with an output
file are skipped, so a stop loses only the molecules in flight. meta_info.json ({mol_id: [nodes, edges]}) and
failures.json are rewritten every 2,000 results and at the end.
Usage:
  python3 fgn_dag_prep.py select E5FULL U_R3 U_FD K OUTDIR
  fv/bin/python fgn_dag_prep.py run OUTDIR WORKERS
"""
import json, os, sys, time


def select(e5f, u_r3, u_fd, k, out):
    import glob
    import polars as pl
    fs = [f for f in sorted(glob.glob(f'{e5f}/*_p*.parquet')) if not f.endswith('_universe.parquet')]
    d = pl.concat([pl.read_parquet(f, columns=['_group', 'mid', 'cohort', 'cand_key', 'baseline']) for f in fs],
                  how='vertical_relaxed').filter(pl.col('cohort').is_in(['R3TRAIN', 'R3DEV', 'FRESHDEV']))
    d = d.sort(['_group', 'baseline', 'cand_key'], descending=[False, True, False], maintain_order=True) \
         .unique(subset=['_group', 'cand_key'], keep='first', maintain_order=True) \
         .with_columns(pl.col('baseline').rank('ordinal', descending=True).over('_group').alias('r')).filter(pl.col('r') <= k)
    sm = pl.concat([pl.read_parquet(f, columns=['mid', 'cand_key', 'cand_smiles']) for f in (u_r3, u_fd)]).unique()
    c = d.join(sm, on=['mid', 'cand_key'], how='left').select('cohort', '_group', 'mid', 'cand_key', 'cand_smiles', 'r')
    os.makedirs(out, exist_ok=True); c.write_parquet(f'{out}/cands_top{k}.parquet')
    smis = sorted(set(c['cand_smiles'].drop_nulls().to_list()))
    open(f'{out}/smiles_top{k}.txt', 'w').write('\n'.join(smis) + '\n')
    print(json.dumps({'k': k, 'rows': c.height, 'smiles_missing': int(c['cand_smiles'].null_count()),
                      'unique_smiles': len(smis), 'by_cohort': {r['cohort']: r['n'] for r in c.group_by('cohort').agg(pl.col('cand_smiles').n_unique().alias('n')).to_dicts()}}))


DAG_DP = None


def _one(a):
    i, smi = a
    import fragnnet.utils.data_utils as du
    import fragnnet.utils.frag_utils as fu
    t0 = time.process_time()
    try:
        mol = du.mol_from_smiles(smi)
        if mol is None or isinstance(mol, float):
            return i, None, 'mol', time.process_time() - t0
        _, dd = fu.timed_get_dags(mol, i, 3, True, 4, 30, False, False, 3, False, 2, False, 0)
        if len(dd) == 0:
            return i, None, 'dag', time.process_time() - t0
        fu.dump_dag_pickle(fu.get_dag_output_path(dag_dp=DAG_DP, mol_id=i, compress_dags=True, compress_format='bz2'), dd)
        return i, [int(dd['dag'].num_nodes), int(dd['dag'].num_edges)], None, time.process_time() - t0
    except Exception as e:  # noqa: BLE001 - recorded per molecule, the run continues
        return i, None, f'{type(e).__name__}: {str(e)[:120]}', time.process_time() - t0


def run(out, w):
    global DAG_DP
    import multiprocessing as mp
    import fragnnet.utils.frag_utils as fu
    k = [f for f in os.listdir(out) if f.startswith('smiles_top')][0]
    smis = [s for s in open(f'{out}/{k}').read().split('\n') if s]
    DAG_DP = f'{out}/dags'; os.makedirs(DAG_DP, exist_ok=True)
    meta = json.load(open(f'{out}/meta_info.json')) if os.path.exists(f'{out}/meta_info.json') else {}
    fail = json.load(open(f'{out}/failures.json')) if os.path.exists(f'{out}/failures.json') else {}
    fp = lambda i: fu.get_dag_output_path(dag_dp=DAG_DP, mol_id=i, compress_dags=True, compress_format='bz2')
    # files written after the last meta flush (a stop can leave one truncated): reload; keep if readable, else redo
    import bz2, pickle
    fixed = redo = 0
    for i in range(len(smis)):
        if str(i) in meta or str(i) in fail or not os.path.exists(fp(i)):
            continue
        try:
            with bz2.open(fp(i), 'rb') as f:
                dd = pickle.load(f)
            meta[str(i)] = [int(dd['dag'].num_nodes), int(dd['dag'].num_edges)]; fixed += 1
        except Exception:  # noqa: BLE001 - truncated or unreadable: delete and recompute
            os.remove(fp(i)); redo += 1
    todo = [(i, s) for i, s in enumerate(smis) if str(i) not in fail and not os.path.exists(fp(i))]
    print(json.dumps({'resume_meta_recovered': fixed, 'resume_redo_unreadable': redo}), flush=True)
    print(json.dumps({'start': time.strftime('%FT%TZ', time.gmtime()), 'smiles': len(smis), 'todo': len(todo), 'workers': w}), flush=True)
    T0 = time.monotonic(); cpu = 0.; n = 0

    def flush():
        json.dump(meta, open(f'{out}/meta_info.json.tmp', 'w')); os.replace(f'{out}/meta_info.json.tmp', f'{out}/meta_info.json')
        json.dump(fail, open(f'{out}/failures.json.tmp', 'w')); os.replace(f'{out}/failures.json.tmp', f'{out}/failures.json')

    with mp.get_context('fork').Pool(w, maxtasksperchild=500) as p:
        for i, m, err, c in p.imap_unordered(_one, todo, chunksize=2):
            n += 1; cpu += c
            if m is None:
                fail[str(i)] = err
            else:
                meta[str(i)] = m
            if n % 2000 == 0:
                flush(); el = time.monotonic() - T0
                print(json.dumps({'done': n, 'of': len(todo), 's': round(el), 'mol_per_s': round(n / el, 2), 'cpu_s_mean': round(cpu / n, 3), 'fail': len(fail)}), flush=True)
    flush(); el = time.monotonic() - T0
    print(json.dumps({'end': time.strftime('%FT%TZ', time.gmtime()), 'done': n, 's': round(el), 'ok': len(meta), 'fail': len(fail),
                      'cpu_s_mean': round(cpu / max(n, 1), 3)}), flush=True)


if __name__ == '__main__':
    if sys.argv[1] == 'select':
        select(sys.argv[2], sys.argv[3], sys.argv[4], int(sys.argv[5]), sys.argv[6])
    else:
        sys.path.insert(0, '/media/knight2/claude-data/knight1/casmi26_fgn/fragnnet/src')
        run(sys.argv[2], int(sys.argv[3]))
