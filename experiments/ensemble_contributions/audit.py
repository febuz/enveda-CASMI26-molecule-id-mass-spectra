"""Factorial V5 score replay on the archived NP DEV panels."""
import itertools
import json
import time
from pathlib import Path

import numpy as np
import polars as pl

start = time.monotonic()
root = Path('/kaggle/input')
out = Path('/kaggle/working')
cols = ['key','cls','cond','cand_key','label','analog','fusion','dmax','rk']
panels = (pl.scan_parquet(sorted(root.rglob('panels/*.parquet')))
          .filter((pl.col('subset') == 'NP') & (pl.col('split') == 'DEV'))
          .select(cols).collect())
prior = (pl.read_csv(next(root.rglob('pool_popularity.csv')), columns=['inchikey14','pop'])
         .group_by('inchikey14').agg(pl.col('pop').max()))
panels = panels.join(prior, left_on='cand_key', right_on='inchikey14', how='left', maintain_order='left')
metrics = ['mrr','top1','recall25']
players = ['ranker_in_fusion','direct_match','pubchem_prior']

def rank_score(values):
    order = np.argsort(-values, kind='stable')
    result = np.empty(len(values))
    result[order] = 1 / (11 + np.arange(len(values)))
    return result

rows = []
for (key, cls, cond), frame in panels.partition_by(['key','cls','cond'], as_dict=True, maintain_order=True).items():
    assert frame['cand_key'].n_unique() == frame.height
    truth = frame['label'].to_numpy()
    assert truth.sum() <= 1
    direct = frame['dmax'].to_numpy()
    boost = 10 * (direct >= .7) * (1 + direct)
    popularity = .15 * frame['pop'].fill_null(0).to_numpy()
    analog = rank_score(frame['analog'].to_numpy())
    for mask in range(9):
        raw = (rank_score(frame['rk'].to_numpy()) if mask == 8 else
               frame['fusion'].to_numpy().astype(float) if mask & 1 else analog)
        score = (raw - raw.mean()) / (raw.std() + 1e-9)
        if mask & 4 or mask == 8:
            score = score + popularity
        if mask & 2 or mask == 8:
            score = score + boost
        assert np.isfinite(score).all()
        hit = np.flatnonzero(truth[np.argsort(-score,kind='stable')[:25]])
        rank = int(hit[0])+1 if len(hit) else 0
        rows.append((key, cls, cond, mask, 1/rank if rank else 0., int(rank==1), int(rank>0)))
data = pl.DataFrame(rows, schema=['key','cls','cond','mask',*metrics], orient='row')
assert data['key'].n_unique() == 300 and data.height == 1500*9
data.write_parquet(out/'ensemble_per_identity.parquet')
subgroups = data.group_by('cls','cond','mask').agg(pl.len().alias('n'), pl.col(metrics).mean()).sort('cls','cond','mask')
means = data.group_by('key','mask').agg(pl.col(metrics).mean()).sort('mask','key')
scores = means.select(metrics).to_numpy().reshape(9,300,3)
indices = np.random.default_rng(41).integers(0,300,(4000,300))
def describe(values):
    ci = np.quantile(values[indices].mean(axis=1), [.025,.975],axis=0)
    return {name:dict(mean=float(values[:,i].mean()),ci=ci[:,i].tolist()) for i,name in enumerate(metrics)}
phi = np.zeros((3,300,3))
for order in itertools.permutations(range(3)):
    mask = 0
    for i in order:
        combined = mask | (1 << i)
        phi[i] += (scores[combined] - scores[mask])/6
        mask = combined
assert np.allclose(phi.sum(axis=0),scores[7]-scores[0])
result = dict(n=300, scores={str(i):describe(s) for i,s in enumerate(scores)}, strata=subgroups.to_dicts(),
              shapley={p:describe(phi[i]) for i,p in enumerate(players)},
              leave_one_out={p:describe(scores[7]-scores[7^(1<<i)]) for i,p in enumerate(players)},
              analog_in_fusion=describe(scores[7]-scores[8]),fingerprint_rmse=None,
              seconds=time.monotonic()-start)
(out/'ensemble_audit.json').write_text(json.dumps(result,indent=2))
