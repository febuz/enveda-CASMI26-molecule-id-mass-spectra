"""CAT27 v2 step 1: how much can category information move the truth up? No fit. PREREG_CAT27_V2.md section 2.
Claude, 10-12-2026. Polars + numpy only (no pandas).

Usage: headroom.py --frame DIR --cats PARQUET --tag r3dev --out DIR
  DIR holds e5_dump.parquet, labels.parquet and views.parquet from prepare_inputs.py (finalist_replay layout).
Outputs <out>/headroom_<tag>.json and <out>/headroom_<tag>_views.parquet (one row per view)."""
import argparse, hashlib, json, time
from pathlib import Path
import numpy as np
import polars as pl

WINDOW = 100          # the 5mart tail composition reorders only the production top-100
SEED, NBOOT = 20261210, 2000


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def mrr25(r):
    r = np.asarray(r, dtype=float)
    return np.where(r <= 25, 1.0 / r, 0.0)


def boot(values, keys, seed=SEED, n=NBOOT):
    """Mean over views with a 95% interval from resampling identities (keys), not views."""
    values = np.asarray(values, dtype=float)
    if values.size == 0:
        return {'mean': None, 'lo': None, 'hi': None, 'n_views': 0, 'n_keys': 0}
    uk, inv = np.unique(np.asarray(keys), return_inverse=True)
    s = np.bincount(inv, weights=values, minlength=uk.size); c = np.bincount(inv, minlength=uk.size).astype(float)
    rng = np.random.default_rng(seed); idx = rng.integers(0, uk.size, size=(n, uk.size))
    means = s[idx].sum(1) / c[idx].sum(1)
    lo, hi = np.quantile(means, [0.025, 0.975])
    return {'mean': float(values.mean()), 'lo': float(lo), 'hi': float(hi), 'n_views': int(values.size), 'n_keys': int(uk.size)}


def per_view(df, rcol):
    """Truth rank under rcol and the counts the oracle needs."""
    truth = (df.filter(pl.col('label') == 1).sort(rcol)
               .group_by('molecule_id').agg(pl.col(rcol).first().alias('r0'), pl.col('cat27_id').first().alias('tcat'),
                                            pl.len().alias('n_truth_rows')))
    d = df.join(truth, on='molecule_id', how='inner')
    above = pl.col(rcol) < pl.col('r0'); same = pl.col('cat27_id') == pl.col('tcat')
    return d.group_by('molecule_id').agg(
        pl.col('r0').first(), pl.col('tcat').first(), pl.col('n_truth_rows').first(),
        above.sum().alias('n_above'), (above & same).sum().alias('n_above_same'),
        (above & same & (pl.col(rcol) >= 2)).sum().alias('n_above_same_2plus'),
        pl.col('cat27_id').filter(pl.col(rcol) == 1).first().alias('top1_cat'),
        pl.col('cat27_id').filter(pl.col(rcol) <= 25).n_unique().alias('n_cats_top25'),
        same.cast(pl.Float64).filter(pl.col(rcol) <= 25).mean().alias('share_top25_same_cat'),
        pl.len().alias('pool_n'))


