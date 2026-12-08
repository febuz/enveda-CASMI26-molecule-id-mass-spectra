"""Replay of one finalist notebook (Stages 6-11) on the frozen fold-safe R3DEV frame (Claude, 9 December 2026).

node2, CPU; no pandas (the notebook's own import guard is installed). What is executed:
* the notebook is read by exact SHA-256; CFG is parsed from its Stage 0 cell; the Stage 3 cell runs verbatim (it writes
  the embedded modules and creates the SharedCandidateMatrix);
* Stage 4 (neighbour network) runs verbatim on dev_test.parquet;
* Stage 5: the retrieval call (casmi_final.main) is NOT run. The lines after it run verbatim on e5_dump.parquet from
  prepare_inputs.py, restricted to the views that have a fold-safe L2_tims score;
* Stages 6, 7, 8, 9, 10 run verbatim; Stage 8b (the L2_tims model call) is replaced by the fold-safe score file of
  score_l2.py, which Stage 9 picks up from the working directory exactly as it picks up the notebook's own file;
* Stage 11: the finalize call runs verbatim. Its top-25 is the replayed submission row.
The label is joined only after that. A second implementation of the final ordering gives the rank of every candidate
(also beyond 25); it must reproduce the notebook's top-25 for every view, else the run stops.
Usage: python3 replay.py --notebook NB --expect-sha SHA --inputs DIR --l2 SCORES.parquet --out DIR
"""
import argparse, ast, contextlib, hashlib, io, json, shutil, sys, time
from collections import defaultdict
from pathlib import Path

import numpy as np
import polars as pl

MARKS = {'stage4': 'CTX.build_neighbor_network(', 'stage5': 'casmi_final.main()', 'stage6': 'CTX.apply_codex_r01_r05_resolution_aware_mass(',
         'stage7': 'sip.featurize_smiles_array', 'stage8': 'SKIPPED_WEIGHT_ZERO_V39BA_LESSON', 'stage8b': '_l2_stage_src = ',
         'stage9': 'CTX.apply_dual_neural_and_extlib_hook(', 'stage10': 'CTX.apply_cross_library_inverse_peel_consensus(', 'stage11': 'CTX.finalize_cascade_and_late_dedup('}
KEEP = ['molecule_id', 'cand_key', 'canonical_isomeric_smiles', 'expansion', 'source_route', 'mass_error_ppm', 'mass_error_ppm_bruker_corr', 'dmax', 'emax',
        'fp_mlp', 'v2_int12w', 'analog', 'library', 'coconut', 'pop_e1', '_e5', 'baseline', 'l2tims_score']


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def order_group(reps, gate, tail):
    """The notebook's level-2 ordering (finalize_cascade_and_late_dedup), continued beyond slot 25.
    reps: (rrf, ev, leader, cand_key, smiles, row) per connectivity group, in first-seen order."""
    leader_best = max(reps, key=lambda x: x[2]); ev_best = max(reps, key=lambda x: x[1])
    swapped = ev_best[3] != leader_best[3] and float(ev_best[1] - leader_best[1]) >= gate
    chosen = ev_best[3] if swapped else leader_best[3]
    reps = sorted(reps, key=lambda x: (-x[0], -x[1]))
    top = [next(r for r in reps if r[3] == chosen)]
    for rep in reps:
        if rep[3] == chosen:
            continue
        if tail and len(top) >= 14:
            break
        top.append(rep)
        if len(top) == 25:
            break
    if tail and len(top) < 25:
        used = {r[3] for r in top}; prefixes = {r[3][:8] for r in top}; rem = [r for r in reps if r[3] not in used]
        for rep in rem:
            if rep[3][:8] not in prefixes:
                used.add(rep[3]); prefixes.add(rep[3][:8]); top.append(rep)
                if len(top) == 25:
                    break
        if len(top) < 25:
            for rep in rem:
                if rep[3] not in used:
                    used.add(rep[3]); top.append(rep)
                    if len(top) == 25:
                        break
    used = {r[3] for r in top}
    return top + [r for r in reps if r[3] not in used], swapped


