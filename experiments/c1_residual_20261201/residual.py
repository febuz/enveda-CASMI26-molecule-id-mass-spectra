"""Label-free bounded correction; no production driver changes or training imports."""
from __future__ import annotations

import hashlib
import numpy as np
import polars as pl

GROUP = ['mid', 'cls', 'catv', 'cond']


def group_indices(values: np.ndarray):
    """One stable sort, rather than a full candidate scan for every query."""
    order = np.argsort(values, kind='stable')
    boundaries = np.flatnonzero(values[order][1:] != values[order][:-1]) + 1
    return np.split(order, boundaries) if len(order) else []


def identity_fold(key: str, folds: int = 5) -> int:
    return int.from_bytes(hashlib.sha256(('C1-20261201:' + key).encode()).digest()[:8], 'big') % folds


def attach_sidecar(panel: pl.DataFrame, sidecar: pl.DataFrame, source_sha: str) -> pl.DataFrame:
    """Reject reordered, truncated, or stale data before any filtering/selection."""
    assert panel.height == sidecar.height, 'Row count mismatch'
    assert sidecar['panel_sha256'].unique().to_list() == [source_sha], 'Panel hash mismatch'
    assert np.array_equal(sidecar['panel_row'].to_numpy(), np.arange(panel.height)), 'Row order mismatch'
    assert panel.select('mid', 'cand_key').equals(sidecar.select('mid', 'cand_key')), 'Ordered key mismatch'
    return panel.with_columns(sidecar['cas9_bi'], sidecar['cas9_jepa'])


def feature_matrix(frame: pl.DataFrame, channels: tuple[str, ...]) -> tuple[np.ndarray, np.ndarray]:
    """Recompute standardized signals within the final pool; preserve missing masks."""
    b = frame['baseline'].to_numpy().astype(float)
    X = np.zeros((frame.height, len(channels) + 2), dtype=np.float64)
    usable = np.ones(frame.height, dtype=bool)
    group_ids = frame['_group'].to_numpy()
    signals = [frame[channel].to_numpy().astype(float) for channel in channels]
    for ii in group_indices(group_ids):
        scale = np.std(b[ii])
        zbase = (b[ii] - np.mean(b[ii])) / (scale + 1e-9)
        X[ii, -2] = zbase
        X[ii, -1] = np.maximum(0, zbase.max() - zbase)
        for j, signal in enumerate(signals):
            v = signal[ii]
            valid = np.isfinite(v)
            usable[ii] &= valid
            if valid.any():
                X[ii[valid], j] = (v[valid] - v[valid].mean()) / (v[valid].std() + 1e-9)
    X[~usable] = 0
    return X, usable


def apply_c1_residual(frame: pl.DataFrame, coefficients: np.ndarray, channels: tuple[str, ...], shuffled: bool = False) -> np.ndarray:
    base = frame['baseline'].to_numpy().astype(float)
    assert np.isfinite(base).all(), 'Nonfinite baseline'
    assert coefficients.shape == (len(channels) + 2,) and np.isfinite(coefficients).all()
    if not np.any(coefficients):
        return base.copy()
    X, usable = feature_matrix(frame, channels)
    if shuffled:
        # Fixed, label-free permutation; baseline features retain their own candidates.
        rng = np.random.default_rng(20261201)
        for ii in group_indices(frame['_group'].to_numpy()):
            ii = ii[usable[ii]]
            X[np.ix_(ii, range(len(channels)))] = X[np.ix_(rng.permutation(ii), range(len(channels)))]
    result = base.copy()
    candidate_keys = frame['cand_key'].to_numpy()
    direct_library = frame['dmax'].fill_null(0.).to_numpy()
    for ii in group_indices(frame['_group'].to_numpy()):
        if np.std(base[ii]) == 0:
            continue
        residual = 0.10 * np.tanh(X[ii] @ coefficients) * np.std(base[ii])
        residual[~usable[ii]] = 0.0
        result[ii] += residual
        # The baseline winner's own dmax controls the lock, not any other candidate.
        first = ii[np.lexsort((candidate_keys[ii], -base[ii]))[0]]
        if direct_library[first] >= 0.7:
            result[first] = base[first]
            movable = ii[(ii != first) & usable[ii]]
            result[movable] = np.minimum(result[movable], np.nextafter(base[first], -np.inf))
    assert np.array_equal(result[~usable], base[~usable])
    return result


def query_metrics(frame: pl.DataFrame, scores: np.ndarray) -> pl.DataFrame:
    assert len(scores) == frame.height and np.isfinite(scores).all()
    return (frame.with_columns(pl.Series('_score', scores))
            .sort(['_group', '_score', 'cand_key'], descending=[False, True, False], maintain_order=True)
            .with_columns(pl.int_range(1, pl.len() + 1).over('_group').alias('_rank'))
            .group_by('_group', maintain_order=True)
            .agg(pl.col('key').first(), pl.col('cls').first(), pl.col('label').any().alias('truth_in_pool'),
                 pl.when(pl.col('label')).then(pl.col('_rank')).otherwise(None).min().alias('rank'))
            .with_columns(pl.when(pl.col('rank') <= 25).then(1 / pl.col('rank')).otherwise(0.).fill_null(0.).alias('rr'),
                          (pl.col('rank') == 1).fill_null(False).alias('top1'),
                          (pl.col('rank') <= 25).fill_null(False).alias('recall25')))
