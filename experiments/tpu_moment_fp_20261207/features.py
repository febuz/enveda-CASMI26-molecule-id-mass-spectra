"""Owned fixed spectrum features; precursor-product differences are m/z, not neutral masses."""
import numpy as np


def moment_features(mz, intensity, precursor):
    m = np.asarray(mz, dtype=np.float64)
    v = np.asarray(intensity, dtype=np.float64)
    if m.shape != v.shape or not np.isfinite(precursor) or precursor <= 0:
        raise ValueError('invalid spectrum dimensions or precursor')
    ok = np.isfinite(m) & np.isfinite(v) & (m > 0) & (v > 0) & (m <= precursor+1.5)
    m, v = m[ok], v[ok]
    if not len(m):
        raise ValueError('empty valid spectrum')
    p = v / v.sum()
    r = np.clip(m / precursor, 0, 2)
    mean = float(p @ r)
    var = float(p @ ((r-mean)**2))
    skew = float(np.clip((p @ ((r-mean)**3)) / max(var**1.5, 1e-8), -20, 20))
    kurt = float(np.clip((p @ ((r-mean)**4)) / max(var**2, 1e-8), 0, 100))
    entropy = float(-(p*np.log(p)).sum()/max(np.log(len(p)), 1.0))
    a = np.zeros(1024, np.float32)
    b = np.zeros(1024, np.float32)
    np.add.at(a, np.clip(m.astype(int), 0, 1023), np.sqrt(p))
    np.add.at(b, np.clip((precursor-m).astype(int), 0, 1023), np.sqrt(p))
    a /= max(float(np.linalg.norm(a)), 1e-8)
    b /= max(float(np.linalg.norm(b)), 1e-8)
    extra = np.array([precursor/1000, np.log1p(len(p))/8, mean, var,
                      skew/20, kurt/100, entropy, p.max(),
                      mean*entropy, var*entropy, mean*var,
                      mean*var*entropy], np.float32)
    out = np.concatenate((a, b, extra))
    if not np.isfinite(out).all():
        raise ValueError('nonfinite features')
    return out
