"""Error-correction-inspired purification of a molecule's spectra before any model (owner 21-11: 'like quantum error correction').

The spectra of one molecule and adduct (separate collision energies, merged multi-energy spectra) are redundant measurements of
the same fragment set - like physical qubits encoding one logical qubit. A true fragment is a 'logical bit' that should reappear
in several spectra; electronic noise, contaminant or spurious peaks do not repeat.
QEC-1 (repetition code with majority-style decoding, pre-registered 21-11):
  syndrome  support(peak) = number of spectra of the same molecule+adduct with a peak within max(0.005 Da, 10 ppm)
  decode    keep the peak if support >= 2, or if it is a strong singleton (>= 10% of its spectrum's base peak; energy-specific
            real fragments survive); drop weak singletons
  no code   an adduct group with a single spectrum has no redundancy and passes unchanged (an unprotected qubit)
Pure function on the harness/notebook spectrum dicts (ms2_mzs, ms2_normalized_intensities, adduct, precursor_mz); returns new
dicts, never mutates. Reports the share of removed peaks via `last_stats`.
"""
import numpy as np

last_stats = {'groups_corrected': 0, 'groups_unprotected': 0, 'peaks_in': 0, 'peaks_removed': 0}


def _support(m_all, owners, ppm=10., da=.005):
    """For each peak, the number of distinct spectra that have a peak within tolerance (including its own)."""
    order = np.argsort(m_all); ms, ow = m_all[order], owners[order]; sup = np.zeros(len(ms), int)
    lo = 0
    for i in range(len(ms)):
        tol = max(da, ms[i]*ppm*1e-6)
        while ms[lo] < ms[i]-tol:
            lo += 1
        hi = i
        while hi+1 < len(ms) and ms[hi+1] <= ms[i]+tol:
            hi += 1
        sup[i] = len(set(ow[lo:hi+1].tolist()))
    out = np.empty(len(ms), int); out[order] = sup
    return out


def purify(spectra, strong=.10, min_support=2):
    out = [dict(s) for s in spectra]; groups = {}
    for i, s in enumerate(out):
        groups.setdefault((s.get('adduct'), s.get('ionization_mode')), []).append(i)
    for idx in groups.values():
        n_in = sum(len(out[i]['ms2_mzs']) for i in idx); last_stats['peaks_in'] += n_in
        if len(idx) < 2:
            last_stats['groups_unprotected'] += 1
            continue
        m_all = np.concatenate([np.asarray(out[i]['ms2_mzs'], float) for i in idx]) if n_in else np.zeros(0)
        owners = np.concatenate([np.full(len(out[i]['ms2_mzs']), k) for k, i in enumerate(idx)]) if n_in else np.zeros(0, int)
        sup = _support(m_all, owners) if n_in else np.zeros(0, int); pos = 0
        for i in idx:
            m = np.asarray(out[i]['ms2_mzs'], float); v = np.asarray(out[i]['ms2_normalized_intensities'], float); k = len(m)
            s_ = sup[pos:pos+k]; pos += k
            if k:
                keep = (s_ >= min_support) | (v >= strong*v.max())
                last_stats['peaks_removed'] += int((~keep).sum())
                out[i]['ms2_mzs'], out[i]['ms2_normalized_intensities'] = m[keep].tolist(), v[keep].tolist()
        last_stats['groups_corrected'] += 1
    return out
