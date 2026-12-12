"""Peak explanation for the case documents (12-12-2026, Claude 0440f7). Logging only: no rule and no ranker feature uses it.

explain_peaks() names the strongest peaks of a spectrum with a sub-formula of a candidate. Two things keep the names sensible:
  * the mass offset of the spectrum: peaks that only one sub-formula fits give the offset (median, in Da); where several fit, the one
    closest to that offset wins, not the one closest to zero;
  * 13C isotope peaks are named as such when a stronger peak sits 1.00335 Da lower and the intensity ratio fits its carbon count."""
import numpy as np

from .rules import ADDUCT_ATOMS, ADDUCTS, E, MASS, V0

C13 = 1.0033548
MAX_TABLE = 4_000_000


def _ions(formula, adduct, limit):
    """(masses, code, elements, counts) of every sub-formula of the ion up to `limit`, sorted by mass; None when it does not apply."""
    if not formula or adduct not in ADDUCT_ATOMS:
        return None
    ion = dict(V0.parse_formula(formula))
    for el, d in ADDUCT_ATOMS[adduct].items():
        ion[el] = ion.get(el, 0) + d
    if any(v < 0 for v in ion.values()):
        return None
    els = sorted([e for e, v in ion.items() if v > 0], key=lambda e: -MASS[e])
    mass, code = np.zeros(1), np.zeros(1, np.int64)
    for el in els:
        k = np.arange(ion[el] + 1)
        mass = (mass[:, None] + MASS[el] * k[None, :]).ravel()
        code = (code[:, None] * (ion[el] + 1) + k[None, :]).ravel()
        keep = mass <= limit
        mass, code = mass[keep], code[keep]
        if mass.size > MAX_TABLE:
            return None
    o = np.argsort(mass)
    return mass[o], code[o], els, ion


def _decode(c, els, ion):
    cnt = {}
    for el in reversed(els):
        c, cnt[el] = divmod(c, ion[el] + 1)
    return cnt


def _unsaturation(cnt):
    return 1 + cnt.get('C', 0) + cnt.get('Si', 0) + (cnt.get('N', 0) + cnt.get('P', 0)) / 2 - sum(cnt.get(e, 0) for e in ('H', 'F', 'Cl', 'Br', 'I', 'Na', 'K')) / 2


def explain_peaks(formula, spectrum, n=10):
    """{m/z: (label, ppm)} for the n strongest peaks that can be named; unexplained peaks are left out."""
    out = {}
    mz, it = np.asarray(spectrum['mzs'], float), np.asarray(spectrum['ints'], float)
    if not mz.size:
        return out
    top = np.argsort(-it)[:n]
    prec = float(spectrum['precursor_mz'])
    tol = lambda x: max(x * 10e-6, 0.002)
    for j in top:
        x = float(mz[j])
        if abs(x - prec) <= 0.5:
            out[x] = ('precursor', (x - prec) / prec * 1e6)
        else:
            for k in (1, 2):
                if abs(x - prec - k * C13) <= 2 * tol(x):
                    out[x] = (f'precursor, isotoop M+{k}', (x - prec - k * C13) / x * 1e6)
    tab = _ions(formula, spectrum['adduct'], float(mz[top].max()) + 2.0)
    if tab is None:
        return out
    mass, code, els, ion = tab
    sign = E if ADDUCTS[spectrum['adduct']]['mode'] == 'positive' else -E
    fits = {}
    for j in top:
        x = float(mz[j])
        if x in out:
            continue
        target = x + sign
        c = []
        for i in range(int(np.searchsorted(mass, target - tol(x))), int(np.searchsorted(mass, target + tol(x), 'right'))):
            cnt = _decode(int(code[i]), els, ion)
            if _unsaturation(cnt) >= -0.5:
                c.append((target - float(mass[i]), cnt))
        fits[x] = c
    iso = {}
    for j in top:                                   # 13C peaks: a stronger peak 1.00335 Da lower, ratio at most 2.5 x 1.1% per carbon
        x = float(mz[j])
        if x in out:
            continue
        for k in np.flatnonzero((np.abs(mz - (x - C13)) <= tol(x)) & (it > it[j])):
            nc = max([c.get('C', 0) for _, c in fits.get(float(mz[k]), [])] or [ion.get('C', 0)])
            if nc and it[j] / it[k] <= 2.5 * 0.011 * nc:
                iso[x] = (f"13C-isotoop van {float(mz[k]):.4f}".replace('.', ','), (x - float(mz[k]) - C13) / x * 1e6)
    single = [c[0][0] for x, c in fits.items() if len(c) == 1 and x not in iso]
    offset = float(np.median(single)) if len(single) >= 2 else 0.0
    for x, c in fits.items():
        if x in iso:
            out[x] = iso[x]
        elif c:
            err, cnt = min(c, key=lambda t: (abs(t[0] - offset), sum(v for e, v in t[1].items() if e not in ('C', 'H'))))
            name = ''.join(f"{e}{cnt[e] if cnt[e] > 1 else ''}" for e in ('C', 'H', *sorted(set(els) - {'C', 'H'})) if cnt.get(e))
            out[x] = (name + ('+' if sign > 0 else '-'), err / x * 1e6)
    return out


def _selftest():
    sp = {'mzs': [109.0766, 109.0454, 137.0717, 110.0798, 316.1830, 154.0979, 110.0491, 163.0922, 109.0890, 317.1863],
          'ints': [1.0, 0.56, 0.11, 0.07, 0.06, 0.06, 0.05, 0.03, 0.02, 0.02], 'precursor_mz': 316.1827, 'adduct': '[M+H]+'}
    r = explain_peaks('C18H22FN3O', sp)
    assert r[109.0766][0] == 'C6H9N2+', r[109.0766]
    assert r[109.0454][0] == 'C7H6F+' and r[137.0717][0] == 'C7H9N2O+'
    assert r[110.0798][0].startswith('13C-isotoop van 109,0766') and r[110.0491][0].startswith('13C-isotoop van 109,0454')
    assert r[316.1830][0] == 'precursor' and r[317.1863][0] == 'precursor, isotoop M+1'
    assert explain_peaks('C8H10N4O2', {'mzs': [100.5], 'ints': [1.0], 'precursor_mz': 195.0877, 'adduct': '[M+H]+'}) == {}
    assert explain_peaks(None, sp)[316.1830][0] == 'precursor'
    print('jev.explain selftest OK')


if __name__ == '__main__':
    _selftest()
