"""Read-only proof of the own fingerprint models on dev (zcode, 05-12, issue #56). No training, no selection, no holdout.

Everything that touches data uses the frozen contract functions of Codex (runtime_contract on 1038b61): loading, merging
and tensor construction. This module adds only grouping, prediction, same-mass candidate pools, metrics and debug output.
Neutral mass comes from engine2_mass (the production functions, verbatim).
"""
from pathlib import Path
import os, time
import numpy as np

from runtime_contract import (engine2_load_prepared, engine2_row_batch, engine2_merge_peaks, engine2_fp_rows,
                              engine2_candidate_features, ROLE_NAMES)
from recovered_prepare.common import ADDUCTS
from engine2_mass import neutral_mass_index

INPUT = Path(os.environ.get('ENGINE2_INPUT', '/kaggle/input'))
OUTPUT = Path(os.environ.get('ENGINE2_OUTPUT', '/kaggle/working'))
PEAKS = 128


def show(rows, title='', columns=None):
    """Print dicts as an aligned table, without pandas."""
    rows = list(rows)
    if not rows:
        print(title or '', '(leeg)')
        return
    columns = columns or [k for k, v in rows[0].items() if not isinstance(v, (dict, list))]

    def cell(value):
        return '-' if value is None else (f'{value:.4f}' if isinstance(value, float) else str(value))
    table = [[cell(r.get(c)) for c in columns] for r in rows]
    widths = [max(len(c), *(len(row[i]) for row in table)) for i, c in enumerate(columns)]
    if title:
        print('\n'+title)
    print('  '.join(c.ljust(w) for c, w in zip(columns, widths)))
    for row in table:
        print('  '.join(v.ljust(w) for v, w in zip(row, widths)))


# ---------------------------------------------------------------- stap A: gegevens
def find_one(name, marker=None):
    """The unique file called `name` under the input root (optionally with `marker` in its path)."""
    hits = [p for p in INPUT.rglob(name) if marker is None or marker in str(p)]
    if len(hits) != 1:
        raise FileNotFoundError(f'expected exactly one {name} under {INPUT} (marker {marker!r}), found {len(hits)}: {hits[:4]}')
    return hits[0]


def data_table(data):
    meta = data['meta']; roles = np.asarray(data['structure_roles']); valid = meta['valid'].astype(bool)
    keys, starts, _ = data['group_index']; iid = np.asarray(meta['iid'])[valid]
    views = np.bincount(iid, minlength=len(roles))
    return {'spectra': int(len(meta['iid'])), 'usable_spectra': int(valid.sum()),
            'identities': int(len(roles)), 'bits': int(data['n_bits']),
            'role_counts': {r: int((roles == i).sum()) for i, r in enumerate(ROLE_NAMES)},
            'spectra_per_role': {r: int((roles[iid] == i).sum()) for i, r in enumerate(ROLE_NAMES)},
            'views_per_identity': {'mean': round(float(views[views > 0].mean()), 2), 'median': float(np.median(views[views > 0])),
                                   'max': int(views.max()), 'identities_without_usable_spectrum': int((views == 0).sum())},
            'view_groups': int(len(keys)), 'views_per_group': {'mean': round(float(np.diff(starts).mean()), 2), 'max': int(np.diff(starts).max()),
                                                                 'share_single_view': round(float((np.diff(starts) == 1).mean()), 3)},
            'mode': {'positive_spectra': int((meta['mode'] > 0)[valid].sum()), 'negative_spectra': int((meta['mode'] < 0)[valid].sum())},
            'peaks_per_spectrum_median': float(np.median((np.asarray(data['intensity'])[:20000] > 0).sum(1)))}


