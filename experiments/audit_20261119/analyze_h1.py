"""H1 analysis (pre-registered 23-11, plan step 4): own PubChem channel on T9-type NP DEV panels (corrected novel truth).
Arms: E1 (no PubChem rows; novel truth only if broad/T2 regenerated it) vs E1+PC@K for K in {150, 300, 500} (PubChem rows with
pc_rank <= K; novel truth reachable via PubChem only if its pc_rank <= K). Corrected treatment: novel truth coconut 0 and
pop = its own PubChem documentation if it came via PubChem, else pop(parent) - 1. K chosen on one half, applied to the other.
Attribution: Claude (Opus 5.5), 23-11. No pandas.
"""
from pathlib import Path
import argparse, hashlib, json, time, importlib.util
assert importlib.util.find_spec('pandas') is None
import numpy as np
import polars as pl
import lightgbm as lgb
from analyze_v3 import with_gid
from analyze_v4 import load
from analyze_t9 import add_fp_gaps
from analyze_t2u import rr_frame, W

KS = [150, 300, 500]
KP = [150, 300]


def main():
    p = argparse.ArgumentParser()
    for n in ['rankers', 'pop', 'popfull', 'out']:
        p.add_argument('--'+n, type=Path, required=True)
    p.add_argument('--panels', type=Path, action='append', required=True)
    a = p.parse_args(); a.out.mkdir(parents=True, exist_ok=True); t0 = time.monotonic()
    rdir = next(q.parent for q in a.rankers.rglob('features.json') if q.parent.name == 'Rplusfp')
    feats = json.loads((rdir/'features.json').read_text()); models = [lgb.Booster(model_file=str(m)) for m in sorted(rdir.glob('classmixed_ranker_seed*.txt'))]
    pop = pl.read_csv(a.pop, columns=['inchikey14', 'pop'], schema_overrides={'inchikey14': pl.String, 'pop': pl.Float64}).drop_nulls().group_by('inchikey14').agg(pl.col('pop').max())
    ppop = dict(pl.read_parquet(a.popfull, columns=['std_ik14', 'pop']).group_by('std_ik14').agg(pl.col('pop').max()).iter_rows())
    t = with_gid(pl.concat([load(d, ['DEV']) for d in a.panels], how='vertical_relaxed')).filter(pl.col('cond') == 'clean')
    t = add_fp_gaps(t).join(pop, left_on='cand_key', right_on='inchikey14', how='left', maintain_order='left').with_columns(pl.col('pop').fill_null(0.))
    t = t.with_columns(pl.col('parent_key').replace_strict(ppop, default=0., return_dtype=pl.Float64).alias('parent_pop'),
                       pl.col('truth_parent_key').replace_strict(ppop, default=0., return_dtype=pl.Float64).alias('truth_parent_pop'))
    nt = (pl.col('catv') == 'novel') & pl.col('label')
    t = t.with_columns(pl.when(nt).then(0.).otherwise(pl.col('coconut')).alias('coconut'),
                       pl.when(nt & (pl.col('truth_src') == 'pubchem')).then(pl.col('truth_pc_pop'))
                         .when(nt).then(pl.col('truth_parent_pop')-1.)
                         .when(pl.col('pubchem')).then(pl.col('pc_pop'))
                         .when(pl.col('expansion')).then(pl.col('parent_pop')-1.).otherwise(pl.col('pop')).alias('pop_e1'))
    arms = {'E1': t.filter(~pl.col('pubchem') & ~(nt & (pl.col('truth_src') == 'pubchem')))}
    for k in KS:
        arms[f'PC{k}'] = t.filter((~pl.col('pubchem') | (pl.col('pc_rank') <= k)) & ~(nt & (pl.col('truth_src') == 'pubchem') & (pl.col('truth_pc_rank') > k)))
    if 'pc_rank2' in t.columns and int(t['pc_rank2'].max() or 0) > 0:   # amendment 23-11 (before any H1 result): documentation-aware prefilter z(fp)+.3 pop
        for k in KP:
            arms[f'PCP{k}'] = t.filter((~pl.col('pubchem') | pl.col('pc_rank2').is_between(1, k)) & ~(nt & (pl.col('truth_src') == 'pubchem') & ~pl.col('truth_pc_rank2').is_between(1, k)))
    ARMS = [n for n in arms if n != 'E1']
    R = None
    for name, x in arms.items():
        f = rr_frame(x, feats, models).rename({'rr': name}); R = f if R is None else R.join(f, on=['key', 'cls'], how='full', coalesce=True)
    R = R.fill_null(0.).with_columns(pl.col('key').map_elements(lambda k: int(hashlib.sha256(k.encode()).hexdigest(), 16) % 2, return_dtype=pl.Int64).alias('half'))
    dlb = lambda df, c: sum(W[k]*(df.filter(pl.col('cls') == k)[c].mean() - df.filter(pl.col('cls') == k)['E1'].mean()) for k in W if df.filter(pl.col('cls') == k).height)
    parts, chosen = [], {}
    for h in (0, 1):
        best = max(ARMS, key=lambda n: dlb(R.filter(pl.col('half') == h), n)); chosen[f'half{h}'] = best
        parts.append(R.filter(pl.col('half') == 1-h).with_columns(pl.col(best).alias('cf')))
    C = pl.concat(parts); rng = np.random.default_rng(20261123)
    byc = {k: C.filter(pl.col('cls') == k).select((pl.col('cf')-pl.col('E1')).alias('d'))['d'].to_numpy() for k in W}
    boots = [sum(W[k]*rng.choice(byc[k], len(byc[k])).mean() for k in W if len(byc[k])) for _ in range(2000)]
    dcls = {k: float(byc[k].mean()) if len(byc[k]) else 0. for k in W}; d_cf = sum(W[k]*dcls[k] for k in W)
    nov = t.filter(nt).group_by('key').agg(pl.col('truth_src').first(), pl.col('truth_pc_rank').first(), *( [pl.col('truth_pc_rank2').first()] if 'truth_pc_rank2' in t.columns else []))
    rep = {'population': 'H1 panels NP DEV clean, corrected novel truth', 'novel_truth_src': dict(nov.group_by('truth_src').len().iter_rows()),
           'novel_truth_pc_rank_le': {k: int((nov['truth_pc_rank'].is_between(1, k)).sum()) for k in KS},
           'novel_truth_pc_rank2_le': ({k: int((nov['truth_pc_rank2'].is_between(1, k)).sum()) for k in KP} if 'truth_pc_rank2' in nov.columns else None),
           'dlb_vs_E1': {name: float(dlb(R, name)) for name in arms if name != 'E1'}, 'class_mrr': {name: {k: float(R.filter(pl.col('cls') == k)[name].mean() or 0) for k in W} for name in arms},
           'chosen_K': chosen, 'crossfit': {'d_lb': d_cf, 'd_class': dcls, 'boot_lo90': float(np.quantile(boots, .10))},
           'adopt': bool(d_cf >= .011 and np.quantile(boots, .10) > 0 and dcls['class1'] >= -.01 and dcls['class2'] >= -.01),
           'lb_calibration_note': 'LB V12-V10 = +0.007 at K=150 with the 30k pop cap; dlb PC150 should be of that order', 'seconds': round(time.monotonic()-t0)}
    (a.out/'h1_analysis.json').write_text(json.dumps(rep, indent=1, default=float)); print(json.dumps(rep, default=float), flush=True)


if __name__ == '__main__':
    main()
