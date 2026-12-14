# dj_slag v4: place-1 swap model on top of v3 (inference only). Same code as wissel_v.py / bewijs.py (PREREG_DJ_SLAG_WISSEL_20261214.md), claude 14-12-2026.
# Evidence per candidate: a neutral loss or diagnostic ion counts only when it is in the spectrum (10 ppm, >= 0.003 Da) and the candidate has the group (SMARTS).
import numpy as np
K = 5
LOSS = [('H2O', 18.010565, '[OX2H1,OX1-]'), ('NH3', 17.026549, '[NX3;H2,H1;!$(NC=O)]|[NX3H2]C=O'), ('HF', 20.006229, '[F]'), ('HCl', 35.976678, '[Cl]'), ('HBr', 79.926160, '[Br]'),
 ('CO', 27.994915, '[CX3]=O'), ('CO2', 43.989829, '[CX3](=O)[OX2H1,OX1-,OX2]'), ('HCOOH', 46.005479, '[CX3](=O)[OX2H1,OX1-]'), ('CH3OH', 32.026215, '[CH3][OX2]'), ('CH2O', 30.010565, '[OX2][CH3,CH2]'),
 ('C2H2O', 42.010565, '[CH3]C(=O)[N,O]'), ('CH3COOH', 60.021129, '[CH3]C(=O)[OX2]'), ('SO2', 63.961900, 'S(=O)(=O)'), ('SO3', 79.956815, 'S(=O)(=O)[OX2]'), ('H3PO4', 97.976896, 'P(=O)([OX2])[OX2]'),
 ('HPO3', 79.966331, 'P(=O)([OX2])[OX2]'), ('hexose', 162.052824, '[OX2]C1OC(CO)C(O)C(O)C1O'), ('glucuronide', 176.032088, '[OX2]C1OC(C(=O)O)C(O)C(O)C1O'), ('pentose', 132.042259, '[OX2]C1OC(O)C(O)C1O|[OX2]C1OCC(O)C(O)C1O'),
 ('morfoline', 87.068414, 'C1COCCN1'), ('N-methylpiperazine', 100.100048, 'CN1CCNCC1'), ('piperazine', 86.084398, 'C1CNCCN1'), ('piperidine', 85.089149, 'C1CCNCC1'), ('pyrrolidine', 71.073499, 'C1CCNC1'),
 ('dimethylamine', 45.057849, '[CH3]N[CH3]'), ('methylamine', 31.042199, '[CH3][NX3H1]'), ('C4H8', 56.062600, '[CH3]C([CH3])([CH3,CH2])'), ('C3H6', 42.046950, '[CH3][CH1]([CH3])'), ('C5H10', 70.078250, '[CH3]C([CH3])([CH3])[CH2]|[CH3][CH2]C([CH3])[CH3]'),
 ('HCN', 27.010899, 'C#N'), ('HNO2', 47.000729, '[N+](=O)[O-]'), ('H2S', 33.987721, '[SX2H1]'), ('CH3SH', 48.003371, '[CH3][SX2]'), ('C8H16', 112.125201, '[r4]')]
IONS = [('benzyl 91,0542', 91.054226, 'c1ccccc1[CH2]'), ('fenyl 77,0386', 77.038577, 'c1ccccc1'), ('benzoyl 105,0335', 105.033491, 'c1ccccc1C(=O)'), ('CH2N(CH3)2 58,0651', 58.065125, '[CH2]N([CH3])[CH3]'),
 ('C2H4N(CH3)2 72,0808', 72.080776, '[CH2][CH2]N([CH3])[CH3]'), ('indool-CH2 130,0651', 130.065126, 'c1ccc2[nH]ccc2c1'), ('methoxybenzyl 121,0648', 121.064791, 'COc1ccc(C)cc1'), ('tropyl-F 109,0448', 109.044805, 'Fc1ccc(C)cc1')]