def adduct_table(data):
    """Per adduct: how many usable spectra, and for how many the derived neutral mass lies within 10 ppm of the identity's own mass."""
    meta = data['meta']; valid = meta['valid'].astype(bool); masses = np.asarray(data['masses'], np.float64)
    rows = np.flatnonzero(valid); index = np.asarray(meta['adduct'])[rows].astype(np.int64)
    out = []
    for a, name in enumerate(ADDUCTS):
        sel = rows[index == a]
        if not len(sel):
            continue
        derived = np.array([neutral_mass_index(meta['precursor'][r], name, meta['mode'][r])[0] for r in sel])
        own = masses[np.asarray(meta['iid'])[sel]]
        with np.errstate(invalid='ignore', divide='ignore'):
            error = np.abs(derived-own)/own*1e6
        finite = np.isfinite(error)
        out.append({'adduct': name, 'index': a, 'spectra': int(len(sel)),
                    'share_within_10ppm': round(float((error[finite] <= 10).mean()), 4) if finite.any() else None,
                    'median_abs_ppm': round(float(np.median(error[finite])), 3) if finite.any() else None,
                    'p90_abs_ppm': round(float(np.quantile(error[finite], .9)), 2) if finite.any() else None,
                    'no_derivable_mass': int((~finite).sum())})
    return out


def pool_sizes(data, ppm, min_da):
    """For every identity: how many other prepared identities lie in its mass window. The truth is always present here."""
    masses = np.asarray(data['masses'], np.float64); order = np.argsort(masses, kind='stable'); sorted_mass = masses[order]
    tol = np.maximum(min_da, ppm*1e-6*np.abs(masses))
    count = np.searchsorted(sorted_mass, masses+tol, 'right') - np.searchsorted(sorted_mass, masses-tol, 'left') - 1
    edges = [(0, 0), (1, 1), (2, 2), (3, 5), (6, 20), (21, 10**9)]
    labels = ['0', '1', '2', '3-5', '6-20', 'meer dan 20']
    table = {}
    for i, role in enumerate(ROLE_NAMES):
        c = count[np.asarray(data['structure_roles']) == i]
        if len(c):
            table[role] = {'identities': int(len(c)), 'mean_others': round(float(c.mean()), 2),
                           'share_with_at_least_2_candidates': round(float((c >= 1).mean()), 4),
                           'distribution': {labels[k]: round(float(((c >= lo) & (c <= hi)).mean()), 4) for k, (lo, hi) in enumerate(edges)}}
    return {'window_ppm': ppm, 'minimum_da': min_da, 'roles': table}


# ---------------------------------------------------------------- stap B: groepen en voorspellingen
def build_groups(data):
    """One group per (identity, adduct, instrument, mode): the unit on which inference will hand over one list."""
    keys, starts, order = data['group_index']; meta = data['meta']
    rows = [order[starts[i]:starts[i+1]] for i in range(len(keys))]
    first = np.array([r[0] for r in rows])
    groups = {'rows': rows, 'iid': np.asarray(meta['iid'])[first].astype(np.int64), 'adduct': np.asarray(meta['adduct'])[first],
              'instrument': np.asarray(meta['instrument'])[first], 'mode': np.asarray(meta['mode'])[first].astype(np.float64),
              'precursor': np.asarray(meta['precursor'])[first].astype(np.float64), 'views': np.array([len(r) for r in rows])}
    groups['role'] = np.asarray(data['structure_roles'])[groups['iid']]
    groups['mass'] = np.array([neutral_mass_index(p, ADDUCTS[int(a)], m)[0] for p, a, m in zip(groups['precursor'], groups['adduct'], groups['mode'])])
    return groups


def select_groups(groups, role, max_groups, seed):
    """Groups of one role with a derivable mass; a deterministic subsample if there are more than `max_groups`."""
    wanted = ROLE_NAMES.index(role)
    candidates = np.flatnonzero((groups['role'] == wanted) & np.isfinite(groups['mass']))
    if len(candidates) > max_groups:
        candidates = np.sort(np.random.default_rng(seed).choice(candidates, max_groups, replace=False))
    return candidates


