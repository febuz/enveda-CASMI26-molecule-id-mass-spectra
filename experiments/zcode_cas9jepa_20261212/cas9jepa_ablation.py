"""cas9_jepa ablation: does the feature add ranking value over the E5 base? (zcode, 12-12).

Arms and rule are frozen in PREREGISTRATION.md before any read. 5-fold OOF by molecule; LightGBM lambdarank with
fixed hyperparameters; metric MRR@25 on the reranked E5-top-100; paired identity bootstrap vs arm A0.
Tie-break (pre-frozen): equal scores keep the E5 order (rank_e5 ascending).
"""
import json, time
from pathlib import Path

import numpy as np
import polars as pl
import lightgbm as lgb

BASE = Path('/media/knight2/claude-data/knight1/testcases15k_20261212')
RUNS = Path('/media/knight2/claude-data/knight1/testcases15k_20261212/runs/V39cp_v2_U')
OUT = Path('/media/knight2/claude-data/knight1/cas9jepa_20261212')
SHARDS = range(35)
DROP_E5 = {'ci', 'cand_smiles', 'output_smiles', 'rk', 'baseline', 'prod', '_e5'}

import hashlib
def h64(s):
    return int.from_bytes(hashlib.sha256(s.encode()).digest()[:8], 'big')

t0 = time.monotonic()
frames = []
for s in SHARDS:
    fp = OUT / f'cas9feat_{s:02d}.parquet'
    ep = RUNS / f'shard_{s:02d}' / 'work' / 'e5_dump.parquet'
    if not (fp.exists() and ep.exists()):
        print('shard', s, 'onvolledig', flush=True)
        continue
    feat = pl.read_parquet(fp).unique(subset=['molecule_id', 'cand_key'])
    e5 = pl.read_parquet(ep)
    rank_e5 = (e5.sort(['molecule_id', '_e5', 'ci'], descending=[False, True, False])
                 .with_row_index('_r')
                 .with_columns(pl.col('_r').rank('dense').over('molecule_id').alias('rank_e5'))
                 .filter(pl.col('rank_e5') <= 100)
                 .select(['molecule_id', 'cand_key', 'rank_e5']))
    e5s = e5.select([c for c in e5.columns if c not in DROP_E5])
    df_s = rank_e5.join(feat, on=['molecule_id', 'cand_key'], how='inner') \
                  .join(e5s, on=['molecule_id', 'cand_key'], how='inner')
    frames.append(df_s)
df = pl.concat(frames, how='vertical')
ul = pl.read_parquet(BASE / 'U' / 'U_labels.parquet').select(['molecule_id', 'metric_key']).rename({'metric_key': 'label'})
df = df.join(ul, on='molecule_id', how='inner')
# bevroren identiteits-fold (metric_key-niveau) — vervanger van de gewiste z4-folds; identiteitsgescheiden
df = df.with_columns(pl.col('label').map_elements(lambda k: h64(k + 'cas9jepa-fold') % 5, return_dtype=pl.Int64).alias('fold'))
print('rijen:', df.height, 'moleculen:', df['molecule_id'].n_unique(), '|', round(time.monotonic() - t0), 's', flush=True)

FEATS = [c for c in df.columns if c not in ('molecule_id', 'cand_key', 'label', 'fold')]
BASE_FEATS = [c for c in FEATS if not c.startswith('cas9_')]
ARMS = {'A0': [], 'A1': ['cas9_bi'], 'A2': ['cas9_jepa'], 'A3': ['cas9_bi', 'cas9_jepa'],
        'A4': ['cas9_fwd'], 'A5': ['cas9_bi', 'cas9_jepa', 'cas9_fwd']}

mol_ids = df['molecule_id'].to_numpy()
mols = np.unique(mol_ids)
mol_of_row = np.searchsorted(mols, mol_ids)
folds = df['fold'].to_numpy()
y_rel = (df['cand_key'].to_numpy() == df['label'].to_numpy()).astype(np.int32)
rank_e5 = df['rank_e5'].to_numpy().astype(np.int64)
keys = df['cand_key'].to_numpy()
truth_row = {}
for i in np.flatnonzero(keys == df['label'].to_numpy()):
    truth_row[int(mol_of_row[i])] = i
