"""Z4 diagnostics (zcode, 26-11, AUDIT "Z4"): per-candidate scores and ranks with and without T2 on the T2u DEV panels.
Purpose: localise the class-2 loss of T2 (which T2 rows outrank which truths, from which analog). Same data path, panels,
engine, rankers and arms as analyze_t2_h2e.py; this script only writes the per-row table instead of the class means.
No pandas. Attribution: zcode (GLM 5.4), 26-11.
"""
from pathlib import Path
import argparse, json, sys, time, importlib.util
assert importlib.util.find_spec('pandas') is None
import numpy as np
import polars as pl
import lightgbm as lgb


def main():
    ap = argparse.ArgumentParser()
    for n in ('rankers', 'h2e', 'engine', 'pop', 'popfull', 'out'):
        ap.add_argument('--'+n, type=Path, required=True)
    ap.add_argument('--panels', type=Path, action='append', required=True)
    a = ap.parse_args(); a.out.mkdir(parents=True, exist_ok=True); t0 = time.monotonic()
    log = lambda **k: print(json.dumps({'t': round(time.monotonic()-t0), **k}, default=float), flush=True)
    from analyze_v3 import with_gid
    from analyze_v4 import load
    import analyze_h2b as B
    from corrected_panels import fix_rk
    engine = lgb.Booster(model_file=str(a.engine))
    pop = pl.read_csv(a.pop, columns=['inchikey14', 'pop'], schema_overrides={'inchikey14': pl.String, 'pop': pl.Float64}).drop_nulls().group_by('inchikey14').agg(pl.col('pop').max())
    ppop = dict(pl.read_parquet(a.popfull, columns=['std_ik14', 'pop']).group_by('std_ik14').agg(pl.col('pop').max()).iter_rows())

    def bundle(d):
        return json.loads((d/'features.json').read_text()), [lgb.Booster(model_file=str(m)) for m in sorted(d.glob('classmixed_ranker_seed*.txt'))]
    rdir = next(q.parent for q in a.rankers.rglob('features.json') if q.parent.name == 'Rplusfp'); base_feats, prod = bundle(rdir)
    h2e = {n: bundle(next(q.parent for q in a.h2e.rglob('features.json') if q.parent.name == n)) for n in ('E_bal', 'E_spec')}
    raw = with_gid(pl.concat([load(d, ['DEV']) for d in a.panels], how='vertical_relaxed')).filter(pl.col('cond') == 'clean')
    df = B.prep_panel(fix_rk(raw, engine), pop, ppop, mode='t2u')
    t2row = pl.col('t2').fill_null('').cast(pl.String) != ''
    novel = (pl.col('catv') == 'novel') & pl.col('label')
    noT2 = df.filter(~t2row & ~(novel & (pl.col('truth_src') == 't2')))

    def pr(d, feats, ms):
        return np.mean([m.predict(d.select(feats).to_numpy().astype(np.float32), num_threads=4) for m in ms], 0)
    z = lambda c: (pl.col(c)-pl.col(c).mean().over('gid'))/(pl.col(c).std(ddof=0).over('gid')+1e-9)

    def score(d):
        d = d.with_row_index('_row').with_columns(pl.Series('sP', pr(d, base_feats, prod)), pl.Series('sB', pr(d, *h2e['E_bal'])), pl.Series('sS', pr(d, *h2e['E_spec'])))
        p = .15*pl.col('pop_e1')
        d = d.with_columns((.40*z('sP')+.30*z('sB')+.30*z('sS')+p).alias('h2e'), (z('sP')+p).alias('prod'))
        for c in ('h2e', 'prod'):   # same ordering as hx00b_rk_leak.rr_of
            r = (d.select('_row', 'gid', 'cand_key', pl.col(c).alias('_s')).sort(['gid', '_s', 'cand_key'], descending=[False, True, False])
                 .with_columns(pl.int_range(1, pl.len()+1).over('gid').alias('_r')).select('_row', pl.col('_r').alias('r_'+c)))
            d = d.join(r, on='_row', how='left')
        return d

    keep = ['gid', 'mid', 'key', 'cls', 'catv', 'cand_key', 'label', 't2', 'expansion', 'parent_key', 'coconut', 'truth_src', 'exp_truth', 'truth_in_cands', 'pop_e1', 'parent_pop', 'mass_error_ppm']
    keep += [c for c in ('dmax', 'dmargin', 'n_hit05', 'fp_mlp', 'v2_precision', 'rep_support_mean', 'fusion', 'rk', 'analog', 'library', 'n_cand') if c in df.columns]   # row features, for screening gates
    D, D0 = score(df), score(noT2)
    # is the analog of a T2 row itself an exact-mass candidate of the query (then its products are isomers of that candidate)?
    base = df.filter(~t2row).select('gid', 'cand_key').unique().with_columns(pl.lit(True).alias('parent_is_cand'))
    D = D.join(base, left_on=['gid', 'parent_key'], right_on=['gid', 'cand_key'], how='left').with_columns(pl.col('parent_is_cand').fill_null(False))
    D = D.with_columns((pl.col('parent_key') == pl.col('key')).alias('parent_is_truth'))
    D0r = D0.group_by('gid', 'cand_key').agg(pl.col('r_h2e').min().alias('r0_h2e'), pl.col('r_prod').min().alias('r0_prod'))
    D = D.join(D0r, on=['gid', 'cand_key'], how='left')
    n, n0 = df.group_by('gid').len().rename({'len': 'n_rows'}), noT2.group_by('gid').len().rename({'len': 'n_rows_noT2'})
    D = D.join(n, on='gid', how='left').join(n0, on='gid', how='left').select(keep+['sP', 'sB', 'sS', 'h2e', 'prod', 'r_h2e', 'r_prod', 'r0_h2e', 'r0_prod', 'n_rows', 'n_rows_noT2', 'parent_is_cand', 'parent_is_truth'])
    D.write_parquet(a.out/'z4_diag_rows.parquet')
    log(stage='done', rows=D.height, gids=D['gid'].n_unique(), seconds=round(time.monotonic()-t0), pandas_imported='pandas' in sys.modules)


if __name__ == '__main__':
    sys.exit(main())
