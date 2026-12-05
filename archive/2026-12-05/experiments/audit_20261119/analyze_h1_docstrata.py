"""H1 documentation strata (zcode, 23-11, proposal Z3 in docs/MODEL_EN_VOORSTEL_ZCODE_RICHTING_040_2026-11-23.md).
Same panels, arms and corrected novel truth as analyze_h1.py. The novel truths are split by how they were delivered
and, for the PubChem route, by quartile of their own documentation (truth_pc_pop). Per stratum and arm: how many
truths are among the candidates (recall) and where they end (MRR, and MRR given presence). Question answered:
does the PubChem route lose its truths in retrieval or in ranking, and does that depend on documentation?
Exploratory on reused panels; no decision, no promotion. No pandas.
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
    if 'pc_rank2' in t.columns and int(t['pc_rank2'].max() or 0) > 0:
        for k in KP:
            arms[f'PCP{k}'] = t.filter((~pl.col('pubchem') | pl.col('pc_rank2').is_between(1, k)) & ~(nt & (pl.col('truth_src') == 'pubchem') & ~pl.col('truth_pc_rank2').is_between(1, k)))
    R = None
    for name, x in arms.items():
        f = rr_frame(x, feats, models).rename({'rr': name}); R = f if R is None else R.join(f, on=['key', 'cls'], how='full', coalesce=True)
    R = R.fill_null(0.).filter(pl.col('cls') == 'class3')   # the novel class only
    nov = t.filter(nt).group_by('key').agg(pl.col('truth_src').first(), pl.col('truth_pc_pop').first(), pl.col('truth_pc_rank').first())
    S = R.join(nov, on='key', how='left')
    pc = S.filter(pl.col('truth_src') == 'pubchem')
    cuts = pc['truth_pc_pop'].quantile(0.25), pc['truth_pc_pop'].quantile(0.50), pc['truth_pc_pop'].quantile(0.75)
    S = S.with_columns(pl.when(pl.col('truth_src').is_null()).then(pl.lit('1_not_delivered'))
                        .when(pl.col('truth_src') != 'pubchem').then(pl.lit('2_broad_expansion'))
                        .when(pl.col('truth_pc_pop') <= cuts[0]).then(pl.lit('3_pubchem_Q1_lowest_pop'))
                        .when(pl.col('truth_pc_pop') <= cuts[1]).then(pl.lit('4_pubchem_Q2'))
                        .when(pl.col('truth_pc_pop') <= cuts[2]).then(pl.lit('5_pubchem_Q3'))
                        .otherwise(pl.lit('6_pubchem_Q4_highest_pop')).alias('stratum'))
    names = [n for n in arms]
    rep = {'population': 'H1 panels NP DEV clean, corrected novel truth, class 3 only', 'pubchem_pop_quartile_cuts': [float(c) for c in cuts],
           'pop_definition_note': 'truth_pc_pop = own documentation prior of the truth in the own PubChem layer', 'strata': {}}
    for s in sorted(S['stratum'].unique().to_list()):
        x = S.filter(pl.col('stratum') == s); row = {'n': x.height, 'truth_pc_pop_median': float(x['truth_pc_pop'].drop_nulls().median()) if x['truth_pc_pop'].drop_nulls().len() else None,
                                                       'truth_pc_rank_median': float(x['truth_pc_rank'].drop_nulls().median()) if x['truth_pc_rank'].drop_nulls().len() else None, 'arms': {}}
        for n in names:
            v = x[n].to_numpy(); found = v[v > 0]
            row['arms'][n] = {'recall': float((v > 0).mean()) if len(v) else 0., 'mrr': float(v.mean()) if len(v) else 0.,
                              'mrr_given_present': float(found.mean()) if len(found) else 0., 'top1': float((v == 1).mean()) if len(v) else 0.}
        rep['strata'][s] = row
    tot = {n: {'recall': float((S[n] > 0).mean()), 'mrr': float(S[n].mean())} for n in names}
    rep.update(class3_overall=tot, seconds=round(time.monotonic()-t0))
    (a.out/'h1_docstrata.json').write_text(json.dumps(rep, indent=1, default=float)); print(json.dumps(rep, default=float), flush=True)


if __name__ == '__main__':
    main()
