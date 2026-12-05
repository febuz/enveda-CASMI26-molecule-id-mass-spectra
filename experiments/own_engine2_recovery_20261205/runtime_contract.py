"""Shared engine-2 data/view/score contract; no checkpoints or external prepared data."""
from pathlib import Path
import json
import numpy as np
from recovered_prepare.common import own_peaks, own_sha

SCHEMA_VERSION = 1
FEATURE_NAMES = ('tanimoto_single', 'tanimoto_merged', 'loglik_single_mean',
                 'loglik_merged_mean', 'loglik_mean_prior_corrected_mean', 'abs_mass_ppm')
ROLE_NAMES = ('train', 'ranker', 'dev', 'holdout')


def engine2_candidate_features(p_single, p_merged, candidate_bits, candidate_mass, query_mass, bit_prior):
    c = np.asarray(candidate_bits, dtype=np.float64)
    p = np.asarray(p_single, dtype=np.float64)
    q = np.asarray(p_merged, dtype=np.float64)
    prior = np.asarray(bit_prior, dtype=np.float64)
    masses = np.asarray(candidate_mass, dtype=np.float64)
    if c.ndim != 2 or p.shape != q.shape or p.shape != prior.shape or p.shape != (c.shape[1],):
        raise ValueError('fingerprint schema mismatch')
    if masses.shape != (len(c),) or not np.isfinite(query_mass) or query_mass <= 0:
        raise ValueError('mass schema mismatch')
    if not all(np.isfinite(x).all() for x in (c, p, q, prior, masses)):
        raise ValueError('nonfinite candidate/model inputs')
    if not np.isin(c, (0, 1)).all() or any(np.any((x < 0) | (x > 1)) for x in (p, q, prior)):
        raise ValueError('invalid fingerprint bits or probabilities')
    p, q, prior = [np.clip(x, 1e-5, 1-1e-5) for x in (p, q, prior)]
    inter_p, inter_q, size = c @ p, c @ q, c.sum(axis=1)
    tp = inter_p / (p.sum() + size - inter_p + 1e-6)
    tq = inter_q / (q.sum() + size - inter_q + 1e-6)
    lp = (c @ (np.log(p)-np.log1p(-p)) + np.log1p(-p).sum()) / c.shape[1]
    lq = (c @ (np.log(q)-np.log1p(-q)) + np.log1p(-q).sum()) / c.shape[1]
    mean = (p+q)/2
    odds = (np.log(mean)-np.log1p(-mean)) - (np.log(prior)-np.log1p(-prior))
    llr = (c @ odds + (np.log1p(-mean)-np.log1p(-prior)).sum()) / c.shape[1]
    out = np.stack((tp, tq, lp, lq, llr, np.abs(masses-query_mass)/query_mass*1e6), axis=1)
    if not np.isfinite(out).all():
        raise ValueError('nonfinite candidate features')
    return out.astype(np.float32)


candidate_features = engine2_candidate_features


def engine2_merge_peaks(mzs, square_root_intensities, precursor, limit=128):
    """Merge prepared views at 0.01 Da, then apply the same owned peak contract.

    Intensities entering here are already square-root normalized by own_peaks.
    Squaring recovers relative raw intensities; sorting makes sums independent
    of spectrum/list order. Metadata grouping is the caller's responsibility.
    """
    if not np.isfinite(precursor) or precursor <= 0 or limit <= 0:
        raise ValueError('invalid merge precursor or peak limit')
    if not mzs or len(mzs) != len(square_root_intensities):
        raise ValueError('empty or unequal merge view lists')
    if len(mzs) == 1:
        m, v = np.asarray(mzs[0]), np.asarray(square_root_intensities[0])
        good = np.isfinite(m) & np.isfinite(v) & (m > 0) & (v > 0)
        if good.sum() <= limit:
            return m[good].astype(np.float32), v[good].astype(np.float32)
    m = np.concatenate(mzs).astype(np.float64)
    v = np.concatenate(square_root_intensities).astype(np.float64) ** 2
    if m.shape != v.shape:
        raise ValueError('unequal merge peak lengths')
    good = np.isfinite(m) & np.isfinite(v) & (m > 0) & (v > 0)
    m, v = m[good], v[good]
    if not len(m):
        raise ValueError('merge has no usable peaks')
    bins = np.floor(m*100 + .5).astype(np.int64)
    order = np.lexsort((v, m, bins)); m, v, bins = m[order], v[order], bins[order]
    starts = np.r_[0, np.flatnonzero(np.diff(bins))+1]
    total = np.add.reduceat(v, starts)
    merged_mz = np.add.reduceat(m*v, starts) / total
    return own_peaks(merged_mz, total/len(mzs), float(precursor), limit=limit)


def engine2_fp_rows(data, identity_ids):
    ids = np.asarray(identity_ids, dtype=np.int64)
    return np.unpackbits(np.asarray(data['fingerprints'][ids]), axis=1)[:, :data['n_bits']].astype(np.float32)


