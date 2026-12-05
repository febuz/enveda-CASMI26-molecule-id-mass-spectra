"""H1 incumbent comparison (pre-registered 23-11 by zcode, AUDIT "Z1", bus #196; written before any H1 output was read).
Every H1 arm against the incumbent PC150 (= the official V12 configuration: own PubChem channel, FP-only prefilter, top 150),
on the same H1 panels and the same corrected novel truth as analyze_h1.py. Paired per identity and class, W 0.25/0.20/0.55,
identity bootstrap 2000x (seed 20261123). E1 against PC150 is reported as the calibration of the whole channel.
Reading rule (fixed in AUDIT "Z1"): tier A improvement if dLB >= +0.011 and lo90 > 0; tier B banked alternative if 0 < dLB and lo90 > 0;
tier C (lo90 <= 0, or class 1/2 below -0.01): no submission. Attribution: zcode (GLM 5.4), 23-11. No pandas.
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
BASE = 'PC150'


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
    if 'pc_rank2' in t.columns and int(t['pc_rank2'].max() or 0) > 0:
        for k in KP:
            arms[f'PCP{k}'] = t.filter((~pl.col('pubchem') | pl.col('pc_rank2').is_between(1, k)) & ~(nt & (pl.col('truth_src') == 'pubchem') & ~pl.col('truth_pc_rank2').is_between(1, k)))
    assert BASE in arms, 'incumbent arm PC150 missing'
    ARMS = [n for n in arms if n != BASE]
    R = None
    for name, x in arms.items():
        f = rr_frame(x, feats, models).rename({'rr': name}); R = f if R is None else R.join(f, on=['key', 'cls'], how='full', coalesce=True)
    R = R.fill_null(0.)
    rng = np.random.default_rng(20261123)
    rep = {'population': 'H1 panels NP DEV clean, corrected novel truth', 'baseline': BASE, 'baseline_note': 'PC150 = official V12 configuration', 'arms': {}}
    for name in ARMS:
        byc = {k: R.filter(pl.col('cls') == k).select((pl.col(name)-pl.col(BASE)).alias('d'))['d'].to_numpy() for k in W}
        boots = [sum(W[k]*rng.choice(byc[k], len(byc[k])).mean() for k in W if len(byc[k])) for _ in range(2000)]
        dcls = {k: float(byc[k].mean()) if len(byc[k]) else 0. for k in W}; d = sum(W[k]*dcls[k] for k in W); lo = float(np.quantile(boots, .10))
        classes_ok = bool(dcls['class1'] >= -.01 and dcls['class2'] >= -.01)
        tier = 'C_no_submission' if not (lo > 0 and classes_ok) else 'A_improvement' if d >= .011 else 'B_banked_alternative'
        rep['arms'][name] = {'d_lb': d, 'd_class': dcls, 'boot_lo90': lo, 'boot_hi90': float(np.quantile(boots, .90)), 'n': {k: int(len(byc[k])) for k in W},
                             'classes_ok': classes_ok, 'tier': tier, 'mrr': {k: float(R.filter(pl.col('cls') == k)[name].mean() or 0) for k in W}}
    rep.update(seconds=round(time.monotonic()-t0))
    (a.out/'h1_incumbent.json').write_text(json.dumps(rep, indent=1, default=float)); print(json.dumps(rep, default=float), flush=True)


if __name__ == '__main__':
    main()
