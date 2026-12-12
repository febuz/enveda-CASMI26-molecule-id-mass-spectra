#!/usr/bin/env python3
"""Z4: retrain the zoo ranker on the unseen set U (PREREG_ZOO_Z4_U_20261212.md + amendment A1). Claude 0440f7, 12-12-2026.

  check-lists  harness lists from the Z3 scores must equal the notebook's V39cp / V39cq lists, molecule by molecule
  check-r3dev  the saved Z3 fold boosters must give back mrr_A2 / mrr_A2_unlocked of zoo_views.parquet, view by view
  cv           5-fold training of one arm, scored on ALL candidates of the held-out molecules
  report       tables, paired bootstrap and the gates over the finished arms
  final        the chosen arm on all training data, three seeds
  confirm      one read of the reserved block (shards 35-44); refuses a second read

Shards 35-44 are never loaded by any command except confirm. Polars and numpy only."""
import argparse
import hashlib
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import polars as pl

K = Path('/media/knight2/claude-data/knight1')
CODE = K / 'zoo_20261211/v39cp/dataset_v3'
Z3 = K / 'zoo_20261211/z3_prodpool'
HOLDOUT = range(35, 45)
SEEDS = (20261210, 20261211, 20261212)
PARAMS = dict(objective='rank:ndcg', eta=0.05, max_depth=6, min_child_weight=10, subsample=0.8, colsample_bytree=0.5, reg_lambda=5.0,
              tree_method='hist', lambdarank_pair_method='topk', lambdarank_num_pair_per_sample=25, ndcg_exp_gain=False, eval_metric='ndcg@25')
ROUNDS, TOP_E5, N_RANDOM = 500, 100, 50
MODES = ('locked', 'unlocked', 'route')      # rank 1 fixed, free, or fixed only when some candidate has library >= ROUTE (A2)
ROUTE = 0.7
A2 = json.loads((CODE / 'features_a2.json').read_text())['A2'] if (CODE / 'features_a2.json').exists() else []
_BASE = {'hba', 'hbd', 'heavy', 'logp', 'mass', 'rings', 'rotatable', 'sp3', 'tpsa', 'fp_density'}
_CTX = {'F_H_pos_x_amine', 'F_H_neg_x_acid', 'F_H_pos_x_acid', 'F_H_neg_x_amine', 'F_H_naK_x_O', 'F_H_nh4_x_O', 'F_H_prec_x_heavy',
        'F_G_ce_range_x_heavy', 'F_G_ce_mean_x_rot'}
STRUCTURE_ONLY = [f for f in A2 if f.startswith(('F_A_', 'F_I_')) or f in _BASE or f in _CTX or (f.startswith('F_C_') and f.endswith('_fp_density'))]
# arm -> (training sets, uses JEV, uses structure-only features)
ARMS = {'Z4u': (('U',), False, True), 'Z4c': (('U', 'R'), False, True), 'Z4j': (('U', 'R'), True, True), 'Z4e': (('U', 'R'), False, False)}
T0 = time.time()


def log(**k):
    print(json.dumps({'utc': datetime.now(timezone.utc).strftime('%H:%M:%S'), 't': round(time.time() - T0, 1), **k}), flush=True)


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


class Block:
    """One feature file set (a shard of U, or R3DEV): rows sorted per molecule by the E5 rank."""

    def __init__(self, base, name, runs=None):
        self.name, self.runs = name, runs
        m = pl.read_parquet(base / f'{name}_meta.parquet')
        self.X = np.load(base / f'{name}_X.npy', mmap_mode='r')
        self.J = np.load(base / f'{name}_J.npy', mmap_mode='r')
        assert self.X.shape == (m.height, len(A2)) and self.J.shape[0] == m.height
        mid = m['molecule_id'].to_numpy()
        cut = np.flatnonzero(mid[1:] != mid[:-1]) + 1
        self.start, self.stop = np.r_[0, cut], np.r_[cut, len(mid)]
        self.mids = [str(mid[i]) for i in self.start]
        assert len(set(self.mids)) == len(self.mids), 'molecule rows are not contiguous'
        self.key = m['cand_key'].to_list()
        self.rk = m['rank_e5'].to_numpy()
        self.y = m['label'].to_numpy().astype(np.float32)
        self.fold = m['fold'].to_numpy()[self.start]
        self.metric = [m['metric_key'][int(i)] for i in self.start]
        self.cls = [m['cls'][int(i)] for i in self.start]
        self.z3 = m['z3'].to_numpy() if 'z3' in m.columns else None
        lib = np.array(self.X[:, A2.index('library')], dtype=np.float32)
        self.strong = np.array([bool(np.nanmax(np.r_[lib[q:w], -1.0]) >= ROUTE) for q, w in zip(self.start, self.stop)])
        self.prod = self.allowed = None
        if runs is not None:
            w = runs / name / 'work'
            self.prod = {}
            for line in (w / 'pre_compose_lists.jsonl').read_text().splitlines():
                if line.strip():
                    r = json.loads(line)
                    self.prod[str(r['molecule_id'])] = [k for s, k in zip(r['smiles'], r['keys']) if s and k]
            c = pl.read_parquet(w / 'ctx_candidates_stage10.parquet', columns=['molecule_id', 'cand_key']).with_columns(pl.col('molecule_id').cast(pl.Utf8), pl.col('cand_key').cast(pl.Utf8)).unique()
            j = m.select('molecule_id', 'cand_key').with_row_index('_i').join(c.with_columns(pl.lit(True).alias('_in')), on=['molecule_id', 'cand_key'], how='left').sort('_i')
            assert j.height == m.height
            self.allowed = j['_in'].fill_null(False).to_numpy()