def merged_inputs(data, rows_list, max_views):
    """Merged spectrum per group: first view plus at most three group members, through the training's own merge function."""
    mz = np.zeros((len(rows_list), PEAKS), np.float32); intensity = np.zeros_like(mz); energy = np.zeros(len(rows_list), np.float32)
    for j, r in enumerate(rows_list):
        selected = np.asarray(r[:max_views]); precursor = float(data['meta']['precursor'][selected[0]])
        if len(selected) > 1:
            m, v = engine2_merge_peaks([np.asarray(data['mz'][x]) for x in selected], [np.asarray(data['intensity'][x]) for x in selected], precursor)
        else:
            m, v = np.asarray(data['mz'][selected[0]]), np.asarray(data['intensity'][selected[0]])
        mz[j, :len(m)] = m; intensity[j, :len(v)] = v; energy[j] = np.asarray(data['meta']['energy'])[selected].mean()
    import torch
    return torch.from_numpy(mz), torch.from_numpy(intensity), torch.from_numpy(energy)


def predict(model, data, rows_list, kind, batch=32, nopeaks=False, max_views=4):
    """Logits per group. kind 'first': first view; 'mean': mean of logits over at most max_views views; 'merged': merged spectrum."""
    import torch
    model.eval()
    if kind == 'mean':
        flat = np.concatenate([np.asarray(r[:max_views]) for r in rows_list])
        owner = np.concatenate([np.full(min(len(r), max_views), g) for g, r in enumerate(rows_list)])
    else:
        flat = np.concatenate([np.asarray(r[:1]) for r in rows_list]); owner = np.arange(len(rows_list))
    out = np.empty((len(flat), data['n_bits']), np.float32)
    with torch.inference_mode():
        for start in range(0, len(flat), batch):
            args = list(engine2_row_batch(data, flat[start:start+batch], 'cpu'))
            if kind == 'merged':
                args[0], args[1], args[6] = merged_inputs(data, [rows_list[g] for g in owner[start:start+batch]], max_views)
                args[2] = args[1] <= 0
            if nopeaks:
                args[0] = args[0]*0; args[1] = args[1]*0; args[2] = args[2] | (args[1] == 0)
            out[start:start+batch] = model(*args).numpy()
    if kind == 'mean':
        total = np.zeros((len(rows_list), data['n_bits']), np.float64)
        np.add.at(total, owner, out)
        return (total/np.bincount(owner, minlength=len(rows_list))[:, None]).astype(np.float32)
    return out


# ---------------------------------------------------------------- stap B: kandidaten, rangschikking, maten
def rank_groups(data, groups, selected, probs, ppm, min_da):
    """Rank the group's own identity among all prepared identities in the mass window, by the contract's LLR and log-likelihood.
    Ties go to the lowest identity index, which is metric-key order. The truth missing from the window is recorded, not hidden."""
    masses = np.asarray(data['masses'], np.float64); order = np.argsort(masses, kind='stable'); sorted_mass = masses[order]
    prior = np.asarray(data['bit_prior'], np.float64)
    n = len(selected); rank_llr = np.full(n, np.nan); rank_ll = np.full(n, np.nan); n_cand = np.zeros(n, np.int64); in_pool = np.zeros(n, bool)
    for j, g in enumerate(selected):
        query = groups['mass'][g]; tol = max(min_da, ppm*1e-6*abs(query))
        cands = order[np.searchsorted(sorted_mass, query-tol, 'left'):np.searchsorted(sorted_mass, query+tol, 'right')]
        n_cand[j] = len(cands)
        if not len(cands):
            continue
        p = np.clip(np.asarray(probs[j], np.float64), 1e-5, 1-1e-5)
        features = engine2_candidate_features(p, p, engine2_fp_rows(data, cands), masses[cands], query, prior)
        where = np.flatnonzero(cands == groups['iid'][g])
        if not len(where):
            continue
        in_pool[j] = True; t = int(where[0])
        for column, ranks in ((4, rank_llr), (2, rank_ll)):
            score = features[:, column].astype(np.float64)
            ranks[j] = 1 + int((score > score[t]).sum()) + int(((score == score[t]) & (cands < cands[t])).sum())
    return {'rank_llr': rank_llr, 'rank_ll': rank_ll, 'n_cand': n_cand, 'truth_in_pool': in_pool}