def metrics(ranks):
    r = np.array([x if x is not None else 10 ** 9 for x in ranks], dtype=np.float64)
    return {'n': len(r), 'mrr25': float(np.where(r <= 25, 1.0 / r, 0.0).mean()) if len(r) else None, 'top1': float((r == 1).mean()) if len(r) else None,
            'top25': float((r <= 25).mean()) if len(r) else None}


def paired(new, old, seed=20261209, n_boot=10000):
    rr = lambda ranks: np.array([1.0 / x if x is not None and x <= 25 else 0.0 for x in ranks])
    d = rr(new) - rr(old)
    if not len(d):
        return None
    rng = np.random.default_rng(seed); boot = d[rng.integers(0, len(d), (n_boot, len(d)))].mean(1)
    a, b = np.array([x if x is not None else 10 ** 9 for x in new]), np.array([x if x is not None else 10 ** 9 for x in old])
    return {'delta_mrr25': float(d.mean()), 'ci95': [float(np.quantile(boot, .025)), float(np.quantile(boot, .975))],
            'better': int((a < b).sum()), 'worse': int((a > b).sum()), 'equal': int((a == b).sum()),
            'top1_gained': int(((a == 1) & (b != 1)).sum()), 'top1_lost': int(((a != 1) & (b == 1)).sum())}