def compose(prod, order, scored, lock):
    """The notebook's zoo_compose on keys. order: allowed keys in score order; scored: every key with a score."""
    if not prod or not order:
        return list(prod)
    fixed = {i: k for i, k in enumerate(prod) if i >= (1 if lock else 0) and k not in scored}
    if lock:
        fixed[0] = prod[0]
    used = set(fixed.values())
    it = iter([k for k in order if k not in used])
    new = []
    for i in range(25):
        k = fixed[i] if i in fixed else next(it, None)
        if k is not None:
            new.append(k)
    return new or list(prod)


def locked(b, i, mode):
    return bool(mode) if isinstance(mode, (bool, int)) else mode == 'locked' or (mode == 'route' and bool(b.strong[i]))


def lists_u(b, i, score, mode):
    a, z = b.start[i], b.stop[i]
    o = np.lexsort((b.rk[a:z], -score))
    ok = b.allowed[a:z]
    order = [b.key[a + j] for j in o if ok[j]][:80]
    return compose(b.prod.get(b.mids[i], []), order, set(b.key[a:z]), locked(b, i, mode))


def rr_of(keys, truth):
    for p, k in enumerate(keys[:25]):
        if k in truth:
            return 1.0 / (p + 1)
    return 0.0


def truth_keys(b, i, labels):
    a, z = b.start[i], b.stop[i]
    t = {b.key[a + j] for j in np.flatnonzero(b.y[a:z] > 0)}
    return t | set(labels.get(b.mids[i], ()))


def rr_r3dev(b, i, score, mode):
    """zoo_ranker.view_mrr: all candidates, lock = E5 rank 1."""
    a, z = b.start[i], b.stop[i]
    y, r = b.y[a:z], b.rk[a:z]
    if y.max() <= 0:
        return 0.0
    o = np.lexsort((r, -score))
    if locked(b, i, mode):
        f = int(np.argmin(r))
        o = np.r_[f, o[o != f]]
    p = int(np.flatnonzero(y[o] > 0)[0]) + 1
    return 1.0 / p if p <= 25 else 0.0


def load_labels(p):
    return {str(m): (a, c) for m, a, c in pl.read_parquet(p).select('molecule_id', 'metric_key', 'inchikey14_raw').iter_rows()}


def columns(arm):
    """(columns to blank, uses JEV). Blanked columns stay in the matrix as NaN, so every arm without JEV keeps the notebook's 524
    features in the same order and its boosters are a drop-in for Stage 10c; no tree can split on a blanked column."""
    _, jev, struct = ARMS[arm]
    return np.array([] if struct else [A2.index(f) for f in STRUCTURE_ONLY], dtype=int), jev


def matrix(b, rows, blank, jev):
    """float32 rows x features (the 524 A2 columns, then the JEV columns)."""
    X = np.array(b.X[rows], dtype=np.float32)
    if len(blank):
        X[:, blank] = np.nan
    return np.hstack([X, np.asarray(b.J[rows], dtype=np.float32)]) if jev else X


def used_features(bst, blank):
    """Number of features with a split; fails when a blanked column is used."""
    u = {int(k[1:]) for k in bst.get_score(importance_type='weight')}
    assert not u & set(int(i) for i in blank), 'a blanked column is used'
    return len(u)