PARAMS = dict(objective='lambdarank', n_estimators=600, learning_rate=0.05, num_leaves=63,
              min_child_samples=40, feature_fraction=0.8, bagging_fraction=0.8, bagging_freq=1, verbose=-1)


def groups_of(rows):
    _, cnt = np.unique(mol_of_row[rows], return_counts=True)
    return cnt.tolist()


def mrr25(sc):
    order = np.lexsort((rank_e5, -sc))          # score desc, ties by rank_e5 asc
    pos = np.empty(df.height, np.int64)
    pos[order] = np.arange(df.height)
    rr = np.zeros(len(mols), np.float64)
    # position within molecule
    within = np.zeros(df.height, np.int64)
    for m in range(len(mols)):
        rows = np.flatnonzero(mol_of_row == m)
        seq = rows[np.argsort(pos[rows], kind='stable')]
        within[seq] = np.arange(len(seq)) + 1
    for m, i in truth_row.items():
        p = int(within[i])
        if p <= 25:
            rr[m] = 1.0 / p
    return rr


scores, res = {}, {}
rng0 = np.random.default_rng(20261212)
for arm, extra in ARMS.items():
    cols = BASE_FEATS + extra
    X = df.select(cols).to_numpy().astype(np.float32)
    X = np.nan_to_num(X, nan=0.0, posinf=0.0, neginf=0.0)
    sc = np.zeros(df.height, np.float32)
    for f in range(5):
        tr_rows = np.flatnonzero(folds != f)
        te_rows = np.flatnonzero(folds == f)
        tr_mols = np.unique(mol_of_row[tr_rows])
        inner = set(rng0.choice(tr_mols, size=max(1, int(0.1 * len(tr_mols))), replace=False).tolist())
        in_tr = np.isin(mol_of_row[tr_rows], list(inner))
        fit_rows, es_rows = tr_rows[~in_tr], tr_rows[in_tr]
        model = lgb.LGBMRanker(**PARAMS)
        model.fit(X[fit_rows], y_rel[fit_rows], group=groups_of(fit_rows),
                  eval_set=[(X[es_rows], y_rel[es_rows])], eval_group=[groups_of(es_rows)],
                  eval_at=[25], callbacks=[lgb.early_stopping(50, verbose=False)])
        sc[te_rows] = model.predict(X[te_rows])
    scores[arm] = sc
    res[arm] = mrr25(sc)
    print(arm, 'MRR@25 %.5f | %ds' % (res[arm].mean(), time.monotonic() - t0), flush=True)

base = res['A0']
report = {'molecules': len(mols), 'rows': df.height,
          'truth_in_top100': len(truth_row),
          'mrr25': {a: float(v.mean()) for a, v in res.items()}}
for arm in ('A1', 'A2', 'A3', 'A4', 'A5'):
    d = res[arm] - base
    rng = np.random.default_rng(20261212)
    idx = rng.integers(0, len(d), size=(2000, len(d)))
    lo = float(np.percentile(d[idx].mean(axis=1), 5))
    report[arm] = {'delta_vs_A0': float(d.mean()), 'lo90': lo}
# marginale toevoeging van ieder hoofd boven de beste kortere arm (hoofd-vraag, amendement 1)
pairs = {'A2_vs_A1': ('A2', 'A1'), 'A3_vs_A1': ('A3', 'A1'),
         'A4_vs_A0': ('A4', 'A0'), 'A5_vs_best123': ('A5', None)}
for name, (a, b) in pairs.items():
    bb = res[b] if b else res[max(('A1', 'A2', 'A3'), key=lambda k: res[k].mean())]
    d = res[a] - bb
    rng = np.random.default_rng(20261212)
    idx = rng.integers(0, len(d), size=(2000, len(d)))
    report['marginal_' + name] = {'delta': float(d.mean()), 'lo90': float(np.percentile(d[idx].mean(axis=1), 5))}
(OUT / 'ablation_report.json').write_text(json.dumps(report, indent=1))
print(json.dumps(report, indent=1))