def oracle_ranks(v):
    r0 = v['r0'].to_numpy().astype(float); ns = v['n_above_same'].to_numpy(); ns2 = v['n_above_same_2plus'].to_numpy()
    full = 1 + ns
    win = np.where(r0 <= WINDOW, 1 + ns, r0)
    locked = np.where(r0 == 1, 1, np.where(r0 <= WINDOW, 2 + ns2, r0))
    return r0, full, win, locked


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--frame', type=Path, required=True); ap.add_argument('--cats', type=Path, required=True)
    ap.add_argument('--tag', required=True); ap.add_argument('--out', type=Path, required=True)
    a = ap.parse_args(); a.out.mkdir(parents=True, exist_ok=True); t0 = time.time()

    dump = pl.read_parquet(a.frame / 'e5_dump.parquet', columns=['molecule_id', 'cand_key', 'cand_smiles', '_e5', 'prod'])
    lab = pl.read_parquet(a.frame / 'labels.parquet', columns=['molecule_id', 'cand_key', 'label', 'rank_e5'])
    assert dump.height == lab.height and (dump['molecule_id'] == lab['molecule_id']).all() and (dump['cand_key'] == lab['cand_key']).all(), 'dump/labels rows not aligned'
    df = dump.with_columns(lab['label'], lab['rank_e5'])
    cats = pl.read_parquet(a.cats, columns=['smiles', 'cat27_id']).unique('smiles')
    df = df.join(cats, left_on='cand_smiles', right_on='smiles', how='left')
    assert df['cat27_id'].null_count() == 0, f"{df['cat27_id'].null_count()} candidates without a category"
    assert int(df['cat27_id'].min()) >= 0, 'unparsable candidate'
    df = df.with_columns(pl.col('_e5').fill_nan(None).fill_null(-1e30), pl.col('prod').fill_nan(None).fill_null(-1e30))
    df = df.with_columns(pl.col('_e5').rank('ordinal', descending=True).over('molecule_id').alias('r_e5'),
                         pl.col('prod').rank('ordinal', descending=True).over('molecule_id').alias('r_prod'))
    rank_agree = float((df['r_e5'] == df['rank_e5']).mean())

    views = pl.read_parquet(a.frame / 'views.parquet', columns=['_group', 'key', 'cls', 'fold', 'truth_in_pool'])
    out = {'tag': a.tag, 'frame': str(a.frame), 'prereg': 'PREREG_CAT27_V2.md (commit 8bd1d2a7)', 'window': WINDOW,
           'inputs_sha256': {f: sha(a.frame / f) for f in ('e5_dump.parquet', 'labels.parquet', 'views.parquet')} | {'cats': sha(a.cats)},
           'rank_e5_recomputed_agreement': rank_agree, 'candidates': df.height}

    # pool-level category baselines (need no truth beyond its category)
    pc = (df.group_by('molecule_id', 'cat27_id').agg(pl.len().alias('n'), (1.0 / pl.col('r_e5')).sum().alias('mass'))
            .sort(['molecule_id', 'n', 'cat27_id'], descending=[False, True, False]))
    pool_major = pc.group_by('molecule_id').agg(pl.col('cat27_id').first().alias('pool_major_cat'))
    pool_mass = (pc.sort(['molecule_id', 'mass', 'cat27_id'], descending=[False, True, False])
                   .group_by('molecule_id').agg(pl.col('cat27_id').first().alias('pool_mass_cat')))

    ve, vp = per_view(df, 'r_e5'), per_view(df, 'r_prod').select('molecule_id', pl.col('r0').alias('r0_prod'),
                                                                     pl.col('n_above').alias('n_above_prod'), pl.col('n_above_same').alias('n_above_same_prod'),
                                                                     pl.col('n_above_same_2plus').alias('n_above_same_2plus_prod'), pl.col('top1_cat').alias('top1_cat_prod'))
    v = (views.join(ve, left_on='_group', right_on='molecule_id', how='inner').join(vp, left_on='_group', right_on='molecule_id', how='left')
              .join(pool_major, left_on='_group', right_on='molecule_id', how='left').join(pool_mass, left_on='_group', right_on='molecule_id', how='left'))
    out['views_total'] = views.height; out['views_truth_in_pool_label'] = v.height
    try:
        out['truth_in_pool_flag_sum'] = int(v.select(pl.col('truth_in_pool').cast(pl.Int64).sum()).item())
    except Exception as e:
        out['truth_in_pool_flag_sum'] = f'unreadable: {e}'
    out['views_multi_truth_rows'] = int((v['n_truth_rows'] > 1).sum())
    v.write_parquet(a.out / f'headroom_{a.tag}_views.parquet')

    res = {}
    for pop_name, pop in (('primary_fold0to4', v.filter(pl.col('fold').is_not_null())), ('fold_none', v.filter(pl.col('fold').is_null()))):
        res[pop_name] = {}
        for cname, sub in (('all', pop), ('class1', pop.filter(pl.col('cls') == 'class1')), ('class2', pop.filter(pl.col('cls') == 'class2')),
                           ('class3', pop.filter(pl.col('cls') == 'class3')), ('class23', pop.filter(pl.col('cls').is_in(['class2', 'class3'])))):
            if sub.height == 0:
                continue
            k = sub['key'].to_numpy(); r = {}
            for rk, cols in (('e5', ('r0', 'n_above', 'n_above_same', 'n_above_same_2plus', 'top1_cat')),
                             ('prod', ('r0_prod', 'n_above_prod', 'n_above_same_prod', 'n_above_same_2plus_prod', 'top1_cat_prod'))):
                s = sub.select([pl.col(c).alias(n) for c, n in zip(cols, ('r0', 'n_above', 'n_above_same', 'n_above_same_2plus', 'top1_cat'))]).drop_nulls('r0')
                kk = sub.filter(pl.col(cols[0]).is_not_null())['key'].to_numpy()
                base, full, win, locked = oracle_ranks(s)
                m0 = mrr25(base)
                na = s['n_above'].to_numpy().astype(float); nd = na - s['n_above_same'].to_numpy()
                band = {}
                for lo_r, hi_r in ((2, 25), (26, 100), (101, 10**9)):
                    msk = (base >= lo_r) & (base <= hi_r)
                    band[f'r{lo_r}-{hi_r if hi_r < 10**9 else "inf"}'] = {'views': int(msk.sum()),
                        'pooled_cross_share': float(nd[msk].sum() / na[msk].sum()) if na[msk].sum() > 0 else None}
                r[rk] = {
                    'base_top1': boot(base == 1, kk), 'base_mrr25': boot(m0, kk),
                    'H_a_cross_share_pooled': float(nd.sum() / na.sum()) if na.sum() > 0 else None,
                    'H_a_cross_share_mean_view': boot((nd / np.maximum(na, 1))[na > 0], kk[na > 0]), 'H_a_by_truth_rank': band,
                    'H_b_oracle_full_mrr25': boot(mrr25(full), kk), 'H_b_oracle_full_top1': boot(full == 1, kk),
                    'H_b_oracle_win100_mrr25': boot(mrr25(win), kk), 'H_b_oracle_locked_mrr25': boot(mrr25(locked), kk),
                    'H_b_delta_full_mrr25': boot(mrr25(full) - m0, kk), 'H_b_delta_win100_mrr25': boot(mrr25(win) - m0, kk),
                    'H_b_delta_locked_mrr25': boot(mrr25(locked) - m0, kk),
                    'H_c_top1_category_accuracy': boot((s['top1_cat'] == sub.filter(pl.col(cols[0]).is_not_null())['tcat']).to_numpy(), kk),
                }
            tc = sub['tcat'].to_numpy()
            r['H_c_pool_majority_accuracy'] = boot(sub['pool_major_cat'].to_numpy() == tc, k)
            r['H_c_pool_mass_accuracy'] = boot(sub['pool_mass_cat'].to_numpy() == tc, k)
            r['mean_categories_in_top25'] = float(sub['n_cats_top25'].mean()); r['mean_share_top25_same_cat'] = float(sub['share_top25_same_cat'].mean())
            r['truth_category_counts'] = dict(sorted(((str(c), int(n)) for c, n in zip(*np.unique(tc, return_counts=True))), key=lambda x: -x[1])[:8])
            res[pop_name][cname] = r
    out['results'] = res; out['seconds'] = round(time.time() - t0, 1)
    (a.out / f'headroom_{a.tag}.json').write_text(json.dumps(out, indent=1))
    p = res['primary_fold0to4']
    for cname in ('class1', 'class2', 'class3', 'class23'):
        if cname in p:
            e = p[cname]['e5']
            print(f"{a.tag} {cname}: views {e['base_mrr25']['n_views']} base MRR25 {e['base_mrr25']['mean']:.4f} top1 {e['base_top1']['mean']:.3f} | cross-share {e['H_a_cross_share_pooled']} | "
                  f"oracle dMRR full {e['H_b_delta_full_mrr25']['mean']:+.4f} win100 {e['H_b_delta_win100_mrr25']['mean']:+.4f} "
                  f"locked {e['H_b_delta_locked_mrr25']['mean']:+.4f} [{e['H_b_delta_locked_mrr25']['lo']:+.4f},{e['H_b_delta_locked_mrr25']['hi']:+.4f}] | "
                  f"cat acc e5top1 {e['H_c_top1_category_accuracy']['mean']:.3f} pool-major {p[cname]['H_c_pool_majority_accuracy']['mean']:.3f} pool-mass {p[cname]['H_c_pool_mass_accuracy']['mean']:.3f}")
    print('rank_e5 agreement', rank_agree, 'seconds', out['seconds'])


if __name__ == '__main__':
    main()
