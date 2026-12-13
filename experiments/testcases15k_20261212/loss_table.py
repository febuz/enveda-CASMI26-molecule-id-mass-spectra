#!/usr/bin/env python3
"""Where does set U lose MRR, and can it be predicted early? (Claude 0440f7, 12-12-2026)

For the owner's wish that a live run divides its compute time by expected gain in MRR@25. Per molecule of the shards given:
  * the loss 1 - 1/rank of the final list, split by cause: truth not in the pool, in the pool but outside the top 25, rank 2-25
    behind a candidate with the same formula, rank 2-25 behind a candidate with another formula;
  * features known before the expensive steps (measurement) and right after the first ranking (margins, pool size);
  * how well those features predict the loss: 5-fold gradient boosting, and the share of all loss in the top x% of the molecules.
The loss is the upper bound of what any extra step can win on that molecule. Reserved shards 35-44 are refused (z4_train.open_blocks).

  loss_table.py --shards 0-20 --out DIR"""
import argparse
import json
from pathlib import Path

import numpy as np
import polars as pl
import z4_train as z

EARLY = ['n_spectra', 'n_peaks', 'mass', 'mh_plus', 'positive', 'ce_mean', 'ce_range', 'top_peak_share', 'precursor_left']
AFTER = ['pool', 'pool_capped', 'best_library', 'fp_best', 'fp_gap12', 'e5_gap12', 'e5_gap1_5', 'isomers_same_formula']


def formula(smi, cache):
    from rdkit import Chem
    from rdkit.Chem.rdMolDescriptors import CalcMolFormula
    if smi not in cache:
        m = Chem.MolFromSmiles(smi) if smi else None
        cache[smi] = CalcMolFormula(m) if m is not None else None
    return cache[smi]