def training_rows(b, i):
    """The truth, the first 100 by E5 and 50 random others; None when the truth is not in the pool."""
    a, z = b.start[i], b.stop[i]
    y, r = b.y[a:z], b.rk[a:z]
    if y.max() <= 0:
        return None
    keep = (y > 0) | (r <= TOP_E5)
    rest = np.flatnonzero(~keep)
    if rest.size > N_RANDOM:
        seed = int.from_bytes(hashlib.sha256(f'20261212|{b.mids[i]}'.encode()).digest()[:8], 'big')
        rest = np.random.default_rng(seed).choice(rest, N_RANDOM, replace=False)
    return a + np.sort(np.r_[np.flatnonzero(keep), rest])


def fraction(mid, share):
    return int.from_bytes(hashlib.sha256(f'z4-curve|{mid}'.encode()).digest()[:8], 'big') % 1000 < 1000 * share


def assemble(blocks, blank, jev, take):
    """DMatrix over the training rows of every molecule for which take(block, i) is true. Each molecule weighs the same."""
    import xgboost as xgb
    views = {}
    for b in blocks:
        for i in range(len(b.mids)):
            if take(b, i):
                views[b.metric[i]] = views.get(b.metric[i], 0) + 1
    Xs, ys, gs, ws = [], [], [], []
    for b in blocks:
        sel = []
        for i in range(len(b.mids)):
            if not take(b, i):
                continue
            q = training_rows(b, i)
            if q is None:
                continue
            sel.append(q)
            gs.append(len(q))
            ws.append(1.0 / views[b.metric[i]])
        if sel:
            q = np.concatenate(sel)
            o = np.argsort(q, kind='stable')
            assert (o == np.arange(len(q))).all(), 'rows are not in file order'
            Xs.append(matrix(b, q, blank, jev))
            ys.append(b.y[q])
    X, y = np.vstack(Xs), np.concatenate(ys)
    d = xgb.DMatrix(X, label=y, missing=np.nan)
    d.set_group(np.array(gs))
    d.set_weight(np.array(ws, np.float32))
    return d, len(gs), X.shape


def predict(bst, b, blank, jev, idx):
    """Scores for all candidates of the molecules idx: {i: scores}."""
    import xgboost as xgb
    out = {}
    for s in range(0, len(idx), 60):
        part = idx[s:s + 60]
        rows = np.concatenate([np.arange(b.start[i], b.stop[i]) for i in part])
        p = np.mean([m.predict(xgb.DMatrix(matrix(b, rows, blank, jev), missing=np.nan)) for m in bst], axis=0).astype(np.float64)
        c = 0
        for i in part:
            n = b.stop[i] - b.start[i]
            out[i] = p[c:c + n]
            c += n
    return out


def open_blocks(a, shards, r3dev=True):
    base, runs = Path(a.z4), Path(a.runs)
    assert a.cmd == 'confirm' or not set(shards) & set(HOLDOUT), 'shards 35-44 are reserved'
    u = [Block(base, f'shard_{s:02d}', runs) for s in shards]
    return u, ([Block(base, 'r3dev')] if r3dev else [])


def cmd_check_lists(a):
    labels = load_labels(a.labels)
    u, _ = open_blocks(a, a.shards, r3dev=False)
    res = {'molecules': 0, 'V39cp_equal': 0, 'V39cq_equal': 0, 'different': []}
    rr = {'V39cp': [], 'V39cq': [], 'E5': [], 'production': []}
    for b in u:
        w = Path(a.runs) / b.name / 'work'
        ref = {}
        for v, f in (('V39cp', 'molecule_detail.jsonl'), ('V39cq', 'molecule_detail_v39cq.jsonl')):
            ref[v] = {str(r['molecule_id']): list(r['keys']) for r in map(json.loads, filter(str.strip, (w / f).read_text().splitlines()))}
        for i, m in enumerate(b.mids):
            s = b.z3[b.start[i]:b.stop[i]].astype(np.float64)
            t = truth_keys(b, i, labels)
            res['molecules'] += 1
            for v, lock in (('V39cp', True), ('V39cq', False)):
                mine = lists_u(b, i, s, lock)
                same = mine == ref[v].get(m)
                res[f'{v}_equal'] += same
                if not same and len(res['different']) < 20:
                    res['different'].append([m, v, next((p + 1 for p, (x, y) in enumerate(zip(mine, ref[v].get(m, []))) if x != y), None), len(mine), len(ref[v].get(m, []))])
                rr[v].append(rr_of(mine, t))
            o = np.argsort(b.rk[b.start[i]:b.stop[i]], kind='stable')[:25]
            rr['E5'].append(rr_of([b.key[b.start[i] + j] for j in o], t))
            rr['production'].append(rr_of(b.prod.get(m, []), t))
    res['mrr'] = {k: round(float(np.mean(v)), 4) for k, v in rr.items()}
    res['pass'] = res['V39cp_equal'] == res['V39cq_equal'] == res['molecules']
    return res


