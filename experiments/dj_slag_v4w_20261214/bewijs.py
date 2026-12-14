#!/usr/bin/env python3
"""Evidence per candidate from the spectrum, for the incumbent (E5 place 1) and the v3 top-10 of every molecule (U0 + R3DEV pool; V not read).
A neutral loss or diagnostic ion counts only when it is in the spectrum (10 ppm, at least 0.003 Da); per candidate: does it have the group (SMARTS)?
Writes bewijs.npz: rows (pool row index), and per row: for, against, ion_for, n_groups, plus one column per loss/ion (intensity x has-group). Claude, 14-12-2026."""
import json, sys
from pathlib import Path
import numpy as np, polars as pl
from concurrent.futures import ProcessPoolExecutor
H = Path('/media/knight2/claude-data/knight1/experimenten_20261213/dj_slag_20261213'); sys.path[:0] = [str(H/'v4'), str(H/'v3'), str(H)]
OUT = Path(__file__).resolve().parent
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
    from rdkit import Chem, RDLogger; RDLogger.DisableLog('rdApp.*')
    if _PAT is None: _PAT = [[Chem.MolFromSmarts(q) for q in p.split('|')] for _, _, p in LOSS + IONS]; assert all(q is not None for x in _PAT for q in x)
    m = Chem.MolFromSmiles(s)
    if m is None: return [0]*(len(LOSS)+len(IONS))
    return [int(any(m.HasSubstructMatch(q) for q in x)) for x in _PAT]
def tol(m): return max(m*10e-6, 0.003)
if __name__ == '__main__':
    import step1 as S, step2 as T
    d = S.arm(T.pool(), 'N'); st, mids = d['st'], list(d['mids']); s = np.load(H/'v4/v3_oof_scores.npy').mean(0)
    a, b = S.base('U0'), S.base('R3DEV'); keep = ~T.seen(b); ix = np.concatenate([np.arange(b['st'][m], b['st'][m+1]) for m in np.flatnonzero(keep)])
    smi = np.array(a['df']['cand_smiles'].to_list() + list(np.array(b['df']['cand_smiles'].to_list(), dtype=object)[ix]), dtype=object); assert len(smi) == st[-1]
    rows = []
    for m, (p, q) in enumerate(zip(st[:-1], st[1:])): rows += sorted({int(p)} | set(int(x) for x in p+np.argsort(-s[p:q], kind='stable')[:10]))
    rows = np.array(rows); U = sorted(set(smi[rows]))
    with ProcessPoolExecutor(48) as ex: G = dict(zip(U, ex.map(groups, U, chunksize=100)))
    sp = {}
    for f in ('/media/knight2/claude-data/knight1/testcases15k_20261212/U/U_test.parquet', '/media/knight2/claude-data/knight1/zoo_20261211/inputs_prodpool/dev_test.parquet'):
        t = pl.read_parquet(f, columns=['molecule_id', 'ms2_mzs', 'ms2_normalized_intensities', 'precursor_mz']).filter(pl.col('molecule_id').is_in(mids))
        for mid, mz, it, pr in t.iter_rows(): sp.setdefault(mid, []).append((np.asarray(mz or [], float), np.asarray(it or [], float), float(pr)))
    nL, nI = len(LOSS), len(IONS); SUP = np.zeros((len(mids), nL+nI))
    for m, mid in enumerate(mids):
        for mz, it, pr in sp.get(mid, []):
            if not len(mz): continue
            it = it/it.max()
            for j, (_, L, _) in enumerate(LOSS):
                t0 = pr-L; k = np.abs(mz-t0) <= tol(t0)
                if k.any(): SUP[m, j] = max(SUP[m, j], it[k].max())
            for j, (_, I, _) in enumerate(IONS):
                k = np.abs(mz-I) <= tol(I)
                if k.any(): SUP[m, nL+j] = max(SUP[m, nL+j], it[k].max())
    mol = np.searchsorted(st, rows, side='right')-1; g = np.array([G[smi[r]] for r in rows], float); sup = SUP[mol]
    per = sup*g; ev_for = per[:, :nL].sum(1); ev_against = (sup[:, :nL]*(1-g[:, :nL])).sum(1); ion_for = per[:, nL:].sum(1); ion_against = (sup[:, nL:]*(1-g[:, nL:])).sum(1)
    np.savez(OUT/'bewijs.npz', rows=rows, ev_for=ev_for, ev_against=ev_against, ion_for=ion_for, ion_against=ion_against, per=per.astype(np.float32), names=np.array([x[0] for x in LOSS+IONS]))
    fired = (SUP > 0).mean(0); print('moleculen', len(mids), 'rijen', len(rows), 'unieke SMILES', len(U)); print('aandeel moleculen met het verlies/ion in het spectrum:', {x[0]: round(float(f), 3) for x, f in zip(LOSS+IONS, fired)})
    y = d['y'][rows] == 1; print('bewijs voor: antwoord', round(float(ev_for[y].mean()), 3), 'anderen', round(float(ev_for[~y].mean()), 3), '| tegen: antwoord', round(float(ev_against[y].mean()), 3), 'anderen', round(float(ev_against[~y].mean()), 3))
