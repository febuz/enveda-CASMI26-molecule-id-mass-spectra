"""JEV rule scores of dj_slag. The same module is used for training and inside the notebook.

A rule = (structure part A, optional contrast part B, signal 1, optional signal 2, 16 weights). A candidate with A and without B gets the weight of
the signal state, one with B and without A gets minus that weight. Signal state: 0 cannot be seen, 1 missing, 2 seen, 3 strong.
"""
import numpy as np
import scipy.sparse as sp

MIN_REL, NP = .02, 64


def tol(x):
    return np.maximum(np.abs(x) * 10e-6, .002)


def match(x, c):
    j = np.clip(np.searchsorted(c, x), 1, len(c) - 1)
    j = np.where(np.abs(c[j - 1] - x) <= np.abs(c[j] - x), j - 1, j)
    return np.where(np.abs(c[j] - x) <= tol(x), j, -1)


def peaks(test, mols):
    """64 strongest peaks below the precursor, sqrt intensity; row -> molecule number."""
    ix = {m: i for i, m in enumerate(mols)}
    t = test.filter(test['molecule_id'].is_in(list(ix)))
    M, V = np.zeros((t.height, NP), np.float32), np.zeros((t.height, NP), np.float32)
    for i, (m, v, p) in enumerate(t.select('ms2_mzs', 'ms2_normalized_intensities', 'precursor_mz').iter_rows()):
        m, v = np.asarray(m if m is not None else [], np.float64), np.asarray(v if v is not None else [], np.float64)
        ok = np.isfinite(m) & np.isfinite(v) & (m > 0) & (v > 0) & (m < np.float32(p) - .5)
        m, v = m[ok], v[ok]
        if len(v) > NP:
            k = np.argpartition(v, -NP)[-NP:]
            m, v = m[k], v[k]
        if len(v):
            M[i, :len(m)], V[i, :len(v)] = m, np.sqrt(v / v.max())
    pos = np.array([str(x).lower().startswith('pos') for x in t['ionization_mode'].to_list()])
    plain = np.array([a in ('[M+H]+', '[M-H]-') for a in t['adduct'].to_list()])
    return M, V, pos, plain, t['precursor_mz'].to_numpy().astype(np.float64), np.array([ix[m] for m in t['molecule_id'].to_list()], np.int64)


def states(test, mols, cen, strong):
    """[molecules, signals] uint8; blocks: ion +, ion -, loss +, loss - (losses only for [M+H]+ and [M-H]-)."""
    M, V, pos, plain, pm, nr = peaks(test, mols)
    n = len(mols)
    r, k = np.nonzero((V ** 2 >= MIN_REL) & (M >= 40))
    mz, rel = M[r, k].astype(np.float64), V[r, k] ** 2
    loss, mol, out = pm[r] - mz, nr[r], []
    for b, w in enumerate((pos, ~pos, pos & plain, ~pos & plain)):
        c, q = cen[b], w[r]
        j = match((mz if b < 2 else loss)[q], c)
        ok = j >= 0
        top = np.zeros(n)
        np.maximum.at(top, nr[w], pm[w])
        S = (top[:, None] > c[None] + (.5 if b < 2 else 40)).astype(np.uint8)
        mo, jo, re_ = mol[q][ok], j[ok], rel[q][ok]
        S[mo, jo] = 2
        g = re_ >= strong
        S[mo[g], jo[g]] = 3
        out.append(S)
    return np.concatenate(out, 1)


class Rules:
    """Columns = rules. part_a, part_b: index in the part vocabulary (-1 = none); s1, s2: signal index (-1 = none); w: [rules, 16]."""

    def __init__(s, part_a, part_b, s1, s2, w, n_parts):
        s.n, s.s1, s.s2, s.w = len(part_a), s1.astype(np.int64), s2.astype(np.int64), w.astype(np.float32)
        col = np.arange(s.n)
        one = lambda p: sp.csr_matrix((np.ones(int((p >= 0).sum()), np.float32), (p[p >= 0], col[p >= 0])), shape=(n_parts, s.n))
        s.Q = (one(part_a) - one(part_b)).tocsr()

    def matrix(s, P, row_mol, S):
        """P: CSR [candidates, parts]; row_mol: molecule number per candidate; S: states. Returns CSR [candidates, rules]."""
        C = (P @ s.Q).tocsr()
        C.eliminate_zeros()
        C.sort_indices()
        row = np.repeat(np.arange(C.shape[0]), np.diff(C.indptr))
        out = np.empty(C.nnz, np.float32)
        for a in range(0, C.nnz, 20_000_000):
            j, m = C.indices[a:a + 20_000_000], row_mol[row[a:a + 20_000_000]]
            k = S[m, s.s1[j]].astype(np.int64) * 4
            h = s.s2[j] >= 0
            k[h] += S[m[h], s.s2[j][h]]
            out[a:a + 20_000_000] = C.data[a:a + 20_000_000] * s.w[j, k]
        C.data = out
        C.eliminate_zeros()
        return C


SUMMARY = ['jev_model', 'jev_ion', 'jev_loss', 'jev_contrast', 'jev_for', 'jev_against']


def summary(J, is_loss, is_contrast, model_score):
    """The scores that go to the ranker: the pruned rule model and five plain sums of the kept rules."""
    s = lambda X: np.asarray(X.sum(1)).ravel()
    pos, neg = J.copy(), J.copy()
    pos.data = np.maximum(pos.data, 0)
    neg.data = np.minimum(neg.data, 0)
    c = J.tocsc()
    pick = lambda k: s(c[:, np.flatnonzero(k)]) if k.any() else np.zeros(J.shape[0])
    return np.stack([model_score, pick(~is_loss), pick(is_loss), pick(is_contrast), s(pos), s(neg)], 1)