def cmd_check_r3dev(a):
    import xgboost as xgb
    b = Block(Path(a.z4), 'r3dev')
    ref = {str(r['molecule_id']): r for r in pl.read_parquet(Z3 / 'zoo_views.parquet').to_dicts()}
    blank, jev = columns('Z4c')
    worst = {'mrr_A0': 0.0, 'mrr_A2': 0.0, 'mrr_A2_unlocked': 0.0}
    rows, diff = [], 0
    for k in range(5):
        fs = sorted((Z3 / 'models/A2').glob(f'fold{k}_seed*.json'))
        assert len(fs) == 3, fs
        bst = []
        for f in fs:
            m = xgb.Booster()
            m.load_model(str(f))
            m.set_param({'device': 'cpu', 'nthread': a.nthread})
            bst.append(m)
        idx = [i for i in range(len(b.mids)) if b.fold[i] == k]
        for i, s in predict(bst, b, blank, jev, idx).items():
            mine = {'mrr_A0': rr_r3dev(b, i, -b.rk[b.start[i]:b.stop[i]].astype(float), True), 'mrr_A2': rr_r3dev(b, i, s, True), 'mrr_A2_unlocked': rr_r3dev(b, i, s, False)}
            for c, v in mine.items():
                worst[c] = max(worst[c], abs(v - ref[b.mids[i]][c]))
            diff += any(abs(v - ref[b.mids[i]][c]) > 1e-9 for c, v in mine.items())
            rows.append({'molecule_id': b.mids[i], 'metric_key': b.metric[i], 'cls': b.cls[i], 'fold': k, 'E5': mine['mrr_A0'], 'Z3_locked': mine['mrr_A2'], 'Z3_unlocked': mine['mrr_A2_unlocked'], 'Z3_route': rr_r3dev(b, i, s, 'route')})
        log(step='r3dev_fold', fold=k, views=len(idx))
    T = pl.DataFrame(rows)
    T.write_parquet(Path(a.out) / 'r3dev_z3_oof.parquet')
    return {'views': len(rows), 'views_different': diff, 'max_abs_diff': worst, 'mean': {c: round(float(T[c].mean()), 4) for c in ('E5', 'Z3_locked', 'Z3_unlocked', 'Z3_route')}, 'strong_library': round(float(b.strong.mean()), 4), 'pass': diff == 0 and len(rows) == len(ref)}


def cmd_cv(a):
    import xgboost as xgb
    sets, _, _ = ARMS[a.arm]
    blank, jev = columns(a.arm)
    labels = load_labels(a.labels)
    u, r = open_blocks(a, a.shards)
    train = (u if 'U' in sets else []) + (r if 'R' in sets else [])
    tag = a.arm + ('' if a.share == 1.0 else f'_{int(100 * a.share)}pct')
    rows, lists = [], []
    for k in range(5):
        t = time.time()
        d, groups, shape = assemble(train, blank, jev, lambda b, i: b.fold[i] != k and (a.share == 1.0 or b.name == 'r3dev' or fraction(b.mids[i], a.share)))
        bst = xgb.train({**PARAMS, 'device': 'cpu', 'nthread': a.nthread, 'seed': SEEDS[0]}, d, num_boost_round=a.rounds)
        t_fit = time.time() - t
        gap = []
        for b in u + r:
            idx = [i for i in range(len(b.mids)) if b.fold[i] == k]
            for i, s in predict([bst], b, blank, jev, idx).items():
                e = {'molecule_id': b.mids[i], 'set': 'R' if b.name == 'r3dev' else 'U', 'metric_key': b.metric[i], 'cls': b.cls[i], 'fold': k}
                if b.name == 'r3dev':
                    e.update({m: rr_r3dev(b, i, s, m) for m in MODES})
                else:
                    tr = truth_keys(b, i, labels)
                    for m in MODES:
                        L = lists_u(b, i, s, m)
                        e[m] = rr_of(L, tr)
                        lists.append({'molecule_id': b.mids[i], 'mode': m, 'keys': L})
                rows.append(e)
            if b.name != 'r3dev' and len(gap) < 400 and a.share == 1.0:          # in-fold training MRR on a sample, all candidates
                j = [i for i in range(len(b.mids)) if b.fold[i] != k][:20]
                gap += [rr_of(lists_u(b, i, s, False), truth_keys(b, i, labels)) for i, s in predict([bst], b, blank, jev, j).items()]
        rows_k = [x for x in rows if x['fold'] == k and x['set'] == 'U']
        log(step='fold', arm=tag, fold=k, groups=groups, shape=list(shape), features_used=used_features(bst, blank), fit_s=round(t_fit, 1), u=len(rows_k), train_mrr=round(float(np.mean(gap)), 4) if gap else None)
        for x in rows_k:
            x['train_mrr'] = float(np.mean(gap)) if gap else None
        if a.share == 1.0:
            (Path(a.out) / 'models').mkdir(exist_ok=True)
            bst.save_model(str(Path(a.out) / 'models' / f'{tag}_fold{k}.json'))
    pl.DataFrame(rows, infer_schema_length=None).write_parquet(Path(a.out) / f'cv_{tag}.parquet')
    pl.DataFrame(lists).write_parquet(Path(a.out) / f'cv_{tag}_lists.parquet')
    return {'arm': tag, 'shards': a.shards, 'rounds': a.rounds, 'features': len(A2) - len(blank) + (u[0].J.shape[1] if jev else 0), 'molecules': len(rows)}