_PAT = None
def groups(s):
    global _PAT
    from rdkit import Chem, RDLogger
    RDLogger.DisableLog("rdApp.*")
    if _PAT is None:
        _PAT = [[Chem.MolFromSmarts(q) for q in p.split("|")] for _, _, p in LOSS + IONS]
        assert all(q is not None for x in _PAT for q in x)
    m = Chem.MolFromSmiles(s)
    if m is None:
        return [0] * (len(LOSS) + len(IONS))
    return [int(any(m.HasSubstructMatch(q) for q in x)) for x in _PAT]
def tol(m):
    return max(m * 10e-6, 0.003)
def rows_of(st, s):
    rows = []
    for p, q in zip(st[:-1], st[1:]):
        rows += sorted({int(p)} | set(int(x) for x in p + np.argsort(-s[p:q], kind="stable")[:10]))
    return np.array(rows)
def evidence(st, s, smi, spec):
    """spec[m] = list of (mzs, ints, precursor_mz) for molecule m (index into st). Returns {row: evidence vector}."""
    rows = rows_of(st, s); U = sorted(set(smi[rows])); G = {u: groups(u) for u in U}
    nL, nI = len(LOSS), len(IONS); SUP = np.zeros((len(st) - 1, nL + nI))
    for m in range(len(st) - 1):
        for mz, it, pr in spec[m]:
            mz, it = np.asarray(mz, float), np.asarray(it, float)
            if not len(mz):
                continue
            it = it / it.max()
            for j, (_, L, _) in enumerate(LOSS):
                t0 = pr - L; k = np.abs(mz - t0) <= tol(t0)
                if k.any():
                    SUP[m, j] = max(SUP[m, j], it[k].max())
            for j, (_, I, _) in enumerate(IONS):
                k = np.abs(mz - I) <= tol(I)
                if k.any():
                    SUP[m, nL + j] = max(SUP[m, nL + j], it[k].max())
    mol = np.searchsorted(st, rows, side="right") - 1; g = np.array([G[smi[r]] for r in rows], float); sup = SUP[mol]; per = sup * g
    EV = np.c_[per[:, :nL].sum(1), (sup[:, :nL] * (1 - g[:, :nL])).sum(1), per[:, nL:].sum(1), (sup[:, nL:] * (1 - g[:, nL:])).sum(1), per]
    return {int(r): EV[i] for i, r in enumerate(rows)}
def build(st, X, names, s, libmax, EV):
    pick = [j for j, c in enumerate(names) if any(k in c for k in ("bi", "jepa", "jev_model", "isdb", "e5", "fp_mlp", "baseline"))]; R, M = [], []
    for m, (a, b) in enumerate(zip(st[:-1], st[1:])):
        v = s[a:b]; order = np.r_[a, a + 1 + np.argsort(-v[1:], kind="stable")]; pos = {q: i + 1 for i, q in enumerate(order)}; ch = [q for q in a + np.argsort(-v, kind="stable") if q != a][:K]
        zr = {j: np.argsort(np.argsort(-X[a:b, j], kind="stable"), kind="stable") for j in pick}
        for q in ch:
            R.append(np.r_[X[q] - X[a], X[q], X[a], s[q] - s[a], s[q] - v.max(), pos[q], ch.index(q), libmax[a], b - a, [zr[j][q - a] for j in pick], [zr[j][0] for j in pick], EV[q] - EV[a], EV[q], EV[a]])
            M.append((m, q, a, pos[q]))
    return np.asarray(R, np.float32), np.asarray(M)
def choose(st, P, M, shield):
    """Per molecule the row that goes to place 1, or -1: swap when p_c*(1-1/r_c) > 0.5*p_a; never under the shield (arm A)."""
    out = np.full(len(st) - 1, -1); mol = M[:, 0]
    for m in range(len(st) - 1):
        i = np.flatnonzero(mol == m)
        if not len(i) or shield[m]:
            continue
        g = P[i, 1] * (1 - 1 / M[i, 3]) - 0.5 * P[i, 0]
        if g.max() > 0:
            out[m] = int(M[i[np.argmax(g)], 1])
    return out