def rank_metrics(rank, n_cand, min_n=2):
    ok = np.isfinite(rank) & (n_cand >= min_n)
    if not ok.any():
        return {'n': 0}
    r = rank[ok]
    return {'n': int(ok.sum()), 'top1': round(float((r == 1).mean()), 4), 'mrr': round(float((1/r).mean()), 4),
            'recall5': round(float((r <= 5).mean()), 4), 'chance_top1': round(float((1/n_cand[ok]).mean()), 4)}


def by_category(rank, n_cand, labels, names):
    """Top-1 on groups with at least two candidates, per category."""
    ok = np.isfinite(rank) & (n_cand >= 2)
    out = {}
    for code, count in zip(*np.unique(labels[ok], return_counts=True)):
        out[str(names[int(code)])] = {'n': int(count), 'top1': round(float((rank[ok][labels[ok] == code] == 1).mean()), 4)}
    return dict(sorted(out.items(), key=lambda item: -item[1]['n']))


def bootstrap_delta(a, b, n_cand, iid, n_boot=2000, seed=20261205):
    """Mean of (a top-1 minus b top-1) over groups with at least two candidates, with a 90 % interval from resampling identities."""
    ok = np.isfinite(a) & np.isfinite(b) & (n_cand >= 2)
    if not ok.any():
        return {'n': 0}
    delta = (a[ok] == 1).astype(np.float64) - (b[ok] == 1).astype(np.float64)
    identities, inverse = np.unique(np.asarray(iid)[ok], return_inverse=True)
    total = np.bincount(inverse, weights=delta); count = np.bincount(inverse)
    draws = np.random.default_rng(seed).integers(0, len(identities), (n_boot, len(identities)))
    samples = total[draws].sum(1)/count[draws].sum(1)
    return {'n': int(ok.sum()), 'identities': int(len(identities)), 'delta_top1': round(float(delta.mean()), 4),
            'lo90': round(float(np.quantile(samples, .05)), 4), 'hi90': round(float(np.quantile(samples, .95)), 4)}


def bit_metrics(probs, truth, prior):
    """Fingerprint prediction quality on its own: loss against the prior-only level, precision of the highest bits, average precision."""
    p = np.clip(np.asarray(probs, np.float64), 1e-5, 1-1e-5); t = np.asarray(truth, np.float64)
    q = np.clip(np.asarray(prior, np.float64), 1e-5, 1-1e-5)
    if q.ndim == 1:                       # the bit prior arrives as one vector; broadcast against the per-group probabilities
        q = np.broadcast_to(q, p.shape)
    out = {'bce': round(float(-(t*np.log(p)+(1-t)*np.log1p(-p)).mean()), 5),
           'bce_prior_only': round(float(-(t*np.log(q)+(1-t)*np.log1p(-q)).mean()), 5)}
    for k in (20, 50):
        kk = min(k, p.shape[1])          # the fingerprint may have fewer than 50 bits
        out[f'precision_top{kk}'] = round(float(np.take_along_axis(t, np.argpartition(-p, kk-1, axis=1)[:, :kk], 1).mean()), 4)
        out[f'precision_top{kk}_prior_only'] = round(float(np.take_along_axis(t, np.argpartition(-q, kk-1, axis=1)[:, :kk], 1).mean()), 4)
    ap, ap_prior = [], []
    for b in range(p.shape[1]):                       # average precision per bit: rank the groups by that bit's probability
        positives = t[:, b].sum()
        if positives < 5:
            continue
        order = np.argsort(-p[:, b], kind='stable')
        hits = np.cumsum(t[order, b])
        ap.append(float((hits/np.arange(1, p.shape[0]+1) * t[order, b]).sum()/positives))
        ap_prior.append(float(positives/p.shape[0]))
    out.update(bits_with_5_positives=len(ap), mean_average_precision=round(float(np.mean(ap)), 4) if ap else None,
               mean_average_precision_prior_only=round(float(np.mean(ap_prior)), 4) if ap_prior else None)
    return out