def boot(keys, delta, n=2000, seed=20261212):
    u, inv = np.unique(np.asarray(keys), return_inverse=True)
    s, c = np.bincount(inv, weights=delta, minlength=len(u)), np.bincount(inv, minlength=len(u)).astype(float)
    rng = np.random.default_rng(seed)
    w = rng.multinomial(len(u), np.full(len(u), 1.0 / len(u)), size=n).astype(float)
    e = (w @ s) / (w @ c)
    return [round(float(np.quantile(e, q)), 4) for q in (0.025, 0.975)]


def baselines_u(a, shards, labels):
    u, _ = open_blocks(a, shards, r3dev=False)
    rows = []
    for b in u:
        for i, m in enumerate(b.mids):
            s, t = b.z3[b.start[i]:b.stop[i]].astype(np.float64), truth_keys(b, i, labels)
            o = np.argsort(b.rk[b.start[i]:b.stop[i]], kind='stable')[:25]
            rows.append({'molecule_id': m, 'metric_key': b.metric[i], 'in_pool': bool(b.y[b.start[i]:b.stop[i]].max() > 0), 'E5': rr_of([b.key[b.start[i] + j] for j in o], t),
                         'strong_library': bool(b.strong[i]), 'production': rr_of(b.prod.get(m, []), t), **{f'Z3_{q}': rr_of(lists_u(b, i, s, q), t) for q in MODES}})
    return pl.DataFrame(rows)


def subgroups(labels_path, shards_dir, shards):
    """Descriptive groups per molecule: measurement and chemistry of the truth (never used by a model)."""
    from rdkit import Chem, RDConfig, RDLogger
    from rdkit.Chem import Descriptors, rdMolDescriptors
    RDLogger.DisableLog('rdApp.*')
    try:
        sys.path.append(str(Path(RDConfig.RDContribDir) / 'NP_Score'))
        import npscorer
        fs = npscorer.readNPModel()
        np_like = lambda m: float(npscorer.scoreMol(m, fs))
    except Exception as e:
        log(step='npscorer', missing=str(e)[:160])
        np_like = None
    t = pl.concat([pl.read_parquet(Path(shards_dir) / f'shard_{s:02d}' / 'test.parquet', columns=['molecule_id', 'adduct', 'ionization_mode']) for s in shards])
    t = t.group_by('molecule_id').agg(pl.col('adduct').first(), pl.col('adduct').n_unique().alias('n_adducts'), pl.col('ionization_mode').first(), pl.len().alias('n_spectra'))
    L = pl.read_parquet(labels_path).select('molecule_id', 'smiles_truth').join(t, on='molecule_id', how='inner')
    out = []
    for m, smi, ad, na, im, n in L.iter_rows():
        x = Chem.MolFromSmiles(smi)
        mw, sp3 = Descriptors.ExactMolWt(x), rdMolDescriptors.CalcFractionCSP3(x)
        g = ['massa < 300' if mw < 300 else 'massa 300-500' if mw < 500 else 'massa >= 500', f'spectra: {n}', 'adduct [M+H]+' if ad == '[M+H]+' and na == 1 else 'ander adduct',
             'polariteit ' + str(im), 'sp3 < 0,3' if sp3 < 0.3 else 'sp3 0,3-0,6' if sp3 < 0.6 else 'sp3 >= 0,6']
        if np_like is not None:
            v = np_like(x)
            g.append('natuurstofscore < -1' if v < -1 else 'natuurstofscore -1 tot 0' if v < 0 else 'natuurstofscore >= 0')
        out += [(m, q) for q in g]
    return pl.DataFrame(out, schema=['molecule_id', 'groep'], orient='row')


