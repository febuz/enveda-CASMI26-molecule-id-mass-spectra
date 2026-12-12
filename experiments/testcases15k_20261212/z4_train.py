#!/usr/bin/env python3
"""Z4: retrain the zoo ranker on the unseen set U (PREREG_ZOO_Z4_U_20261212.md + amendment A1). Claude 0440f7, 12-12-2026.

  check-lists  harness lists from the Z3 scores must equal the notebook's V39cp / V39cq lists, molecule by molecule
  check-r3dev  the saved Z3 fold boosters must give back mrr_A2 / mrr_A2_unlocked of zoo_views.parquet, view by view
  export       the training rows, groups and weights for training on a GPU elsewhere (z4_gpu_train.py)
  cv           5-fold training of one arm (or the models of --boosters), scored on ALL candidates of the held-out molecules
  report       tables, paired bootstrap and the gates over the finished arms
  choose       the preregistered choice rules on report.json, frozen in choice.json
  final        the chosen arm on all training data, three seeds
  veto         one read of set V (natural-product-like, A4) with the frozen final models; refuses a second read
  confirm      one read of the reserved block (shards 35-44); refuses a second read

A6 (12-12, before any Z4 model existed): every list on U, V and the reserved block is built on the lists of V39cu (E5 as the last step of the
notebook, written blind by stage11_sim.py lists), not on the production lists. "Rank 1 fixed" then means the E5 rank 1, as it always did on R3DEV.
A Z4 model must also beat those V39cu lists (G6). check-lists keeps the production lists: it is the parity test with the notebooks.
A8 (12-12): two more modes, mix30 and mix50: the ranker score is a fixed share of the leading score instead of replacing the order.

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
MIX = {'mix30': 0.3, 'mix50': 0.5}      # A8: leading score = (1-w) z(E5) + w z(ranker) over the pool of the molecule, then the last step of V39cu
MODES = ('locked', 'unlocked', 'route', *MIX)      # rank 1 fixed, free, or fixed only when some candidate has library >= ROUTE (A2); or a mix
ROUTE = 0.7
E5_R3 = K / 'zoo_20261211/inputs_prodpool/e5_dump.parquet'
A2 = json.loads((CODE / 'features_a2.json').read_text())['A2'] if (CODE / 'features_a2.json').exists() else []
_BASE = {'hba', 'hbd', 'heavy', 'logp', 'mass', 'rings', 'rotatable', 'sp3', 'tpsa', 'fp_density'}
_CTX = {'F_H_pos_x_amine', 'F_H_neg_x_acid', 'F_H_pos_x_acid', 'F_H_neg_x_amine', 'F_H_naK_x_O', 'F_H_nh4_x_O', 'F_H_prec_x_heavy',
        'F_G_ce_range_x_heavy', 'F_G_ce_mean_x_rot'}
STRUCTURE_ONLY = [f for f in A2 if f.startswith(('F_A_', 'F_I_')) or f in _BASE or f in _CTX or (f.startswith('F_C_') and f.endswith('_fp_density'))]
# A4: U is all timsTOF with a collision energy, R3DEV has neither, so these columns tell the two training sources apart (ctx_tims x ... with
# AUC 1.000). The hidden test is timsTOF with natural products: a model that uses them would treat it like U. Blank in every arm.
SOURCE_FLAGS = [f for f in A2 if f.startswith('F_H_ctx_')] + [f for f in A2 if f.startswith('F_G_ce_')]
# arm -> (training sets, extra feature blocks, uses structure-only features). Z4b = Z4c with equal total weight for U and R3DEV (A4). Extra blocks: J = JEV; N = out-of-fold L2-tims minus its
# spectrum-free null; L = N plus the raw L2 score (A3). R3DEV has out-of-fold L2 scores too (A4).
ARMS = {'Z4u': (('U',), '', True), 'Z4c': (('U', 'R'), '', True), 'Z4b': (('U', 'R'), '', True), 'Z4j': (('U', 'R'), 'J', True), 'Z4e': (('U', 'R'), '', False),
        'Z4be': (('U', 'R'), '', False), 'Z4L': (('U', 'R'), 'L', True), 'Z4N': (('U', 'R'), 'N', True), 'Z4Ne': (('U', 'R'), 'N', False)}
BALANCED = ('Z4b', 'Z4be')
L2_FEATURES = [f'{a}_{b}' for a in ('n', 'l') for b in ('raw', 'z', 'gap_best', 'logrank', 'vs_e5_top1')]   # first five: L2 - null, last five: L2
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
        self.l2_file, self._L = base / f'{name}_L2.npy', None
        self.prod = self.allowed = self.base = None
        ids = [pl.col('molecule_id').cast(pl.Utf8), pl.col('cand_key').cast(pl.Utf8)]
        if runs is None:      # R3DEV: the E5 score per key and the number of table rows per key, for the mix modes
            c = pl.read_parquet(E5_R3, columns=['molecule_id', 'cand_key', '_e5']).with_columns(*ids, ((pl.col('_e5') - pl.col('_e5').mean()) / pl.col('_e5').std(ddof=0)).over('molecule_id').alias('_e'), pl.lit(True).alias('_s'))
        if runs is not None:
            w = runs / name / 'work'
            self.prod = {}
            for line in (w / 'pre_compose_lists.jsonl').read_text().splitlines():
                if line.strip():
                    r = json.loads(line)
                    self.prod[str(r['molecule_id'])] = [k for s, k in zip(r['smiles'], r['keys']) if s and k]
            c = pl.read_parquet(w / 'ctx_candidates_stage10.parquet', columns=['molecule_id', 'cand_key', 'e5_unbiased', 'canonical_isomeric_smiles']).with_columns(
                *ids, pl.col('e5_unbiased').alias('_e'), (pl.col('canonical_isomeric_smiles').fill_null('') != '').alias('_s'))
        c = c.group_by('molecule_id', 'cand_key').agg(pl.col('_e').filter(pl.col('_s')).max(), pl.len().alias('_n'), pl.lit(True).alias('_in'))
        j = m.select('molecule_id', 'cand_key').with_row_index('_i').join(c, on=['molecule_id', 'cand_key'], how='left').sort('_i')
        assert j.height == m.height
        self.e5, self.mult = j['_e'].cast(pl.Float64).fill_null(float('nan')).to_numpy(), j['_n'].fill_null(0).to_numpy().astype(float)
        if runs is not None:
            self.allowed = j['_in'].fill_null(False).to_numpy()
            f = base / f'{name}_e5final.parquet'
            if f.is_file():
                self.base = {str(q): list(k) for q, k in pl.read_parquet(f).select('molecule_id', 'keys').iter_rows()}
                assert set(self.base) == set(self.prod), name


    @property
    def L(self):
        """Ten L2 features per row (see L2_FEATURES), NaN when the block has no L2 scores."""
        if self._L is None:
            n = self.X.shape[0]
            self._L = np.full((n, len(L2_FEATURES)), np.nan, np.float32)
            if self.l2_file.is_file():
                r = np.load(self.l2_file)
                assert r.shape == (n, 4)
                l2, nul = r[:, 0] / 0.1 + 2.0 * r[:, 1], r[:, 2] / 0.1 + 2.0 * r[:, 3]
                for a, z in zip(self.start, self.stop):
                    first = int(np.argmin(self.rk[a:z]))
                    for j, v in enumerate((l2[a:z] - nul[a:z], l2[a:z])):
                        if np.isfinite(v).all():
                            rank = np.empty(len(v))
                            rank[np.argsort(-v, kind='stable')] = np.arange(1, len(v) + 1)
                            self._L[a:z, 5 * j:5 * j + 5] = np.stack([v, (v - v.mean()) / (v.std() + 1e-9), v.max() - v, np.log(rank), v - v[first]], 1)
        return self._L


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


def mixed(b, i, score, w):
    """Leading score of a mix mode (A8): (1-w) z(E5) + w z(ranker), both over all table rows of the molecule (a key can have more than one row)."""
    a, z = b.start[i], b.stop[i]
    n, s = b.mult[a:z], np.asarray(score, dtype=float)
    m = (n * s).sum() / n.sum()
    sd = np.sqrt((n * (s - m) ** 2).sum() / n.sum())
    return (1 - w) * b.e5[a:z] + w * ((s - m) / sd if sd > 1e-12 else 0 * s)


def last_step(keys):
    """The last step of V39cu on keys in leading order: 14 places, then first the keys with a new 8-character prefix, then the rest."""
    top, rest = keys[:14], keys[14:]
    used, pre = set(top), {k[:8] for k in top}
    for first in (True, False):
        for k in rest:
            if len(top) == 25:
                return top
            if k not in used and (not first or k[:8] not in pre):
                used.add(k), pre.add(k[:8]), top.append(k)
    return top


def mix_list(b, i, score, w):
    """The final 25 keys of a mix mode; w = 0 gives the V39cu list."""
    a, z = b.start[i], b.stop[i]
    v = mixed(b, i, score, w)
    ok = np.flatnonzero(np.isfinite(v))      # a key without a SMILES cannot be in a list
    return last_step([b.key[a + j] for j in ok[np.lexsort((b.rk[a:z][ok], -v[ok]))]])


def lists_u(b, i, score, mode, prod=False):
    """The final 25 keys on top of the V39cu lists (prod=True: on top of the production lists, for the parity test and for reference)."""
    if mode in MIX:
        return mix_list(b, i, score, MIX[mode])
    a, z = b.start[i], b.stop[i]
    o = np.lexsort((b.rk[a:z], -score))
    ok = b.allowed[a:z]
    order = [b.key[a + j] for j in o if ok[j]][:80]
    return compose((b.prod if prod else b.base).get(b.mids[i], []), order, set(b.key[a:z]), locked(b, i, mode))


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
    o = np.lexsort((r, -(mixed(b, i, score, MIX[mode]) if mode in MIX else score)))
    if locked(b, i, mode):
        f = int(np.argmin(r))
        o = np.r_[f, o[o != f]]
    p = int(np.flatnonzero(y[o] > 0)[0]) + 1
    return 1.0 / p if p <= 25 else 0.0


def load_labels(p):
    return {str(m): (a, c) for m, a, c in pl.read_parquet(p).select('molecule_id', 'metric_key', 'inchikey14_raw').iter_rows()}


def columns(arm):
    """(columns to blank, extra blocks). Blanked columns stay in the matrix as NaN, so every arm without extras keeps the notebook's 524
    features in the same order and its boosters are a drop-in for Stage 10c; no tree can split on a blanked column."""
    _, extra, struct = ARMS[arm]
    return np.array(sorted({A2.index(f) for f in SOURCE_FLAGS + ([] if struct else STRUCTURE_ONLY)}), dtype=int), extra


def matrix(b, rows, blank, jev):
    """float32 rows x features (the 524 A2 columns, then the extra blocks)."""
    X = np.array(b.X[rows], dtype=np.float32)
    if len(blank):
        X[:, blank] = np.nan
    parts = [X] + [np.asarray(b.J[rows], dtype=np.float32) if e == 'J' else b.L[rows][:, :5] if e == 'N' else b.L[rows] for e in jev]
    return np.hstack(parts) if len(parts) > 1 else X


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


def plan(blocks, take, balanced=False):
    """The training groups (block, molecule, rows) in file order, and the weight of every group. Each molecule weighs the same; with balanced
    the weights of R3DEV are scaled so that its total equals the total of U."""
    views = {}
    for b in blocks:
        for i in range(len(b.mids)):
            if take(b, i):
                views[b.metric[i]] = views.get(b.metric[i], 0) + 1
    groups, ws, src = [], [], []
    for b in blocks:
        for i in range(len(b.mids)):
            if not take(b, i):
                continue
            q = training_rows(b, i)
            if q is None:
                continue
            groups.append((b, i, q))
            ws.append(1.0 / views[b.metric[i]])
            src.append(b.name == 'r3dev')
    ws, src = np.array(ws), np.array(src)
    if balanced:
        assert src.any() and not src.all()
        ws[src] *= ws[~src].sum() / ws[src].sum()
    return groups, (ws / ws.mean()).astype(np.float32)


def assemble(blocks, blank, jev, take, balanced=False):
    """DMatrix over the training rows of every molecule for which take(block, i) is true (see plan)."""
    import xgboost as xgb
    groups, ws = plan(blocks, take, balanced)
    Xs, ys = [], []
    for b in blocks:
        sel = [q for c, _, q in groups if c is b]
        if sel:
            q = np.concatenate(sel)
            assert (np.diff(q) > 0).all(), 'rows are not in file order'
            Xs.append(matrix(b, q, blank, jev))
            ys.append(b.y[q])
    X, y = np.vstack(Xs), np.concatenate(ys)
    d = xgb.DMatrix(X, label=y, missing=np.nan)
    d.set_group(np.array([len(q) for _, _, q in groups]))
    d.set_weight(ws)
    return d, len(groups), X.shape


def booster(a, name, train):
    """Trains here, or loads the model that z4_gpu_train.py made from the exported training rows (--boosters, A5)."""
    import xgboost as xgb
    if not a.boosters:
        return train()
    f = Path(a.boosters) / f'{name}.json'
    want = {m['file']: m for m in json.loads((Path(a.boosters) / 'train_receipt.json').read_text())['models']}[f.name]
    assert sha(f) == want['sha256'], f'{f.name} differs from its receipt'
    assert want['rounds'] == a.rounds, f'{f.name} has {want["rounds"]} rounds'
    b = xgb.Booster()
    b.load_model(str(f))
    b.set_param({'device': 'cpu', 'nthread': a.nthread})
    return b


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
    res = {'molecules': 0, 'V39cp_equal': 0, 'V39cq_equal': 0, 'V39cu_equal': 0, 'different': []}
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
                mine = lists_u(b, i, s, lock, prod=True)
                same = mine == ref[v].get(m)
                res[f'{v}_equal'] += same
                if not same and len(res['different']) < 20:
                    res['different'].append([m, v, next((p + 1 for p, (x, y) in enumerate(zip(mine, ref[v].get(m, []))) if x != y), None), len(mine), len(ref[v].get(m, []))])
                rr[v].append(rr_of(mine, t))
            mine = mix_list(b, i, s, 0.0)      # A8: the mix code with weight 0 must give the V39cu lists of stage11_sim.py
            res['V39cu_equal'] += mine == b.base[m]
            if mine != b.base[m] and len(res['different']) < 20:
                res['different'].append([m, 'V39cu', next((p + 1 for p, (x, y) in enumerate(zip(mine, b.base[m])) if x != y), None), len(mine), len(b.base[m])])
            o = np.argsort(b.rk[b.start[i]:b.stop[i]], kind='stable')[:25]
            rr['E5'].append(rr_of([b.key[b.start[i] + j] for j in o], t))
            rr['production'].append(rr_of(b.prod.get(m, []), t))
    if not a.blind:
        res['mrr'] = {k: round(float(np.mean(v)), 4) for k, v in rr.items()}
    res['pass'] = res['V39cp_equal'] == res['V39cq_equal'] == res['V39cu_equal'] == res['molecules']
    return res


def cmd_check_r3dev(a):
    import xgboost as xgb
    b = Block(Path(a.z4), 'r3dev')
    ref = {str(r['molecule_id']): r for r in pl.read_parquet(Z3 / 'zoo_views.parquet').to_dicts()}
    blank, jev = np.array([], dtype=int), ''      # the saved Z3 boosters use all 524 columns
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
            rows.append({'molecule_id': b.mids[i], 'metric_key': b.metric[i], 'cls': b.cls[i], 'fold': k, 'E5': mine['mrr_A0'], 'Z3_locked': mine['mrr_A2'], 'Z3_unlocked': mine['mrr_A2_unlocked'], 'Z3_route': rr_r3dev(b, i, s, 'route'), **{f'Z3_{q}': rr_r3dev(b, i, s, q) for q in MIX}})
        log(step='r3dev_fold', fold=k, views=len(idx))
    T = pl.DataFrame(rows)
    T.write_parquet(Path(a.out) / 'r3dev_z3_oof.parquet')
    return {'views': len(rows), 'views_different': diff, 'max_abs_diff': worst, 'mean': {c: round(float(T[c].mean()), 4) for c in ('E5', *[f'Z3_{q}' for q in MODES])}, 'strong_library': round(float(b.strong.mean()), 4), 'pass': diff == 0 and len(rows) == len(ref)}


def cmd_cv(a):
    import xgboost as xgb
    sets, _, _ = ARMS[a.arm]
    blank, jev = columns(a.arm)
    labels = load_labels(a.labels)
    u, r = open_blocks(a, a.shards)
    train = (u if 'U' in sets else []) + (r if 'R' in sets else [])
    assert not set('NL') & set(jev) or all(b.l2_file.is_file() for b in u + r), 'L2 scores are missing for a block'
    tag = a.arm + ('' if a.share == 1.0 else f'_{int(100 * a.share)}pct')
    rows, lists = [], []
    for k in range(5):
        t = time.time()
        groups, shape = None, (None,)

        def fit():
            nonlocal groups, shape
            d, groups, shape = assemble(train, blank, jev, lambda b, i: b.fold[i] != k and (a.share == 1.0 or b.name == 'r3dev' or fraction(b.mids[i], a.share)), a.arm in BALANCED)
            return xgb.train({**PARAMS, 'device': 'cpu', 'nthread': a.nthread, 'seed': SEEDS[0]}, d, num_boost_round=a.rounds)
        bst = booster(a, f'{tag}_fold{k}', fit)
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
    return {'arm': tag, 'shards': a.shards, 'rounds': a.rounds, 'features': len(A2) - len(blank) + sum({'J': u[0].J.shape[1], 'N': 5, 'L': 10}[e] for e in jev), 'molecules': len(rows)}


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
                         'strong_library': bool(b.strong[i]), 'production': rr_of(b.prod.get(m, []), t), 'E5final': rr_of(b.base[m], t), **{f'Z3_{q}': rr_of(lists_u(b, i, s, q), t) for q in MODES},
                         'V39cp': rr_of(lists_u(b, i, s, 'locked', prod=True), t), 'V39cq': rr_of(lists_u(b, i, s, 'unlocked', prod=True), t)})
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
            q, qr = (U[f'{x}_{lock}'] - U['E5final']).to_numpy(), (R[f'{x}_{lock}'] - R['E5']).to_numpy()
            e[lock].update({'U_delta_vs_E5final': round(float(q.mean()), 4), 'U_ci95_vs_E5final': boot(U['metric_key'].to_list(), q), 'R3DEV_delta_vs_E5': round(float(qr.mean()), 4)})
            e[lock].update(G1=bool(d.mean() >= 0.02 and ci[0] > 0) if lock not in MIX else bool(ci[0] > 0 and q.mean() >= 0.02 and e[lock]['U_ci95_vs_E5final'][0] > 0), G2=bool(dr.mean() >= 0), G3=bool(all(v >= -0.02 for c, v in g3.items() if c in ('class1', 'class2'))),
                           G6=bool(e[lock]['U_ci95_vs_E5final'][0] > 0 and qr.mean() >= 0))
        cmp[x] = e
    rep['arms'] = cmp
    rep['z3_mix'] = {}      # A8.4: the existing ranker in a mix mode, with nothing retrained
    for q in MIX:
        d, dr = (U[f'Z3_{q}'] - U['E5final']).to_numpy(), (R[f'Z3_{q}'] - R['E5']).to_numpy()
        ci = boot(U['metric_key'].to_list(), d)
        rep['z3_mix'][q] = {'U': round(float(U[f'Z3_{q}'].mean()), 4), 'R3DEV': round(float(R[f'Z3_{q}'].mean()), 4), 'U_delta_vs_E5final': round(float(d.mean()), 4), 'U_ci95': ci, 'R3DEV_delta_vs_E5': round(float(dr.mean()), 4),
                            'R3DEV_ci95': boot(R['metric_key'].to_list(), dr), 'pass': bool(ci[0] > 0 and dr.mean() >= 0)}
    best_now = max(('E5final', *[f'Z3_{q}' for q in MODES]), key=lambda c: float(U[c].mean()))
    table = [{'arm': x, 'mode': m, 'U': round(float(U[f'{x}_{m}'].mean()), 4), 'R3DEV': round(float(R[f'{x}_{m}'].mean()), 4), 'gates': all(cmp[x][m][g] for g in ('G1', 'G2', 'G3', 'G6')),
              'U_delta_vs_best_current': round(float((U[f'{x}_{m}'] - U[best_now]).mean()), 4), 'U_ci95_vs_best_current': boot(U['metric_key'].to_list(), (U[f'{x}_{m}'] - U[best_now]).to_numpy())} for x in arms for m in MODES]
    rep['choice_table'] = {'best_current_list_on_U': best_now, 'rows': sorted(table, key=lambda r: -(r['U'] + r['R3DEV']))}
    if 'Z4j' in arms and 'Z4c' in arms:
        d = (U['Z4j_unlocked'] - U['Z4c_unlocked']).to_numpy()
        ci = boot(U['metric_key'].to_list(), d)
        rep['G4_jev'] = {'delta': round(float(d.mean()), 4), 'ci95': ci, 'pass': bool(d.mean() >= 0.005 and ci[0] > 0)}
    for x in ('Z4N', 'Z4L', 'Z4Ne'):      # A3: what the out-of-fold L2 score adds to the same ranker
        if x in arms and 'Z4c' in arms:
            d = (U[f'{x}_unlocked'] - U['Z4c_unlocked']).to_numpy()
            ci = boot(U['metric_key'].to_list(), d)
            rep.setdefault('G5_l2', {})[x] = {'delta_vs_Z4c': round(float(d.mean()), 4), 'ci95': ci, 'pass': bool(d.mean() >= 0.010 and ci[0] > 0)}
    for lean, full in (('Z4e', 'Z4c'), ('Z4be', 'Z4b')):
        if lean in arms and full in arms:
            d = (U[f'{lean}_unlocked'] - U[f'{full}_unlocked']).to_numpy()
            dr = (R[f'{lean}_unlocked'] - R[f'{full}_unlocked']).to_numpy()
            rep.setdefault('evidence_only', {})[lean] = {f'delta_vs_{full}': round(float(d.mean()), 4), 'ci95': boot(U['metric_key'].to_list(), d), 'R3DEV': round(float(dr.mean()), 4), 'prefer': bool(d.mean() >= -0.010),
                                                         'structure_only_features_removed': len(STRUCTURE_ONLY)}
    for p in sorted(out.glob('cv_Z4*_*pct.parquet')):
        c = pl.read_parquet(p).filter(pl.col('set') == 'U')
        rep.setdefault('learning_curve_unlocked', {})[p.stem[3:]] = round(float(c['unlocked'].mean()), 4)
    G = subgroups(a.labels, a.shards_dir, a.shards)
    nn = Path(a.labels).with_name('U_nn.parquet')
    if nn.is_file():      # highest Tanimoto to a training molecule: the hidden test is expected at the low end
        q = pl.read_parquet(nn, columns=['molecule_id', 'nn_all']).with_columns(
            pl.when(pl.col('nn_all') < 0.5).then(pl.lit('gelijkenis < 0,5')).when(pl.col('nn_all') < 0.6).then(pl.lit('gelijkenis 0,5-0,6')).when(pl.col('nn_all') < 0.7).then(pl.lit('gelijkenis 0,6-0,7')).otherwise(pl.lit('gelijkenis >= 0,7')).alias('groep'))
        G = pl.concat([G, q.select('molecule_id', 'groep')])
    G = G.join(U, on='molecule_id', how='inner')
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
    assert a.arm in [c['arm'] for c in json.loads((Path(a.out) / 'choice.json').read_text())['models']], 'only the chosen arms get a final model'
    assert not set('NL') & set(jev) or all(b.l2_file.is_file() for b in u + r), 'L2 scores are missing for a block'
    groups, shape, d = None, (None, None), None
    if not a.boosters:
        d, groups, shape = assemble((u if 'U' in sets else []) + (r if 'R' in sets else []), blank, jev, lambda b, i: True, a.arm in BALANCED)
    o = Path(a.out) / 'final'
    o.mkdir(exist_ok=True)
    fs = []
    for s in SEEDS:
        b = booster(a, f'{a.arm}_final_seed{s}', lambda: xgb.train({**PARAMS, 'device': 'cpu', 'nthread': a.nthread, 'seed': s}, d, num_boost_round=ROUNDS))
        p = o / f'{a.arm}_final_seed{s}.json'
        if a.boosters:
            p.write_bytes((Path(a.boosters) / p.name).read_bytes())      # the file itself, so that its sha256 stays the one of the training receipt
        else:
            b.save_model(str(p))
        fs.append({'file': p.name, 'sha256': sha(p), 'features_used': used_features(b, blank)})
        log(step='final', seed=s)
    (o / f'features_{a.arm}.json').write_text(json.dumps({'A2': A2, 'blanked_in_training': [A2[i] for i in blank], 'jev': jev}, indent=0) + '\n')
    return {'arm': a.arm, 'groups': groups, 'rows': shape[0], 'columns': shape[1], 'blanked': len(blank), 'models': fs}


def cmd_export(a):
    """The training rows of shards 0-34 and R3DEV, with the groups and weights of every fit, for z4_gpu_train.py. No row of a held-out fold is
    marked for training; the scoring of held-out molecules stays here (cv --boosters)."""
    u, r = open_blocks(a, a.shards)
    o = Path(a.out) / 'export'
    o.mkdir(exist_ok=True)
    blocks, all_groups = u + r, []
    for b in blocks:
        all_groups += [(b, i, q) for i in range(len(b.mids)) for q in [training_rows(b, i)] if q is not None]
    at = {(b.name, i): n for n, (b, i, _) in enumerate(all_groups)}
    sizes = np.array([len(q) for _, _, q in all_groups])
    n = int(sizes.sum())
    X = np.lib.format.open_memmap(o / 'X.npy', mode='w+', dtype=np.float32, shape=(n, len(A2)))
    J, L, y, c = np.empty((n, u[0].J.shape[1]), np.float32), np.empty((n, 10), np.float32), np.empty(n, np.float32), 0
    for b in blocks:
        q = np.concatenate([g[2] for g in all_groups if g[0] is b])
        X[c:c + len(q)], J[c:c + len(q)], L[c:c + len(q)], y[c:c + len(q)] = b.X[q], b.J[q], b.L[q], b.y[q]
        c += len(q)
    X.flush()
    assert c == n
    np.save(o / 'J.npy', J), np.save(o / 'L.npy', L), np.save(o / 'y.npy', y), np.save(o / 'sizes.npy', sizes)
    plans = {}
    for name, bl, bal in (('U', u, False), ('UR', u + r, False), ('UR_balanced', u + r, True)):
        for k in (0, 1, 2, 3, 4, 'final'):
            g, w = plan(bl, lambda b, i: b.fold[i] != k if k != 'final' else True, bal)
            plans[f'{name}_{k}_g'], plans[f'{name}_{k}_w'] = np.array([at[b.name, i] for b, i, _ in g]), w
    np.savez(o / 'plans.npz', **plans)
    arms = {x: {'plan': 'U' if ARMS[x][0] == ('U',) else 'UR_balanced' if x in BALANCED else 'UR', 'blank': [int(i) for i in columns(x)[0]], 'extra': columns(x)[1]} for x in ARMS}
    files = {f.name: sha(f) for f in sorted(o.glob('*.np[yz]'))}
    (o / 'spec.json').write_text(json.dumps({'arms': arms, 'params': PARAMS, 'rounds': ROUNDS, 'seeds': SEEDS, 'shards': a.shards, 'code_sha256': sha(__file__), 'files': files}, indent=1) + '\n')
    return {'rows': n, 'groups': len(sizes), 'without_L2': int(np.isnan(L[:, 0]).sum()), 'files': files, 'folds': {k: len(v) for k, v in plans.items() if k.endswith('_g')}}


def cmd_choose(a):
    """The choice rules of the preregistration (A1.5, A2, A3, A4, A6) applied to report.json, without any manual step. Writes choice.json once."""
    out = Path(a.out)
    f = out / 'choice.json'
    assert not f.exists(), 'the choice is frozen'
    rep = json.loads((out / 'report.json').read_text())['result']
    row = {(r['arm'], r['mode']): r for r in rep['choice_table']['rows']}
    u = lambda x: rep['mrr_U'][f'{x}_unlocked']
    lean = lambda full, less, loss: less if u(less) >= u(full) - loss else full
    total = lambda r: 0.5 * r['U'] + 0.5 * r['R3DEV']

    def best(arms):
        """Highest 0.5 U + 0.5 R3DEV over the (arm, mode) pairs that pass G1, G2, G3 and G6; within 0.003 the order of arms, then mix30, mix50, route, locked, unlocked."""
        c = [(x, m) for x in arms for m in (*MIX, 'route', 'locked', 'unlocked') if row[x, m]['gates']]
        if not c:
            return None
        top = max(total(row[k]) for k in c)
        return next(k for k in c if total(row[k]) >= top - 0.003)
    plain = [lean('Z4b', 'Z4be', 0.010), lean('Z4c', 'Z4e', 0.010)] + (['Z4j'] if rep.get('G4_jev', {}).get('pass') else [])
    G5 = rep.get('G5_l2', {})
    l2 = None
    if {'Z4L', 'Z4N', 'Z4Ne'} <= set(G5):
        l2 = lean('Z4L', 'Z4N', 0.005)
        l2 = lean('Z4N', 'Z4Ne', 0.010) if l2 == 'Z4N' else l2
    models = []
    for kind, arms in (('zonder L2', plain), ('met L2', [l2] if l2 and G5[l2]['pass'] else [])):
        k = best(arms) if arms else None
        if k:
            models.append({'kind': kind, 'arm': k[0], 'mode': k[1], 'U': row[k]['U'], 'R3DEV': row[k]['R3DEV']})
    ok = [q for q in MIX if rep['z3_mix'][q]['pass']]
    z3 = max(ok, key=lambda q: total(rep['z3_mix'][q]), default=None)
    res = {'z3_mix': z3 and {'mode': z3, **rep['z3_mix'][z3]}, 'candidates_without_L2': plain, 'L2_arm': l2 or 'not measured', 'L2_arm_passes_G5': bool(l2 and G5[l2]['pass']), 'models': models}
    f.write_text(json.dumps(res, indent=1) + '\n')
    return res


def fpval_class(ik14):
    """The FPNet v7 split class of a molecule: 0, 1, 2 = held out, 99 = exclusion list."""
    k = int.from_bytes(hashlib.sha256((ik14 + 'fpval').encode()).digest()[:8], 'big') % 100
    return k if k <= 2 else 99


def load_final(out, arm, nthread):
    """The three final boosters of an arm. Their sha256 must equal the receipt of the final training: frozen."""
    import xgboost as xgb
    bst = []
    for m in json.loads((out / f'final_{arm}.json').read_text())['result']['models']:
        p = out / 'final' / m['file']
        assert sha(p) == m['sha256'], f'{p.name} changed after the final training'
        b = xgb.Booster()
        b.load_model(str(p))
        b.set_param({'device': 'cpu', 'nthread': nthread})
        bst.append(b)
    assert len(bst) == len(SEEDS)
    return bst


def read_once(a, mark, groups, rule):
    """One read of a set that no model and no choice has seen, with the frozen models of choice.json (at most two, A3)."""
    out = Path(a.out)
    mark = out / mark
    assert not mark.exists(), f'{mark.name} exists: this set has been read already'
    chosen = json.loads((out / 'choice.json').read_text())
    choice = chosen['models']
    assert len(choice) <= 2 and (choice or chosen.get('z3_mix'))
    frozen = {c['arm']: (load_final(out, c['arm'], a.nthread), *columns(c['arm'])) for c in choice}      # before any label is read
    extra = {}
    for e in a.extra:
        n, _, f = e.partition('=')
        extra[n] = {str(m): list(k) for m, k in pl.read_parquet(f).select('molecule_id', 'keys').iter_rows()}
    u, _ = open_blocks(a, a.shards, r3dev=False)
    assert all(b.base for b in u), 'the V39cu lists are missing: stage11_sim.py lists'
    for c in choice:
        if 'N' in ARMS[c['arm']][1] or 'L' in ARMS[c['arm']][1]:
            assert all(b.l2_file.is_file() for b in u), 'L2 scores are missing'
    labels = load_labels(a.labels)
    T = baselines_u(a, a.shards, labels)
    rows, lists = {m: {'molecule_id': m} for b in u for m in b.mids}, []
    for arm, (bst, blank, jev) in frozen.items():
        for b in u:
            for i, s in predict(bst, b, blank, jev, list(range(len(b.mids)))).items():
                m, t = b.mids[i], truth_keys(b, i, labels)
                for q in MODES:
                    L = lists_u(b, i, s, q)
                    rows[m][f'{arm}_{q}'] = rr_of(L, t)
                    lists.append({'molecule_id': m, 'arm': arm, 'mode': q, 'keys': L})
    for n, v in extra.items():
        for b in u:
            for i, m in enumerate(b.mids):
                rows[m][n] = rr_of(v[m], truth_keys(b, i, labels)) if m in v else None
    T = T.join(pl.DataFrame(list(rows.values()), infer_schema_length=None), on='molecule_id', how='left')
    T = T.join(pl.read_parquet(a.labels), on='molecule_id', how='left', suffix='_label')
    rep = {'models': choice, 'sets': {}}
    for name, S in groups(T):
        val = ['E5', 'E5final', 'production', 'V39cp', 'V39cq', *[f'Z3_{q}' for q in MODES], *[f'{x}_{q}' for x in frozen for q in MODES], *[n for n in extra if S[n].null_count() == 0]]
        r = {'molecules': S.height, 'mrr': {c: round(float(S[c].mean()), 4) for c in val}, 'top1': {c: round(float((S[c] == 1.0).mean()), 4) for c in val}, 'missing': {n: S[n].null_count() for n in extra}}
        pairs = [(f"{c['arm']}_{c['mode']}", ref) for c in choice for ref in (f"Z3_{c['mode']}", 'E5final')] + [('E5final', 'production'), ('V39cq', 'V39cp')] + [(f'Z3_{q}', 'E5final') for q in MODES] + [(f'Z3_{q}', 'production') for q in MIX]
        pairs += [(n, ref) for n in extra if n in val for ref in ('production', 'E5final')] + [(f"{c['arm']}_{c['mode']}", n) for c in choice for n in extra if n in val]
        for c, ref in pairs:
            d = (S[c] - S[ref]).to_numpy()
            r[f'{c} - {ref}'] = {'mean': round(float(d.mean()), 4), 'ci95': boot(S['metric_key'].to_list(), d)}
        rep['sets'][name] = r
    first = rep['sets'][groups(T)[0][0]]
    rep['verdict'] = {c['arm']: {'mode': c['mode'], 'vs_Z3': first[f"{c['arm']}_{c['mode']} - Z3_{c['mode']}"], 'vs_E5final': first[f"{c['arm']}_{c['mode']} - E5final"]} for c in choice}
    for v in rep['verdict'].values():
        v['pass'] = rule(v)
    # arms that are not a Z4 model: only a minimum, never a choice
    rep['verdict_other'] = {'V39cu (E5final)': {'vs_production': first['E5final - production'], 'pass': first['E5final - production']['mean'] >= 0},
                            **{f'Z3_{q}': {'vs_production': first[f'Z3_{q} - production'], 'vs_E5final': first[f'Z3_{q} - E5final'], 'pass': min(first[f'Z3_{q} - production']['mean'], first[f'Z3_{q} - E5final']['mean']) >= 0} for q in MIX},
                            **{n: {'vs_production': first[f'{n} - production'], 'vs_E5final': first[f'{n} - E5final'], 'pass': min(first[f'{n} - production']['mean'], first[f'{n} - E5final']['mean']) >= 0} for n in extra if f'{n} - production' in first}}
    T.drop('smiles_truth', 'inchikey14_raw').write_parquet(mark.with_suffix('.parquet'))
    pl.DataFrame(lists).write_parquet(mark.with_name(mark.stem + '_lists.parquet'))
    mark.write_text(json.dumps(rep, indent=1) + '\n')
    return rep


def cmd_veto(a):
    """A4 + A6: set V, natural-product-like and unseen. A frozen model that is worse than Z3 in the same mode, or worse than the V39cu lists, does not go
    into a notebook. V39cu itself needs at least the production lists."""
    a.z4, a.runs = '/dev/shm/testcases15k/z4_V', '/dev/shm/testcases15k/runs/V39cp_v2_V'
    a.labels = str(K / 'testcases15k_20261212/V/V_labels.parquet')
    a.shards = list(range(9))           # A7: shards 00-08, 819 molecules; every shard is a random sample (sha256 order)
    g = lambda T: [(f'alle ({T.height})', T), ('natuurstofscore >= 1', T.filter(pl.col('np_score') >= 1)), ('waarheid in de pool', T.filter(pl.col('in_pool')))]
    return read_once(a, 'veto_read.json', g, lambda v: v['vs_Z3']['mean'] >= 0 and v['vs_E5final']['mean'] >= 0)


def cmd_confirm(a):
    """The one read of shards 35-44 (A1.1). --extra NAME=FILE adds frozen lists of another ranker (parquet: molecule_id, keys = ordered cand_keys)."""
    v = Path(a.out) / 'veto_read.json'
    assert a.without_veto or any(x['pass'] for x in json.loads(v.read_text())['verdict'].values()), 'no model passed the veto on V: U-vast stays closed'
    a.shards = list(HOLDOUT)
    g = lambda T: [(f'alle ({T.height})', T), ('klasse 1-2 (door geen enkele ranker gezien)', T.filter(pl.col('inchikey14_raw').map_elements(fpval_class, return_dtype=pl.Int64).is_in([1, 2])))]
    rep = read_once(a, 'confirm_read.json', g, lambda v: v['vs_Z3']['ci95'][0] > 0 and v['vs_E5final']['mean'] > 0)
    veto = json.loads(v.read_text())['verdict'] if v.exists() else {}
    for arm, x in rep['verdict'].items():
        x['veto_V_pass'] = veto.get(arm, {}).get('pass')
        x['go'] = bool(x['pass'] and x['veto_V_pass'] is not False)
    (Path(a.out) / 'confirm_read.json').write_text(json.dumps(rep, indent=1) + '\n')
    return rep


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('cmd', choices=['check-lists', 'check-r3dev', 'export', 'cv', 'report', 'choose', 'final', 'veto', 'confirm'])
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
    ap.add_argument('--boosters', default='', help='cv, final: directory with the models of z4_gpu_train.py and train_receipt.json; nothing is trained here')
    ap.add_argument('--blind', action='store_true', help='check-lists: parity only, no score (set V before its one read)')
    ap.add_argument('--without-veto', action='store_true', help='confirm: only after the clock time of A6 (19:00Z) when V is not ready')
    ap.add_argument('--extra', action='append', default=[], help='veto, confirm: NAME=lists.parquet of another frozen ranker (molecule_id, keys)')
    a = ap.parse_args()
    s = []
    for part in a.shards.split(','):
        x, _, y = part.partition('-')
        s += list(range(int(x), int(y or x) + 1))
    a.shards = s
    Path(a.out).mkdir(parents=True, exist_ok=True)
    res = {'check-lists': cmd_check_lists, 'check-r3dev': cmd_check_r3dev, 'export': cmd_export, 'cv': cmd_cv, 'report': cmd_report, 'choose': cmd_choose, 'final': cmd_final, 'veto': cmd_veto, 'confirm': cmd_confirm}[a.cmd](a)
    rec = {'cmd': a.cmd, 'utc': datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'), 'code_sha256': sha(__file__)[:16], 'seconds': round(time.time() - T0, 1), 'shards': a.shards, 'result': res}
    name = a.cmd + (f'_{res["arm"]}' if a.cmd in ('cv', 'final') else '')
    (Path(a.out) / f'{name}.json').write_text(json.dumps(rec, indent=1, default=str) + '\n')
    print(json.dumps(rec, indent=1, default=str), flush=True)
    if a.cmd.startswith('check') and not res['pass']:
        sys.exit(3)


if __name__ == '__main__':
    main()
