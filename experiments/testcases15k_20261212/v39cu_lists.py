#!/usr/bin/env python3
"""Lists of the V39cu notebook on a finished 15000 run, without running the pipeline again. V39cu = V39co with only the last ordering step changed
(all stages up to Stage 10 are identical to the V39cp run), so the notebook's OWN function finalize_cascade_and_late_dedup, with the settings read
from the V39cu notebook itself, on the saved Stage 10 table gives exactly what a full run would write. Claude 0440f7, 12-12-2026.

  v39cu_lists.py RUN [NPROC]    writes <run>/shard_XX/work/molecule_detail_v39cu.jsonl (molecule_id, smiles, keys), same format as the notebook.
Reads no labels. Control 1: the V39co settings give back pre_compose_lists.jsonl for every molecule. Control 2: equal to stage11_sim.py lists, where those exist."""
import ast
import concurrent.futures as cf
import hashlib
import importlib.util
import json
import multiprocessing as mp
import os
import re
import sys
from pathlib import Path

import polars as pl

N = Path('/media/knight2/claude-data/knight1/testcases15k_20261212')
RUNS = Path('/dev/shm/testcases15k/runs')
NB = {'V39co': N.parent / 'zoo_20261211/base_v39co/v39co-riskon-nol2-k1500.ipynb', 'V39cu': N / 'kaggle_v39cu/notebook.ipynb'}


def settings(path):
    """(gate, tail, evidence weights) as they stand in the notebook's configuration cell."""
    src = '\n'.join(''.join(c['source']) for c in json.loads(path.read_text())['cells'] if c['cell_type'] == 'code')
    gate = float(re.search(r"'rank1_swap_margin_gate': ([\d.]+)", src).group(1))
    tail = re.search(r"'tail_diversity_slots_15_25': (True|False)", src).group(1) == 'True'
    w = ast.literal_eval(re.search(r"'evidence_weights': (\{.*?\})", src, re.S).group(1))
    return gate, tail, w


def shard(job):
    work, sets = Path(job[0]), job[1]
    f = work / 'shared_matrix_runtime.py'
    spec = importlib.util.spec_from_file_location('shared_matrix_runtime', f)
    dm = importlib.util.module_from_spec(spec)
    sys.modules['shared_matrix_runtime'] = dm
    spec.loader.exec_module(dm)
    C = dm.SharedCandidateMatrix
    c = pl.read_parquet(work / 'ctx_candidates_stage10.parquet').with_columns(pl.col('molecule_id').cast(pl.Utf8))
    order, sizes = list(dict.fromkeys(c['molecule_id'].to_list())), c.group_by('molecule_id', maintain_order=True).len()['len'].to_list()
    out = {}
    for name, (gate, tail, w) in sets.items():
        o = C.__new__(C)
        o.candidates, o.gsizes, o.mol_ids_u = c, sizes, order
        o.funnel_counts, o.stage_timings, o.diagnostics = {}, {}, {}
        out[name], fin = o.finalize_cascade_and_late_dedup(leader_col='e5_unbiased', evidence_weights=w, rank1_swap_margin_gate=gate, tail_diversity_slots_15_25=tail)
    nb = {str(r['molecule_id']): list(r['keys']) for r in map(json.loads, filter(str.strip, (work / 'pre_compose_lists.jsonl').read_text().splitlines()))}
    same = sum([k for _, k in out['V39co'][m]] == nb[m] for m in order)
    sim_p = Path('/dev/shm/testcases15k/z4') / f'{work.parent.name}_e5final.parquet'
    sim = dict(pl.read_parquet(sim_p).iter_rows()) if sim_p.is_file() and 'V39cp_v2_U' in str(work) else {}
    same2 = sum([k for _, k in out['V39cu'][m]] == list(v) for m, v in sim.items())
    tmp = work / '.v39cu.tmp'
    tmp.write_text(''.join(json.dumps({'molecule_id': m, 'smiles': [s for s, _ in out['V39cu'][m]], 'keys': [k for _, k in out['V39cu'][m]]}, ensure_ascii=False) + '\n' for m in order), encoding='utf-8')
    if same == len(order) and same2 == len(sim):
        os.replace(tmp, work / 'molecule_detail_v39cu.jsonl')
    return {'shard': work.parent.name, 'n': len(order), 'v39co_same': same, 'sim': len(sim), 'sim_same': same2, 'swaps': fin['rank1_margin_swaps']}


if __name__ == '__main__':
    run = sys.argv[1]
    sets = {k: settings(p) for k, p in NB.items()}
    print({k: v for k, v in sets.items()})
    todo = [(str(p.parent), sets) for p in sorted((RUNS / run).glob('shard_*/work/runner_receipt.json')) if json.loads(p.read_text()).get('status') == 'ok']
    with cf.ProcessPoolExecutor(int(sys.argv[2]) if len(sys.argv) > 2 else 4, mp_context=mp.get_context('spawn')) as ex:
        R = list(ex.map(shard, todo))
    bad = [r for r in R if r['v39co_same'] != r['n'] or r['sim_same'] != r['sim']]
    res = {'run': run, 'shards': len(R), 'molecules': sum(r['n'] for r in R), 'v39co_lists_equal': sum(r['v39co_same'] for r in R), 'checked_against_sim': sum(r['sim'] for r in R), 'sim_equal': sum(r['sim_same'] for r in R), 'rank1_swaps_v39cu': sum(r['swaps'] for r in R),
           'failed_shards': bad, 'notebook_sha256': {k: hashlib.sha256(p.read_bytes()).hexdigest() for k, p in NB.items()}, 'settings_v39cu': {'gate': sets['V39cu'][0], 'tail': sets['V39cu'][1], 'weights': {k: v for k, v in sets['V39cu'][2].items() if v}}}
    (N / f'receipts/v39cu_lists_{run}.json').write_text(json.dumps(res, indent=1) + '\n')
    print(json.dumps(res, indent=1))
    sys.exit(bool(bad))
