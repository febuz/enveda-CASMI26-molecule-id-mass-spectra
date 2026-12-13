"""L2 evaluation helpers: embeddings via the pinned loader, and the two production-style spectral similarities."""
import numpy as np

from runtime_contract import engine2_load_prepared, ROLE_NAMES
from recovered_prepare.common import own_sha
from engine2_mass import neutral_mass_index

SEED = 20261205
PPM, MIN_DA = 10.0, 0.003
MAX_GROUPS = 3000


def embed_search(model, spectra, batch=64):
    """spectra: list of (mz, intensity, precursor). Returns (E [n,512], ok mask); NaN rows for rejected spectra."""
    import torch
    from ums_load_kaggle import clean, valid
    dev = next(model.parameters()).device
    n = len(spectra)
    E = np.full((n, model.embedding_dim), np.nan, np.float32)
    ok = np.array([valid(*s) for s in spectra])
    idx = np.flatnonzero(ok)
    column = model.batch_converter()
    with torch.inference_mode():
        for start in range(0, len(idx), batch):
            ii = idx[start:start + batch]
            b = column([dict(zip(('mz', 'intensity'), clean(spectra[i][0], spectra[i][1])),
                             precursor_mz=float(spectra[i][2])) for i in ii])
            E[ii] = model(b['peaks'].to(dev), b['attention_mask'].to(dev), b['precursor_mz'].to(dev)).float().cpu().numpy()
    return E, ok


def unit(v):
    n = np.linalg.norm(v)
    return v / n if n > 0 else v


def binned_cosine(mz_a, it_a, mz_b, it_b, bin_da=0.1):
    """Production-style binned cosine: finite positive peaks, sqrt intensity, 0.1 Da bins, unit-norm cosine."""
    def bins(mz, it):
        ok = np.isfinite(mz) & np.isfinite(it) & (np.asarray(mz) > 0) & (np.asarray(it) > 0)
        m = np.asarray(mz)[ok]; v = np.sqrt(np.asarray(it)[ok])
        idx = np.floor(m / bin_da).astype(np.int64)
        acc = np.bincount(idx, weights=v)
        return unit(acc)
    a, b = bins(mz_a, it_a), bins(mz_b, it_b)
    n = max(len(a), len(b))
    a = np.pad(a, (0, n - len(a))); b = np.pad(b, (0, n - len(b)))
    return float(a @ b)


def modified_cosine(mz_a, it_a, prec_a, mz_b, it_b, prec_b, tol=0.02, min_matched=4):
    """Greedy one-to-one modified cosine: peaks match at 0 or at the precursor difference; sqrt intensities."""
    def prep(mz, it, prec):
        ok = np.isfinite(mz) & np.isfinite(it) & (np.asarray(mz) > 0) & (np.asarray(it) > 0) & (np.asarray(mz) < prec + 1.5)
        m = np.asarray(mz)[ok]; v = np.sqrt(np.asarray(it)[ok])
        order = np.argsort(-v, kind='stable')
        return m[order], v[order]
    ma, va = prep(mz_a, it_a, prec_a); mb, vb = prep(mz_b, it_b, prec_b)
    if not len(ma) or not len(mb):
        return 0.
    shift = abs(float(prec_a) - float(prec_b))
    used_b = np.zeros(len(mb), bool); score = 0.; matches = 0
    for i in range(len(ma)):
        candidates = np.flatnonzero(~used_b & ((np.abs(mb - ma[i]) <= tol) | (np.abs(mb - ma[i] - shift) <= tol)))
        if len(candidates):
            j = candidates[np.argmax(vb[candidates])]
            used_b[j] = True; score += va[i] * vb[j]; matches += 1
    if matches < min_matched:
        return 0.
    na = np.linalg.norm(va) or 1.; nb = np.linalg.norm(vb) or 1.
    return float(score / (na * nb))


def build_groups(data):
    """One group per (identity, adduct, instrument, mode); identical to the engine-2 proof's definition."""
    keys, starts, order = data['group_index']; meta = data['meta']
    rows = [order[starts[i]:starts[i+1]] for i in range(len(keys))]
    first = np.array([r[0] for r in rows])
    groups = {'rows': rows, 'iid': np.asarray(meta['iid'])[first].astype(np.int64),
              'adduct': np.asarray(meta['adduct'])[first], 'instrument': np.asarray(meta['instrument'])[first],
              'mode': np.asarray(meta['mode'])[first].astype(np.float64),
              'precursor': np.asarray(meta['precursor'])[first].astype(np.float64),
              'views': np.array([len(r) for r in rows])}
    groups['role'] = np.asarray(data['structure_roles'])[groups['iid']]
    from recovered_prepare.common import ADDUCTS
    groups['mass'] = np.array([neutral_mass_index(p, ADDUCTS[int(a)], m)[0]
                               for p, a, m in zip(groups['precursor'], groups['adduct'], groups['mode'])])
    return groups


def select_groups(groups, role, max_groups, seed):
    wanted = ROLE_NAMES.index(role)
    candidates = np.flatnonzero((groups['role'] == wanted) & np.isfinite(groups['mass']))
    if len(candidates) > max_groups:
        candidates = np.sort(np.random.default_rng(seed).choice(candidates, max_groups, replace=False))
    return candidates
