"""Amendment 1: old column-wise and new row-wise neighbour search give the same similarities and, without ties, the same neighbours."""
import sys, importlib.util, numpy as np, scipy.sparse as sp
def laad(f, n):
    s = importlib.util.spec_from_file_location(n, f); m = importlib.util.module_from_spec(s); sys.modules[n] = m; s.loader.exec_module(m); return m
if __name__ == '__main__':
    import re; src = open('kg_arm_v1.py').read(); d = {'np': np}; exec(src[src.index('def top('):src.index("def buren(")], d); new = laad('kg_arm.py', 'kg_new'); rng = np.random.default_rng(1)
    L = sp.random(20000, 4000, density=.02, format='csr', dtype=np.float32, random_state=2); L = sp.diags(1/np.maximum(np.sqrt(np.asarray(L.multiply(L).sum(1)).ravel()), 1e-9)).astype(np.float32)@L; L = L.tocsr(); ok = rng.random(20000) > .1; rows = rng.choice(np.flatnonzero(ok), 600, replace=False)
    for self_, k in ((True, 5), (False, 20)):
        a, s = d['top'](L, ok, L[rows], k, rows if self_ else None); b, t = new.top(L, ok, L, rows, k, self_); print('zelf weg' if self_ else 'zoek', 'grootste verschil', float(np.abs(s-t).max()), 'zelfde buren', float((a == b).mean())); assert np.abs(s-t).max() < 1e-5 and (a == b).mean() > .999