def measurement(shards_dir, shards):
    t = pl.concat([pl.read_parquet(Path(shards_dir) / f'shard_{s:02d}' / 'test.parquet') for s in shards])
    out = {}
    for (m,), g in t.group_by(['molecule_id'], maintain_order=True):
        ce = [c[0] for c in g['collision_energy_ev'].to_list() if c]
        ints = [np.asarray(i, float) for i in g['ms2_normalized_intensities'].to_list()]
        mzs = [np.asarray(i, float) for i in g['ms2_mzs'].to_list()]
        pr = g['precursor_mz'].to_numpy()
        left = [float(i[np.abs(q - p) < 0.5].sum() / max(i.sum(), 1e-9)) if i.size else 0.0 for q, i, p in zip(mzs, ints, pr)]
        out[str(m)] = {'n_spectra': g.height, 'n_peaks': float(np.mean([len(i) for i in ints])), 'mass': float(pr.mean()), 'mh_plus': float((g['adduct'] == '[M+H]+').mean()),
                       'positive': float((g['ionization_mode'].str.to_lowercase() == 'positive').mean()), 'ce_mean': float(np.mean(ce)) if ce else np.nan,
                       'ce_range': float(max(ce) - min(ce)) if ce else np.nan, 'top_peak_share': float(np.mean([i.max() / max(i.sum(), 1e-9) if i.size else 0 for i in ints])),
                       'precursor_left': float(np.mean(left))}
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--shards', default='0-34')
    ap.add_argument('--z4', default='/dev/shm/testcases15k/z4')
    ap.add_argument('--runs', default='/dev/shm/testcases15k/runs/V39cp_v2_U')
    ap.add_argument('--shards-dir', default='/dev/shm/testcases15k/shardsU')
    ap.add_argument('--labels', default=str(z.K / 'testcases15k_20261212/U/U_labels.parquet'))
    ap.add_argument('--mode', default='unlocked', choices=z.MODES)
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    a.cmd = 'loss'
    a.shards = [i for p in a.shards.split(',') for x, _, y in [p.partition('-')] for i in range(int(x), int(y or x) + 1)]
    labels = z.load_labels(a.labels)
    truth_smiles = dict(pl.read_parquet(a.labels).select('molecule_id', 'smiles_truth').iter_rows())
    meas = measurement(a.shards_dir, a.shards)
    u, _ = z.open_blocks(a, a.shards, r3dev=False)
    iE, iF, iL = z.A2.index('_e5'), z.A2.index('fp_mlp'), z.A2.index('library')
    rows, cache = [], {}
    for b in u:
        smi = pl.read_parquet(Path(a.z4) / f'{b.name}_meta.parquet', columns=['cand_smiles'])['cand_smiles']
        for i, m in enumerate(b.mids):
            q, w = b.start[i], b.stop[i]
            s = b.z3[q:w].astype(np.float64)
            L = z.lists_u(b, i, s, a.mode)
            t = z.truth_keys(b, i, labels)
            rr = z.rr_of(L, t)
            in_pool = bool(b.y[q:w].max() > 0)
            pos = {k: j for j, k in enumerate(b.key[q:w])}
            f_true = formula(truth_smiles[m], cache)
            f_top = formula(smi[int(q + pos[L[0]])], cache) if L and L[0] in pos else None
            cause = ('goed (rang 1)' if rr == 1 else 'niet in de pool' if not in_pool else 'in de pool, buiten top 25' if rr == 0
                     else 'rang 2-25, rang 1 heeft dezelfde formule' if f_top == f_true else 'rang 2-25, rang 1 heeft een andere formule')
            e = np.sort(np.nan_to_num(np.asarray(b.X[q:w, iE]), nan=-9))[::-1]
            fp = np.sort(np.nan_to_num(np.asarray(b.X[q:w, iF]), nan=0))[::-1]
            n = int(w - q)
            rows.append({'molecule_id': m, 'metric_key': b.metric[i], 'rr': rr, 'cause': cause, **meas[m], 'pool': n, 'pool_capped': float(n >= 1500), 'best_library': float(np.nanmax(np.r_[np.asarray(b.X[q:w, iL]), 0])),
                         'fp_best': float(fp[0]), 'fp_gap12': float(fp[0] - fp[min(1, n - 1)]), 'e5_gap12': float(e[0] - e[min(1, n - 1)]), 'e5_gap1_5': float(e[0] - e[min(4, n - 1)]),
                         'isomers_same_formula': float(np.sum([formula(x, cache) == f_top for x in smi[int(q):int(min(w, q + 100))].to_list()]))})
    T = pl.DataFrame(rows)
    loss = 1 - T['rr'].to_numpy()
    C = T.with_columns(pl.Series('loss', loss)).group_by('cause').agg(pl.len().alias('n'), pl.col('loss').sum()).sort('loss', descending=True)
    rep = {'shards': a.shards, 'mode': a.mode, 'molecules': T.height, 'mrr': round(float(T['rr'].mean()), 4),
           'loss_by_cause': [{'oorzaak': r['cause'], 'moleculen': r['n'], 'aandeel_moleculen': round(r['n'] / T.height, 4), 'mrr_verlies': round(r['loss'] / T.height, 4)} for r in C.to_dicts()]}
    import xgboost as xgb
    fold = np.array([int.from_bytes(__import__('hashlib').sha256(f'alloc|{k}'.encode()).digest()[:8], 'big') % 5 for k in T['metric_key'].to_list()])
    rep['prediction_of_loss'] = {}
    for name, cols in (('alleen meetgegevens', EARLY), ('meetgegevens + eerste ronde', EARLY + AFTER)):
        X, p = T.select(cols).to_numpy().astype(np.float32), np.zeros(T.height)
        for k in range(5):
            d = xgb.DMatrix(X[fold != k], label=loss[fold != k], missing=np.nan)
            g = xgb.train({'objective': 'reg:squarederror', 'eta': 0.05, 'max_depth': 3, 'min_child_weight': 20, 'subsample': 0.8, 'colsample_bytree': 0.8, 'nthread': 16, 'seed': 1}, d, 150)
            p[fold == k] = g.predict(xgb.DMatrix(X[fold == k], missing=np.nan))
        o = np.argsort(-p)
        cum = np.cumsum(loss[o]) / loss.sum()
        rep['prediction_of_loss'][name] = {'correlation': round(float(np.corrcoef(p, loss)[0, 1]), 3),
                                           'loss_share_in_top': {f'{int(100 * x)}%': round(float(cum[int(x * len(o)) - 1]), 3) for x in (0.1, 0.25, 0.5, 0.75)}}
        T = T.with_columns(pl.Series('pred_' + ('early' if name == 'alleen meetgegevens' else 'after'), p))
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    T.write_parquet(out / 'loss_per_molecule.parquet')
    (out / 'loss_table.json').write_text(json.dumps(rep, indent=1, ensure_ascii=False) + '\n')
    print(json.dumps(rep, indent=1, ensure_ascii=False))


if __name__ == '__main__':
    main()