def engine2_load_prepared(root, verify=True):
    import polars as pl
    root = Path(root)
    receipt = json.loads((root/'preparation_receipt.json').read_text())
    binding = json.loads((root/'source_binding.json').read_text())
    if receipt['status'] != 'PREPARED' or receipt['rdkit'] != '2026.03.3':
        raise ValueError('unsupported preparation receipt')
    if verify:
        for name, digest in receipt['files'].items():
            if Path(name).name != name or own_sha(root/name) != digest:
                raise ValueError('prepared asset hash mismatch: '+name)
    if receipt['raw_train_sha256'] != '9423f90ec08b941a9646b535bf0606183e86ff0c5a297978f5a70693d41bcd98':
        raise ValueError('unexpected competition train input')
    src = Path(__file__).parent/'recovered_prepare'
    for name, digest in binding['source_hashes'].items():
        if Path(name).name != name or own_sha(src/name) != digest:
            raise ValueError('prepared source binding mismatch: '+name)
    d = {'root': root, 'receipt': receipt, 'binding': binding}
    for name in ('mz', 'intensity', 'fingerprints', 'masses', 'structure_roles', 'fp_bits'):
        d[name] = np.load(root/(name+'.npy'), mmap_mode='r', allow_pickle=False)
    with np.load(root/'spectrum_meta.npz', allow_pickle=False) as z:
        d['meta'] = {name: z[name] for name in z.files}
    d['structures'] = pl.read_parquet(root/'structures.parquet')
    d['n_bits'] = len(d['fp_bits'])
    n = len(d['meta']['iid']); ni = len(d['structure_roles'])
    if d['mz'].shape != (n, 128) or d['intensity'].shape != (n, 128):
        raise ValueError('prepared peak array shape mismatch')
    if any(len(x) != n for x in d['meta'].values()) or len(d['fingerprints']) != ni:
        raise ValueError('prepared metadata length mismatch')
    if np.any((d['meta']['iid'] < 0) | (d['meta']['iid'] >= ni)):
        raise ValueError('invalid spectrum identity index')
    if not np.array_equal(d['structures']['iid'].to_numpy(), np.arange(ni)):
        raise ValueError('identity ordering mismatch')
    if d['structures']['metric_key'].n_unique() != ni:
        raise ValueError('identity aliases occur in more than one prepared row')
    if not np.array_equal(d['structures']['role'].to_numpy(), np.asarray(ROLE_NAMES)[d['structure_roles']]):
        raise ValueError('role provenance mismatch')
    valid = np.flatnonzero(d['meta']['valid'])
    ordered = valid[np.argsort(d['meta']['iid'][valid], kind='stable')]
    ids, starts = np.unique(d['meta']['iid'][ordered], return_index=True)
    d['iid_index'] = (ids, np.r_[starts, len(ordered)], ordered)
    d['role_index'] = {r: np.flatnonzero(d['structure_roles'][ids] == r) for r in range(4)}
    group_key = (((d['meta']['iid'].astype(np.int64)*26+d['meta']['adduct'])*5+
                  d['meta']['instrument'])*2+(d['meta']['mode'] > 0))
    order = valid[np.argsort(group_key[valid], kind='stable')]
    keys, starts = np.unique(group_key[order], return_index=True)
    d['group_index'] = (keys, np.r_[starts, len(order)], order)
    d['group_key'] = group_key
    train_ids = np.flatnonzero(d['structure_roles'] == 0)
    count = np.zeros(d['n_bits'], np.float64)
    for offset in range(0, len(train_ids), 2048):
        count += engine2_fp_rows(d, train_ids[offset:offset+2048]).sum(axis=0, dtype=np.float64)
    d['bit_prior'] = np.clip(count/len(train_ids), 1e-5, 1-1e-5).astype(np.float32)
    return d


def engine2_sample_rows(data, role, count, rng):
    r = ROLE_NAMES.index(role) if isinstance(role, str) else int(role)
    positions = data['role_index'][r]
    if not len(positions):
        raise ValueError('role has no usable spectra')
    selected = rng.choice(positions, size=count, replace=True)
    ids, starts, order = data['iid_index']
    offsets = starts[selected] + rng.integers(0, starts[selected+1]-starts[selected])
    return order[offsets]


def engine2_row_batch(data, row_ids, device, merge_probability=0., rng=None):
    import torch
    rng = np.random.default_rng(0) if rng is None else rng
    row_ids = np.asarray(row_ids, dtype=np.int64)
    mz = np.asarray(data['mz'][row_ids]).copy(); it = np.asarray(data['intensity'][row_ids]).copy()
    meta = data['meta']; energy = meta['energy'][row_ids].copy()
    for j, row in enumerate(row_ids):
        if rng.random() >= merge_probability:
            continue
        keys, starts, order = data['group_index']
        ix = np.searchsorted(keys, data['group_key'][row]); peers = order[starts[ix]:starts[ix+1]]
        others = peers[peers != row]
        if not len(others):
            continue
        selected = np.r_[row, rng.choice(others, size=min(3, len(others)), replace=False)]
        if not np.all(meta['iid'][selected] == meta['iid'][row]):
            raise ValueError('cross-identity merge')
        m, v = engine2_merge_peaks(list(data['mz'][selected]), list(data['intensity'][selected]),
                                  float(meta['precursor'][row]))
        mz[j] = 0; it[j] = 0; mz[j, :len(m)] = m; it[j, :len(v)] = v
        energy[j] = meta['energy'][selected].mean()
    tensors = (mz.astype(np.float32), it.astype(np.float32), it <= 0,
               meta['precursor'][row_ids].astype(np.float32), meta['adduct'][row_ids].astype(np.int64),
               meta['instrument'][row_ids].astype(np.int64), energy.astype(np.float32),
               meta['mode'][row_ids].astype(np.float32))
    return tuple(torch.as_tensor(x, device=device) for x in tensors)
