"""Features and final order of the dj_slag reranker. The same module is used for training and inside the notebook."""
import numpy as np
import polars as pl

TOP, SHIELD = 250, 0.70
ENC = 'cas' + '9'   # column prefix of the own dual encoder
# signal -> sign: after multiplication a higher value always means more evidence for the candidate
SIGNALS = {'_e5': 1, '_zP': 1, '_zB': 1, '_zS': 1, '_zR4b': 1, '_zR4s': 1, 'pop_e1': 1, 'baseline': 1, 'fp_mlp': 1, 'cut_intensity_coverage': 1, 'cut_match_precision': 1, 'v2_int12w': 1,
           'v2_precision': 1, 'loss_intensity_coverage': 1, ENC + '_bi': 1, ENC + '_jepa': 1, 'f_mass_pen': -1, 'f_adduct_pen': -1, 'f_loss_support': 1, 'f_frag_cov': 1, 'f_bond_energy': 1, 'ums': 1}
JEV = ['jev_model', 'jev_ion', 'jev_loss', 'jev_contrast', 'jev_for', 'jev_against']
FLAGS = ['coconut', 'analog']


def order(d):
    return d.sort(['molecule_id', '_e5', 'cand_key'], descending=[False, True, False])


def starts(ids):
    ids = np.asarray(ids)
    return np.r_[0, np.flatnonzero(ids[1:] != ids[:-1]) + 1, len(ids)]


def build(d, jev=True):
    """d in order(). Returns X, names, monotone directions, starts, E5 rank (1..), best library value per row's list."""
    st = starts(d['molecule_id'].to_numpy())
    n = d.height
    rank = np.concatenate([np.arange(1, b - a + 1) for a, b in zip(st[:-1], st[1:])])
    cols, names, mono = [], [], []
    for c in list(SIGNALS) + ['mass_error_ppm'] + (JEV if jev else []):
        x = d[c].cast(pl.Float64).to_numpy().astype(float)
        x = -np.abs(x) if c == 'mass_error_ppm' else x * SIGNALS.get(c, 1)
        z, gap = np.full(n, np.nan), np.full(n, np.nan)
        for a, b in zip(st[:-1], st[1:]):
            v = x[a:b]
            k = np.isfinite(v)
            if k.any():
                sd = v[k].std()
                z[a:b][k] = (v[k] - v[k].mean()) / sd if sd > 1e-9 else 0.0
                gap[a:b] = v[k].max() - v
        cols += [z, gap]
        names += [f'z_{c}', f'gap_{c}']
        mono += [1, -1]
    for c in FLAGS:
        cols.append(d[c].cast(pl.Float64).to_numpy())
        names.append(c)
        mono.append(0)
    lib = np.maximum.reduce([np.nan_to_num(d[c].cast(pl.Float64).to_numpy()) for c in ('library', 'emax', 'dmax')])
    libmax = np.concatenate([np.full(b - a, lib[a:b].max()) for a, b in zip(st[:-1], st[1:])])
    return np.stack(cols, 1).astype(np.float32), names, mono, st, rank, libmax


def prior(rank, beta):
    return -beta * np.log(np.asarray(rank, float))


def final_order(st, score, libmax, shield):
    """Row numbers per molecule: E5 place 1 stays; a library hit keeps the whole E5 order; the rest follows the score."""
    out = []
    for a, b in zip(st[:-1], st[1:]):
        out.append(np.arange(a, b) if b - a <= 2 or libmax[a] >= shield > 0 else np.r_[a, a + 1 + np.argsort(-score[a + 1:b], kind='stable')])
    return out


def direct(orders, st, hit, libmax, shield, limit=0.80):
    """Fixed rule: the best external hit of the same molecule and precursor mass goes to place 2; place 1 and shielded lists stay."""
    out = []
    for p, a, b in zip(orders, st[:-1], st[1:]):
        k = int(np.argmax(hit[a:b])) + a
        if hit[k] >= limit and libmax[a] < shield and p[0] != k:
            p = np.r_[p[0], k, p[1:][p[1:] != k]]
        out.append(p)
    return out