def cmd_report(a):
    out = Path(a.out)
    U = baselines_u(a, a.shards, load_labels(a.labels))
    R = pl.read_parquet(out / 'r3dev_z3_oof.parquet')
    arms = [x for x in ARMS if (out / f'cv_{x}.parquet').exists()]
    gap = {}
    for x in arms:
        c = pl.read_parquet(out / f'cv_{x}.parquet')
        ren = {m: f'{x}_{m}' for m in MODES}
        U = U.join(c.filter(pl.col('set') == 'U').select('molecule_id', *MODES).rename(ren), on='molecule_id', how='left')
        R = R.join(c.filter(pl.col('set') == 'R').select('molecule_id', *MODES).rename(ren), on='molecule_id', how='left')
        tr = c.filter((pl.col('set') == 'U') & pl.col('train_mrr').is_not_null()).select(pl.col('train_mrr').mean()).item()
        te = float(U[f'{x}_unlocked'].mean())
        gap[x] = {'train': round(tr, 4) if tr else None, 'oof': round(te, 4), 'gap_pct': round(100 * (tr - te) / tr, 1) if tr else None}
    assert all(U[c].null_count() == 0 for c in U.columns) and all(R[c].null_count() == 0 for c in R.columns), 'an arm misses molecules'
    old16 = set(json.loads(Path(a.old16).read_text())) if a.old16 else set()
    val = [c for c in U.columns if c not in ('molecule_id', 'metric_key', 'in_pool', 'strong_library')]
    rep = {'molecules_U': U.height, 'in_pool_U': round(float(U['in_pool'].mean()), 4), 'strong_library_U': round(float(U['strong_library'].mean()), 4), 'mrr_U': {c: round(float(U[c].mean()), 4) for c in val},
           'top1_U': {c: round(float((U[c] == 1.0).mean()), 4) for c in val}, 'hit25_U': {c: round(float((U[c] > 0).mean()), 4) for c in val}, 'train_val_gap_unlocked': gap}
    if old16:
        V = U.filter(~pl.col('molecule_id').is_in(list(old16)))
        rep['mrr_U_without_old_panel_molecules'] = {'n': V.height, **{c: round(float(V[c].mean()), 4) for c in val}}
    rv = [c for c in R.columns if c not in ('molecule_id', 'metric_key', 'cls', 'fold')]
    rep['mrr_R3DEV'] = {g: {'views': t.height, **{c: round(float(t[c].mean()), 4) for c in rv}} for g, t in [('alle', R), *[(c, R.filter(pl.col('cls') == c)) for c in sorted(R['cls'].unique())]]}
    cmp = {}
    for x in arms:
        e = {}
        for lock in MODES:
            d = (U[f'{x}_{lock}'] - U[f'Z3_{lock}']).to_numpy()
            dr = (R[f'{x}_{lock}'] - R[f'Z3_{lock}']).to_numpy()
            g3 = {c: round(float(dr[(R['cls'] == c).to_numpy()].mean()), 4) for c in sorted(R['cls'].unique())}
            e[lock] = {'U_delta_vs_Z3': round(float(d.mean()), 4), 'U_ci95': boot(U['metric_key'].to_list(), d), 'R3DEV_delta_vs_Z3': round(float(dr.mean()), 4),
                       'R3DEV_ci95': boot(R['metric_key'].to_list(), dr), 'R3DEV_class_deltas': g3}
            ci = e[lock]['U_ci95']
            e[lock].update(G1=bool(d.mean() >= 0.02 and ci[0] > 0), G2=bool(dr.mean() >= 0), G3=bool(all(v >= -0.02 for c, v in g3.items() if c in ('class1', 'class2'))))
        cmp[x] = e
    rep['arms'] = cmp
    best_now = max(('Z3_locked', 'Z3_unlocked'), key=lambda c: float(U[c].mean()))
    table = [{'arm': x, 'mode': m, 'U': round(float(U[f'{x}_{m}'].mean()), 4), 'R3DEV': round(float(R[f'{x}_{m}'].mean()), 4), 'gates': all(cmp[x][m][g] for g in ('G1', 'G2', 'G3')),
              'U_delta_vs_best_current': round(float((U[f'{x}_{m}'] - U[best_now]).mean()), 4)} for x in arms for m in MODES]
    rep['choice_table'] = {'best_current_list_on_U': best_now, 'rows': sorted(table, key=lambda r: -(r['U'] + r['R3DEV']))}
    if 'Z4j' in arms and 'Z4c' in arms:
        d = (U['Z4j_unlocked'] - U['Z4c_unlocked']).to_numpy()
        ci = boot(U['metric_key'].to_list(), d)
        rep['G4_jev'] = {'delta': round(float(d.mean()), 4), 'ci95': ci, 'pass': bool(d.mean() >= 0.005 and ci[0] > 0)}
    if 'Z4e' in arms and 'Z4c' in arms:
        d = (U['Z4e_unlocked'] - U['Z4c_unlocked']).to_numpy()
        rep['evidence_only'] = {'delta_vs_Z4c': round(float(d.mean()), 4), 'ci95': boot(U['metric_key'].to_list(), d), 'choose_Z4e': bool(d.mean() >= -0.010),
                                'structure_only_features_removed': len(STRUCTURE_ONLY)}
    for p in sorted(out.glob('cv_Z4*_*pct.parquet')):
        c = pl.read_parquet(p).filter(pl.col('set') == 'U')
        rep.setdefault('learning_curve_unlocked', {})[p.stem[3:]] = round(float(c['unlocked'].mean()), 4)
    G = subgroups(a.labels, a.shards_dir, a.shards).join(U, on='molecule_id', how='inner')
    rep['subgroups_U'] = {r['groep']: {k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items() if k != 'groep'}
                          for r in G.group_by('groep').agg(pl.len().alias('n'), *[pl.col(c).mean() for c in val]).sort('groep').to_dicts()}
    U.write_parquet(out / 'report_U.parquet')
    R.write_parquet(out / 'report_R3DEV.parquet')
    return rep