def calibration(probs, truth, bins=10):
    """Expected calibration error: are predicted chances also observed frequencies?"""
    p = np.asarray(probs, np.float64).ravel(); t = np.asarray(truth, np.float64).ravel()
    which = np.minimum((p*bins).astype(int), bins-1)
    n = np.bincount(which, minlength=bins).astype(np.float64)
    sum_p = np.bincount(which, weights=p, minlength=bins); sum_t = np.bincount(which, weights=t, minlength=bins)
    with np.errstate(invalid='ignore', divide='ignore'):
        mean_p, mean_t = sum_p/n, sum_t/n
        ece = float(np.nansum(n/n.sum()*np.abs(mean_t-mean_p)))
    return {'ece': round(ece, 4), 'bins': [{'from': round(i/bins, 1), 'n': int(n[i]), 'predicted': round(float(mean_p[i]), 4) if n[i] else None,
                                             'observed': round(float(mean_t[i]), 4) if n[i] else None} for i in range(bins)]}


def debug_example(data, groups, selected, j, predictor_probs, main='S1', ppm=10., min_da=.003, top=10):
    """One group with its candidates and every predictor's score, for reading by hand."""
    structures = data['structures']; masses = np.asarray(data['masses'], np.float64)
    order = np.argsort(masses, kind='stable'); sorted_mass = masses[order]
    g = int(selected[j]); query = groups['mass'][g]; tol = max(min_da, ppm*1e-6*abs(query))
    cands = order[np.searchsorted(sorted_mass, query-tol, 'left'):np.searchsorted(sorted_mass, query+tol, 'right')]
    prior = np.asarray(data['bit_prior'], np.float64); truth_id = int(groups['iid'][g])
    bits_of_candidates = engine2_fp_rows(data, cands) if len(cands) else None
    score, rank = {}, {}
    for name, probs in predictor_probs.items():
        p = np.clip(np.asarray(probs[j], np.float64), 1e-5, 1-1e-5)
        f = engine2_candidate_features(p, p, bits_of_candidates, masses[cands], query, prior)
        score[name] = f[:, 4].astype(np.float64)                       # the contract's prior-corrected log-likelihood
        listing = np.lexsort((cands, -score[name]))                     # score descending, ties to the lowest identity index
        rank[name] = np.empty(len(cands), np.int64); rank[name][listing] = np.arange(1, len(cands)+1)
    where = np.flatnonzero(cands == truth_id); position = int(where[0]) if len(where) else -1
    record = structures.row(truth_id, named=True)
    shown = sorted(range(len(cands)), key=lambda i: rank[main][i])[:top]
    p_main = np.clip(np.asarray(predictor_probs[main][j], np.float64), 1e-5, 1-1e-5); truth_bits = engine2_fp_rows(data, [truth_id])[0]
    absent = np.flatnonzero(truth_bits == 0); present = np.flatnonzero(truth_bits == 1)
    return {'metric_key': record['metric_key'], 'smiles': record['smiles'], 'adduct': ADDUCTS[int(groups['adduct'][g])],
            'instrument': int(groups['instrument'][g]), 'views': int(groups['views'][g]), 'n_candidates': int(len(cands)),
            'truth_in_window': position >= 0, 'rank_by_predictor': {name: int(rank[name][position]) if position >= 0 else None for name in rank},
            'candidates': [dict(rank_of_main=int(rank[main][i]), is_truth=bool(cands[i] == truth_id), abs_ppm=round(float(abs(masses[cands[i]]-query)/query*1e6), 2),
                                metric_key=structures.row(int(cands[i]), named=True)['metric_key'], smiles=structures.row(int(cands[i]), named=True)['smiles'],
                                **{name: round(float(score[name][i]), 4) for name in score}) for i in shown],
            'bits_predicted_but_absent': [{'bit': int(b), 'chance': round(float(p_main[b]), 3)} for b in absent[np.argsort(-p_main[absent])[:10]] if p_main[b] > .5],
            'bits_present_but_missed': [{'bit': int(b), 'chance': round(float(p_main[b]), 3)} for b in present[np.argsort(p_main[present])[:10]] if p_main[b] < .5]}
