#!/usr/bin/env python3
"""Deterministic exclusion of provably-wrong candidates: multi-component SMILES (G01 'multicomponent'), and as a separate
arm also net-charged candidates. Evidence that they are never the truth comes from training labels alone
(0 of 234,412 TRAIN+DEV identities are multi-component; exclusion_g27.json) and from the R3 truth rows (0 of 3,341).

Measured: change in MRR@25 when these rows are removed from every pool, base order = rank_e5.
  strict lock   : rank 1 stays even if it is an excluded row; removals only act on ranks 2..
  provable lock : an excluded rank-1 row is removed too (it is provably wrong), the next row moves up.
Population as in PREREG_CAT27_V2: views with fold 0-4; primary = truth in pool, class 2/3; also class 1 and all.
Bootstrap over identity key, 2000 draws, seed 20261210. No pandas.
"""
import json, sys
from pathlib import Path
import numpy as np
import polars as pl
from rdkit import Chem, RDLogger
RDLogger.DisableLog('rdApp.*')

B = Path('/media/knight2/claude-data/knight1')
FRAMES = {'r3dev': B / 'finalist_replay_20261209/inputs', 'r3train': B / 'five_mart_20261210/frame_r3train'}
OUT = B / 'cat27_v2_20261210/out/g01_gain.json'


def charged(s):
    m = Chem.MolFromSmiles(s)
    return m is not None and sum(a.GetFormalCharge() for a in m.GetAtoms()) != 0


def boot(keys, delta, n=2000, seed=20261210):
    u, inv = np.unique(keys, return_inverse=True)
    s = np.bincount(inv, weights=delta, minlength=len(u)); c = np.bincount(inv, minlength=len(u)).astype(float)
    rng = np.random.default_rng(seed); est = []
    for _ in range(n):
        w = np.bincount(rng.integers(0, len(u), len(u)), minlength=len(u)).astype(float)
        est.append((w * s).sum() / (w * c).sum())
    return [round(float(np.quantile(est, .025)), 4), round(float(np.quantile(est, .975)), 4)]


def mrr(r):
    return np.where(r <= 25, 1.0 / r, 0.0)


def main():
    res = {}
    for tag, fr in FRAMES.items():
        dump = pl.read_parquet(fr / 'e5_dump.parquet', columns=['molecule_id', 'cand_key', 'cand_smiles'])
        lab = pl.read_parquet(fr / 'labels.parquet', columns=['molecule_id', 'cand_key', 'label', 'rank_e5'])
        views = pl.read_parquet(fr / 'views.parquet', columns=['_group', 'key', 'cls', 'fold', 'truth_in_pool'])
        w = dump.join(lab, on=['molecule_id', 'cand_key'])
        uniq = w.select('cand_smiles').unique()
        uniq = uniq.with_columns(pl.col('cand_smiles').str.contains(r'\.').alias('multi'),
                                 pl.col('cand_smiles').map_elements(charged, return_dtype=pl.Boolean).alias('charged'))
        w = w.join(uniq, on='cand_smiles', how='left')
        truth = w.filter(pl.col('label') == 1).group_by('molecule_id').agg(pl.col('rank_e5').min().alias('r0'))
        out = {}
        for arm, flag in (('multi', pl.col('multi')), ('multi_or_charged', pl.col('multi') | pl.col('charged'))):
            x = w.join(truth, on='molecule_id').with_columns(flag.alias('ex'))
            agg = x.group_by('molecule_id').agg(
                pl.col('r0').first(),
                ((pl.col('rank_e5') < pl.col('r0')) & pl.col('ex')).sum().alias('n_ex_above'),
                ((pl.col('rank_e5') < pl.col('r0')) & (pl.col('rank_e5') >= 2) & pl.col('ex')).sum().alias('n_ex_above_2plus'),
                ((pl.col('rank_e5') == 1) & pl.col('ex')).any().alias('top1_ex'),
                ((pl.col('rank_e5') <= 25) & pl.col('ex')).sum().alias('n_ex_top25'))
            v = views.join(agg, left_on='_group', right_on='molecule_id', how='left').filter(pl.col('fold').is_not_null())
            r0 = v['r0'].fill_null(10 ** 9).to_numpy().astype(float)
            na = v['n_ex_above'].fill_null(0).to_numpy(); na2 = v['n_ex_above_2plus'].fill_null(0).to_numpy()
            strict = np.where(r0 == 1, 1, np.maximum(2, r0 - na2))
            prov = np.maximum(1, r0 - na)
            base = mrr(r0); ds = mrr(strict) - base; dp = mrr(prov) - base
            keys = v['key'].to_numpy(); cls = v['cls'].to_numpy(); tip = v['truth_in_pool'].fill_null(False).to_numpy()
            rows = {}
            for name, mask in (('primary_cls23_in_pool', tip & np.isin(cls, ['class2', 'class3'])), ('cls1_in_pool', tip & (cls == 'class1')),
                               ('cls2_in_pool', tip & (cls == 'class2')), ('cls3_in_pool', tip & (cls == 'class3')), ('all_in_pool', tip), ('all_views', np.ones_like(tip))):
                if mask.sum() == 0:
                    continue
                rows[name] = {'views': int(mask.sum()), 'keys': int(len(np.unique(keys[mask]))), 'base_mrr25': round(float(base[mask].mean()), 4),
                              'delta_strict_lock': round(float(ds[mask].mean()), 4), 'ci_strict': boot(keys[mask], ds[mask]),
                              'delta_provable_lock': round(float(dp[mask].mean()), 4), 'ci_provable': boot(keys[mask], dp[mask]),
                              'views_improved': int((dp[mask] > 0).sum()), 'views_worse': int((dp[mask] < 0).sum()),
                              'top1_is_excluded': int(v['top1_ex'].fill_null(False).to_numpy()[mask].sum()),
                              'mean_excluded_in_top25': round(float(v['n_ex_top25'].fill_null(0).to_numpy()[mask].mean()), 2)}
            out[arm] = rows
        res[tag] = out
    OUT.write_text(json.dumps(res, indent=1))
    for tag in res:
        for arm in res[tag]:
            for k, r in res[tag][arm].items():
                print(tag, arm, k, r)


if __name__ == '__main__':
    main()
