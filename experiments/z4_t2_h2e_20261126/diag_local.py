"""Z4 diagnostics on the per-candidate table that dump_t2_diag.py wrote on Kaggle (zcode, 26-11; AUDIT "Z4").

Reads out/z4_diag_rows.parquet (kernel develuse/casmi26-t2-diag) and writes a summary of where T2 helps and where it
hurts, plus a local screening of candidate filters. The screening re-ranks the kept rows with the scores of the T2 arm,
so the within-group z-scores are not recomputed: it is an approximation for design only, not a confirmatory result.
No pandas. Usage: python diag_local.py <z4_diag_rows.parquet> <summary.json>
"""
from pathlib import Path
import json, sys
assert 'pandas' not in sys.modules
import polars as pl

W = {'class1': .25, 'class2': .20, 'class3': .55}
RANKERS = {'h2e': ('r_h2e', 'r0_h2e'), 'prod': ('r_prod', 'r0_prod')}


def main(src, dst):
    D = pl.read_parquet(src).with_row_index('_i')
    t2 = pl.col('t2').fill_null('') != ''
    rr = lambda r: pl.when(r <= 25).then(1./r).otherwise(0.)
    gids = D.select('gid', 'key', 'cls').unique()
    truth = D.filter(pl.col('label'))
    rep = {'rows': D.height, 'gids': gids.height, 'identities': gids['key'].n_unique(), 'rankers': {}}
    arms = {}
    for name, (rt, r0) in RANKERS.items():
        x = gids.join(truth.select('gid', 'truth_src', pl.col(rt), pl.col(r0)), on='gid', how='left')
        x = x.with_columns(rr(pl.col(rt)).fill_null(0.).alias('a'), rr(pl.col(r0)).fill_null(0.).alias('b')).with_columns((pl.col('a')-pl.col('b')).alias('d'))
        k = x.group_by('key', 'cls').agg(pl.col('a').mean(), pl.col('b').mean())
        m = {c: (float(k.filter(pl.col('cls') == c)['a'].mean()), float(k.filter(pl.col('cls') == c)['b'].mean())) for c in W}
        # the arm that keeps everything, re-ranked with its own scores, must reproduce the analysis job exactly
        full = D.select('gid', 'cand_key', 'label', pl.col({'r_h2e': 'h2e', 'r_prod': 'prod'}[rt]).alias('_s')).sort(['gid', '_s', 'cand_key'], descending=[False, True, False]).with_columns(pl.int_range(1, pl.len()+1).over('gid').alias('r'))   # same tie-breaking as the dump
        kf = gids.join(full.filter(pl.col('label')).select('gid', 'r'), on='gid', how='left').with_columns(rr(pl.col('r')).fill_null(0.).alias('a')).group_by('key', 'cls').agg(pl.col('a').mean())
        rep['rankers'][name] = {'mrr_noT2': {c: m[c][1] for c in W}, 'mrr_T2': {c: m[c][0] for c in W}, 'd_class': {c: m[c][0]-m[c][1] for c in W},
                                'd_lb': sum(W[c]*(m[c][0]-m[c][1]) for c in W), 'rerank_check_ok': all(abs(float(kf.filter(pl.col('cls') == c)['a'].mean())-m[c][0]) < 1e-9 for c in W),
                                'gids_worse': {c: int(x.filter(pl.col('cls') == c, pl.col('d') < 0).height) for c in W},
                                'gids_better': {c: int(x.filter(pl.col('cls') == c, pl.col('d') > 0).height) for c in W},
                                'sum_rr_worse': {c: round(float(x.filter(pl.col('cls') == c, pl.col('d') < 0)['d'].sum()), 4) for c in W},
                                'sum_rr_better': {c: round(float(x.filter(pl.col('cls') == c, pl.col('d') > 0)['d'].sum()), 4) for c in W}}
        # yardstick (owner handoff #423): candidate recall before ranking, per class, then what ranking makes of it
        def yard(rank, present):
            out = {}
            for c in W:
                s = x.filter(pl.col('cls') == c); p = s.filter(present)
                routes = {r['truth_src'] or 'catalogue': r['n'] for r in p.group_by('truth_src').len().rename({'len': 'n'}).to_dicts()}
                out[c] = {'queries': s.height, 'truth_present_before_ranking': p.height, 'candidate_recall': round(p.height/s.height, 4), 'routes': routes,
                          'top25': int(p.filter(pl.col(rank) <= 25).height), 'top1': int(p.filter(pl.col(rank) == 1).height),
                          'mrr': round(m[c][0 if rank == rt else 1], 4), 'mrr_given_present': round(float(p.select(rr(pl.col(rank)).alias('r'))['r'].mean()), 4) if p.height else None,
                          'median_rank_given_present': float(p[rank].median()) if p.height else None}
            return out
        rep['rankers'][name]['yardstick'] = {'T2': yard(rt, pl.col(rt).is_not_null()), 'noT2': yard(r0, pl.col(r0).is_not_null())}
    # what T2 delivers: labelled rows per class and arm
    rep['truth_rows'] = {'by_class_and_arm': [{'class': r['cls'], 'in_T2_arm': bool(r['in_t2']), 'in_noT2_arm': bool(r['in_no']), 'gids': r['n']} for r in
                                               gids.join(truth.select('gid', pl.col('r_h2e').is_not_null().alias('in_t2'), pl.col('r0_h2e').is_not_null().alias('in_no')), on='gid', how='left')
                                               .group_by('cls', 'in_t2', 'in_no').len().rename({'len': 'n'}).sort('cls', 'in_t2', 'in_no').to_dicts()],
                         't2_delivered_novel_truths': {'n': int(truth.filter(pl.col('cls') == 'class3', pl.col('truth_src') == 't2').height),
                                                       'top25_h2e': int(truth.filter(pl.col('cls') == 'class3', pl.col('truth_src') == 't2', pl.col('r_h2e') <= 25).height),
                                                       'top25_prod': int(truth.filter(pl.col('cls') == 'class3', pl.col('truth_src') == 't2', pl.col('r_prod') <= 25).height),
                                                       'median_rank_h2e': float(truth.filter(pl.col('cls') == 'class3', pl.col('truth_src') == 't2')['r_h2e'].median()),
                                                       'with_exact_mass_analog': int(truth.filter(pl.col('cls') == 'class3', pl.col('truth_src') == 't2', pl.col('parent_is_cand')).height)},
                         'labelled_rows_are_t2_rows': int(truth.filter(t2).height),
                         'extra_truths_in_class1_class2': 0}
    # T2 rows above a present truth, by class
    above = D.join(truth.select('gid', pl.col('r_h2e').alias('tr')), on='gid').filter(t2, pl.col('r_h2e') < pl.col('tr'))
    rep['t2_rows_above_a_present_truth'] = [{'class': r['cls'], 'gids': r['gids'], 'rows': r['n'], 'from_exact_mass_analog': r['pc'], 'from_other_mass_analog': r['n']-r['pc']}
                                            for r in above.group_by('cls').agg(pl.len().alias('n'), pl.col('gid').n_unique().alias('gids'), pl.col('parent_is_cand').sum().alias('pc')).sort('cls').to_dicts()]
    rep['t2_rows'] = [{'class': r['cls'], 'rows': r['n'], 'per_query_median': r['med'], 'from_exact_mass_analog': round(r['pc'], 3), 'in_top25_h2e': round(r['t25'], 3)}
                      for r in D.filter(t2).group_by('cls').agg(pl.len().alias('n'), pl.col('gid').n_unique().alias('g'), pl.col('parent_is_cand').mean().alias('pc'), (pl.col('r_h2e') <= 25).mean().alias('t25'))
                      .with_columns((pl.col('n')/pl.col('g')).alias('med')).sort('cls').to_dicts()]
    worst = gids.join(truth.select('gid', 'key', pl.col('r_h2e'), pl.col('r0_h2e')), on='gid', how='left').filter(pl.col('cls') == 'class2')
    worst = worst.with_columns(rr(pl.col('r_h2e')).fill_null(0.).alias('a'), rr(pl.col('r0_h2e')).fill_null(0.).alias('b'))
    worst = worst.join(D.filter(t2).group_by('gid').agg(pl.len().alias('t2_rows')), on='gid', how='left').with_columns((pl.col('a')-pl.col('b')).alias('d'))
    worst = worst.join(D.join(truth.select('gid', pl.col('r_h2e').alias('tr')), on='gid').filter(t2, pl.col('r_h2e') < pl.col('tr')).group_by('gid').agg(pl.len().alias('above')), on='gid', how='left')
    rep['class2_losing_queries'] = worst.filter(pl.col('d') < 0).select('key', 'r0_h2e', 'r_h2e', pl.col('d').round(4), 't2_rows', pl.col('above').fill_null(0).cast(pl.Int64)).sort('d').to_dicts()
    # screening of filters: approximate re-ranking with the scores of the T2 arm, against the exact noT2 arm
    exact_no = {c: rep['rankers']['h2e']['mrr_noT2'][c] for c in W}

    def screen(keep):
        x = D.filter(keep).select('gid', 'cand_key', 'label', pl.col('h2e').alias('_s')).sort(['gid', '_s', 'cand_key'], descending=[False, True, False]).with_columns(pl.int_range(1, pl.len()+1).over('gid').alias('r'))
        k = gids.join(x.filter(pl.col('label')).select('gid', 'r'), on='gid', how='left').with_columns(rr(pl.col('r')).fill_null(0.).alias('a')).group_by('key', 'cls').agg(pl.col('a').mean())
        d = {c: float(k.filter(pl.col('cls') == c)['a'].mean())-exact_no[c] for c in W}
        return {'d_lb': round(sum(W[c]*d[c] for c in W), 4), **{'d_'+c: round(d[c], 4) for c in W}}
    rep['screening_approximate'] = {'note': 're-ranked with the T2-arm scores; z-scores not recomputed; design aid, not a result',
                                    'T2 as built': screen(pl.lit(True)),
                                    'T2 without products of an exact-mass analog': screen(~(t2 & pl.col('parent_is_cand'))),
                                    'T2 without products of an exact-mass analog or of an analog with pop_e1 > 11 (threshold fitted on the losing queries; not adopted)': screen(~(t2 & (pl.col('parent_is_cand') | (pl.col('pop_e1') > 11.))))}
    Path(dst).write_text(json.dumps(rep, indent=1))
    print(json.dumps(rep['screening_approximate'], indent=1)); print(rep['truth_rows']['t2_delivered_novel_truths'], rep['t2_rows_above_a_present_truth'])
    for name in RANKERS:
        for arm in ('noT2', 'T2'):
            for c, v in rep['rankers'][name]['yardstick'][arm].items():
                print('%-5s %-5s %-7s queries %3d | present %3d (recall %.3f, routes %s) | top25 %3d top1 %3d | MRR %.4f, given present %s, median rank %s' % (
                    name, arm, c, v['queries'], v['truth_present_before_ranking'], v['candidate_recall'], v['routes'], v['top25'], v['top1'], v['mrr'], v['mrr_given_present'], v['median_rank_given_present']))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