def cmd_final(a):
    import xgboost as xgb
    sets, _, _ = ARMS[a.arm]
    blank, jev = columns(a.arm)
    u, r = open_blocks(a, a.shards)
    assert a.shards == list(range(35)), 'the final model uses exactly shards 0-34'
    d, groups, shape = assemble((u if 'U' in sets else []) + (r if 'R' in sets else []), blank, jev, lambda b, i: True)
    o = Path(a.out) / 'final'
    o.mkdir(exist_ok=True)
    fs = []
    for s in SEEDS:
        b = xgb.train({**PARAMS, 'device': 'cpu', 'nthread': a.nthread, 'seed': s}, d, num_boost_round=ROUNDS)
        p = o / f'{a.arm}_final_seed{s}.json'
        b.save_model(str(p))
        fs.append({'file': p.name, 'sha256': sha(p), 'features_used': used_features(b, blank)})
        log(step='final', seed=s)
    (o / f'features_{a.arm}.json').write_text(json.dumps({'A2': A2, 'blanked_in_training': [A2[i] for i in blank], 'jev': jev}, indent=0) + '\n')
    return {'arm': a.arm, 'groups': groups, 'rows': shape[0], 'columns': shape[1], 'blanked': len(blank), 'models': fs}


def fpval_class(ik14):
    """The FPNet v7 split class of a molecule: 0, 1, 2 = held out, 99 = exclusion list."""
    k = int.from_bytes(hashlib.sha256((ik14 + 'fpval').encode()).digest()[:8], 'big') % 100
    return k if k <= 2 else 99