def main():
    ap = argparse.ArgumentParser()
    for name in ('notebook', 'inputs', 'l2', 'out'):
        ap.add_argument('--' + name, type=Path, required=True)
    ap.add_argument('--expect-sha', required=True)
    a = ap.parse_args(); t0 = time.monotonic()
    assert sha(a.notebook) == a.expect_sha, 'notebook SHA-256 differs'
    cells = [''.join(c['source']) if isinstance(c['source'], list) else c['source'] for c in json.loads(a.notebook.read_text())['cells'] if c['cell_type'] == 'code']
    cell = {'cfg': cells[0], 'modules': next(c for c in cells if c.lstrip().startswith('_BASE_MODULES = {'))}
    assert 'CFG = {' in cell['cfg']
    for name, mark in MARKS.items():   # the modules cell embeds library sources that repeat these names, so it is left out
        hits = [c for c in cells if mark in c and c is not cell['modules'] and c is not cell['cfg']]
        assert len(hits) == 1, (name, len(hits))
        cell[name] = hits[0]
    cfg = next(ast.literal_eval(n.value) for n in ast.parse(cell['cfg']).body if isinstance(n, ast.Assign) and getattr(n.targets[0], 'id', '') == 'CFG')
    if a.out.exists():
        shutil.rmtree(a.out)
    project, work, inp = a.out / 'project', a.out / 'working', a.out / 'input'
    for p in (project, work, inp):
        p.mkdir(parents=True)
    sys.path[:0] = [str(work), str(project)]
    scores = pl.read_parquet(a.l2); gids = scores['molecule_id'].unique().to_list()
    dump = pl.read_parquet(a.inputs / 'e5_dump.parquet').filter(pl.col('molecule_id').is_in(gids))
    assert dump['molecule_id'].n_unique() == len(gids)
    dump.write_parquet(work / 'e5_dump.parquet')
    test = pl.read_parquet(a.inputs / 'dev_test.parquet').filter(pl.col('molecule_id').is_in(gids)); test.write_parquet(work / 'dev_test.parquet')
    scores.select('molecule_id', 'cand_key', 'l2tims_score').write_parquet(work / 'l2tims_score.parquet')

    ns = {'__name__': '__finalist_replay__'}
    exec('from pathlib import Path\nimport hashlib, json, os, subprocess, sys, time', ns)
    ns.update(CFG=cfg, PROJECT=project, PINNED=project / 'pinned', INPUT=inp, WORK=work, TEST=work / 'dev_test.parquet', IS_RERUN=False,
              FULL_LIMIT=0, T_GLOBAL_START=time.monotonic(), _t5=time.monotonic())
    log_lines = []

    def run(name, source):
        buffer = io.StringIO(); start = time.monotonic()
        with contextlib.redirect_stdout(buffer):
            exec(compile(source, f'<{name}>', 'exec'), ns)
        for line in buffer.getvalue().splitlines():
            log_lines.append(line); print(line[:600], flush=True)
        print(json.dumps({'replay_stage': name, 'seconds': round(time.monotonic() - start, 1)}), flush=True)

    run('stage3_modules', cell['modules'])
    run('stage4', cell['stage4'])
    tail5 = cell['stage5'][cell['stage5'].index('CTX.bind_candidates('):]
    run('stage5_bind', tail5)
    ctx, smr = ns['CTX'], ns['smr']
    dump_columns = list(ctx.candidates.columns)
    for name in ('stage6', 'stage7', 'stage8'):
        run(name, cell[name])
    run('stage9', cell['stage9'])
    ids = ctx.candidates['molecule_id'].to_list(); pos = 0   # the Stage 9 join must keep the rows grouped as bound
    for mid, size in zip(ctx.mol_ids_u, ctx.gsizes):
        assert ids[pos] == mid and ids[pos + int(size) - 1] == mid, 'row order changed after the scorer join'
        pos += int(size)
    run('stage10', cell['stage10'])
    tree = ast.parse(cell['stage11']); stop = next(i for i, n in enumerate(tree.body) if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Tuple))
    run('stage11_finalize', '\n'.join(ast.get_source_segment(cell['stage11'], n) for n in tree.body[:stop + 1]))
    by_mid, fin = ns['_by_mid'], ns['_fin']

    # second implementation of the final ordering: rank of every candidate; must reproduce the notebook's top-25
    df = ctx.candidates; n = df.height; weights = cfg['evidence_weights']
    total = np.zeros(n)
    for col, w in weights.items():
        if col in df.columns and w != 0.0:
            total += float(w) * np.nan_to_num(df[col].to_numpy().astype(np.float64), nan=0.0)
    total_z = smr.znorm_group(total, ctx.gsizes); leader = smr.znorm_group(df['e5_unbiased'].to_numpy().astype(np.float64), ctx.gsizes)
    keys = df['cand_key'].to_list(); smiles = df['canonical_isomeric_smiles'].to_list()
    final_rank = np.zeros(n, dtype=np.int32); rrf_all = np.zeros(n); swaps = {}; mismatch = []; pos = 0
    for mid, size in zip(ctx.mol_ids_u, ctx.gsizes):
        size = int(size); l_sl, e_sl = leader[pos:pos + size], total_z[pos:pos + size]
        r_l = np.argsort(np.argsort(-l_sl, kind='mergesort')) + 1; r_e = np.argsort(np.argsort(-e_sl, kind='mergesort')) + 1
        rrf = (1.0 / (3.0 + r_l)) + (0.75 / (3.0 + r_e)); rrf_all[pos:pos + size] = rrf
        groups = defaultdict(list)
        for i in range(size):
            ck, smi = str(keys[pos + i] or ''), str(smiles[pos + i] or '')
            if ck and smi:
                groups[ck].append((float(rrf[i]), float(e_sl[i]), float(l_sl[i]), i, smi))
        reps = []
        for ck, members in groups.items():
            members.sort(key=lambda x: (-x[0], -x[1])); best = members[0]; reps.append((best[0], best[1], best[2], ck, best[4], best[3]))
        order, swapped = order_group(reps, float(cfg['rank1_swap_margin_gate']), bool(cfg['tail_diversity_slots_15_25']))
        swaps[mid] = swapped
        if [r[3] for r in order[:25]] != [k for _, k in by_mid[mid]]:
            mismatch.append(mid)
        for place, rep in enumerate(order, 1):
            final_rank[pos + rep[5]] = place
        pos += size
    assert not mismatch, f'final ordering differs from the notebook for {len(mismatch)} views: {mismatch[:5]}'

    evidence = [c for c in ctx.evidence_columns if c in df.columns]
    activity = {}
    for col in evidence:
        v = np.nan_to_num(df[col].to_numpy().astype(np.float64)); pos = 0; active = 0
        for size in ctx.gsizes:
            active += int(np.ptp(v[pos:pos + int(size)]) > 1e-12); pos += int(size)
        activity[col] = {'weight': float(weights.get(col, 0.0)), 'views_with_variation': active, 'nonzero_row_fraction': round(float(np.count_nonzero(v)) / max(n, 1), 6)}
    scored = df.select([c for c in KEEP if c in df.columns] + evidence).with_columns(
        pl.Series('total_ev_z', total_z), pl.Series('leader_z', leader), pl.Series('rrf', rrf_all), pl.Series('final_rank', final_rank))
    labels = pl.read_parquet(a.inputs / 'labels.parquet')
    scored = scored.join(labels, on=['molecule_id', 'cand_key'], how='left', maintain_order='left')   # label enters here, after the ranking
    scored.write_parquet(a.out / 'scored.parquet', compression='zstd')
    views = pl.read_parquet(a.inputs / 'views.parquet').filter(pl.col('_group').is_in(gids))
    truth = scored.filter(pl.col('label') == 1).select(pl.col('molecule_id').alias('_group'), pl.col('final_rank').alias('truth_rank_final'))
    top1 = scored.filter(pl.col('final_rank') == 1).select(pl.col('molecule_id').alias('_group'), pl.col('cand_key').alias('top1_final'))
    ranks = (views.join(truth, on='_group', how='left').join(top1, on='_group', how='left')
             .with_columns(pl.col('_group').replace_strict(swaps, return_dtype=pl.Boolean).alias('rank1_swapped')))
    ranks.write_parquet(a.out / 'ranks.parquet')
    summary = {}
    for label, part in [('all', ranks)] + [(c, ranks.filter(pl.col('cls') == c)) for c in ('class1', 'class2', 'class3')] + \
            [('timsTOF identities', ranks.filter(pl.col('t_identity'))), ('other identities', ranks.filter(~pl.col('t_identity')))]:
        final, e0, e5, mass = (part[c].to_list() for c in ('truth_rank_final', 'truth_rank_e0', 'truth_rank_e5', 'truth_rank_mass'))
        summary[label] = {'pool_recall': float(part['truth_in_pool'].mean()) if part.height else None, 'mass': metrics(mass), 'e5': metrics(e5), 'e0': metrics(e0),
                          'finalist': metrics(final), 'finalist_vs_e0': paired(final, e0), 'finalist_vs_e5': paired(final, e5),
                          'rank1_swaps': int(part['rank1_swapped'].sum() or 0)}
    receipt = {'candidate': cfg['candidate'], 'policy_profile': cfg['policy_profile'], 'notebook_sha256': a.expect_sha, 'views': len(gids), 'candidates': n,
               'evidence_weights': weights, 'tail_diversity_slots_15_25': cfg['tail_diversity_slots_15_25'], 'rank1_swap_margin_gate': cfg['rank1_swap_margin_gate'],
               'dump_columns_bound': dump_columns, 'channel_activity': activity, 'finalize': fin, 'diagnostics': ctx.diagnostics, 'funnel_counts': ctx.funnel_counts,
               'summary': summary, 'final_order_parity_views': len(gids), 'l2_score_sha256': sha(a.l2),
               'inputs_sha256': {x: sha(a.inputs / x) for x in ('e5_dump.parquet', 'dev_test.parquet', 'labels.parquet', 'views.parquet')},
               'outputs_sha256': {x: sha(a.out / x) for x in ('scored.parquet', 'ranks.parquet')}, 'polars': pl.__version__,
               'pandas_imported': 'pandas' in sys.modules, 'seconds': round(time.monotonic() - t0, 1)}
    (a.out / 'replay_receipt.json').write_text(json.dumps(receipt, indent=1, default=str) + '\n')
    (a.out / 'notebook_stage_log.txt').write_text('\n'.join(log_lines) + '\n')
    for p in (project, work, inp):
        shutil.rmtree(p)
    print(json.dumps({'stage': 'done', 'candidate': cfg['candidate'], 'views': len(gids), 'summary_all': summary['all'], 'seconds': receipt['seconds']}, default=str), flush=True)


if __name__ == '__main__':
    main()