def cmd_confirm(a):
    """The one read of shards 35-44. --extra NAME=FILE adds frozen lists of another ranker (parquet: molecule_id, keys = ordered cand_keys)."""
    import xgboost as xgb
    o = Path(a.out)
    mark = o / 'confirm_read.json'
    assert not mark.exists(), 'the reserved block has been read already'
    blank, jev = columns(a.arm)
    labels = load_labels(a.labels)
    a.shards = list(HOLDOUT)
    u, _ = open_blocks(a, a.shards, r3dev=False)
    extra = {}
    for e in a.extra:
        n, _, f = e.partition('=')
        extra[n] = {str(m): list(k) for m, k in pl.read_parquet(f).select('molecule_id', 'keys').iter_rows()}
    bst = []
    for s in SEEDS:
        b = xgb.Booster()
        b.load_model(str(o / 'final' / f'{a.arm}_final_seed{s}.json'))
        b.set_param({'device': 'cpu', 'nthread': a.nthread})
        bst.append(b)
    U = baselines_u(a, a.shards, labels)
    rows, lists = [], []
    for b in u:
        for i, s in predict(bst, b, blank, jev, list(range(len(b.mids)))).items():
            t, m = truth_keys(b, i, labels), b.mids[i]
            L = {q: lists_u(b, i, s, q) for q in MODES}
            rows.append({'molecule_id': m, 'klasse': fpval_class(labels[m][1]), **{f'Z4_{q}': rr_of(v, t) for q, v in L.items()},
                         **{n: (rr_of(v[m], t) if m in v else None) for n, v in extra.items()}})
            lists += [{'molecule_id': m, 'mode': q, 'keys': v} for q, v in L.items()]
    U = U.join(pl.DataFrame(rows, infer_schema_length=None), on='molecule_id', how='left')
    rep = {'arm': a.arm, 'sets': {}}
    for name, T in (('alle (1.040)', U), ('klasse 1-2 (door geen enkele ranker gezien)', U.filter(pl.col('klasse').is_in([1, 2])))):
        val = ['E5', 'production', *[f'Z3_{q}' for q in MODES], *[f'Z4_{q}' for q in MODES], *[n for n in extra if T[n].null_count() == 0]]
        r = {'molecules': T.height, 'mrr': {c: round(float(T[c].mean()), 4) for c in val}, 'top1': {c: round(float((T[c] == 1.0).mean()), 4) for c in val},
             'missing': {n: T[n].null_count() for n in extra}}
        for c, ref in [*[(f'Z4_{q}', f'Z3_{q}') for q in MODES], *[(n, 'production') for n in extra if n in val], *[('Z4_route', n) for n in extra if n in val]]:
            d = (T[c] - T[ref]).to_numpy()
            ci = boot(T['metric_key'].to_list(), d)
            r[f'{c} - {ref}'] = {'mean': round(float(d.mean()), 4), 'ci95': ci, 'confirmed': bool(d.mean() > 0 and ci[0] > 0)}
        rep['sets'][name] = r
    U.write_parquet(o / 'confirm_U.parquet')
    pl.DataFrame(lists).write_parquet(o / 'confirm_lists.parquet')
    mark.write_text(json.dumps(rep, indent=1) + '\n')
    return rep


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('cmd', choices=['check-lists', 'check-r3dev', 'cv', 'report', 'final', 'confirm'])
    ap.add_argument('--arm', choices=list(ARMS), default='Z4c')
    ap.add_argument('--shards', default='0-34')
    ap.add_argument('--share', type=float, default=1.0, help='cv: share of the U training molecules (learning curve)')
    ap.add_argument('--rounds', type=int, default=ROUNDS)
    ap.add_argument('--nthread', type=int, default=24)
    ap.add_argument('--z4', default='/dev/shm/testcases15k/z4')
    ap.add_argument('--runs', default='/dev/shm/testcases15k/runs/V39cp_v2_U')
    ap.add_argument('--labels', default=str(K / 'testcases15k_20261212/U/U_labels.parquet'))
    ap.add_argument('--old16', default=str(K / 'testcases15k_20261212/receipts/U_old16.json'))
    ap.add_argument('--shards-dir', default='/dev/shm/testcases15k/shardsU')
    ap.add_argument('--out', default='/dev/shm/testcases15k/z4out')
    ap.add_argument('--extra', action='append', default=[], help='confirm: NAME=lists.parquet of another frozen ranker')
    a = ap.parse_args()
    s = []
    for part in a.shards.split(','):
        x, _, y = part.partition('-')
        s += list(range(int(x), int(y or x) + 1))
    a.shards = s
    Path(a.out).mkdir(parents=True, exist_ok=True)
    res = {'check-lists': cmd_check_lists, 'check-r3dev': cmd_check_r3dev, 'cv': cmd_cv, 'report': cmd_report, 'final': cmd_final, 'confirm': cmd_confirm}[a.cmd](a)
    rec = {'cmd': a.cmd, 'utc': datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'), 'code_sha256': sha(__file__)[:16], 'seconds': round(time.time() - T0, 1), 'shards': a.shards, 'result': res}
    name = a.cmd + (f'_{res["arm"]}' if a.cmd in ('cv', 'final', 'confirm') else '')
    (Path(a.out) / f'{name}.json').write_text(json.dumps(rec, indent=1, default=str) + '\n')
    print(json.dumps(rec, indent=1, default=str), flush=True)
    if a.cmd.startswith('check') and not res['pass']:
        sys.exit(3)


if __name__ == '__main__':
    main()
