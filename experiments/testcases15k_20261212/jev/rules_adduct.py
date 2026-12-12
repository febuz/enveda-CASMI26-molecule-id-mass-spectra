"""JEV rule plug-in: adduct chemistry (12-12-2026, Claude 0440f7).

R8_adduct_chemistry: can this structure plausibly form the precursor ions that were measured? Water-loss precursors need OH or COOH
groups, deprotonation needs an acidic hydrogen, sodium and ammonium need oxygen donors, and so on. The penalties (0 = fits, 1 = does
not fit) were fixed before any result on H was seen; only the size of the ranker weight is learned, out of fold.
"""
from __future__ import annotations

import functools

from .registry import CandidateContext, Rule, register

SMARTS = {
    'oh_alifatisch': '[OX2H][CX4]', 'cooh': '[CX3](=O)[OX2H1]', 'fenol': '[OX2H]c', 'enol': '[OX2H][CX3]=[CX3]',
    'nh_zuur': '[$([NX3;H1,H2][CX3]=[OX1,SX1]),$([NX3;H1,H2]S(=O)(=O)),$([nH])]', 's_p_zuur': '[$(S(=O)(=O)[OX2H]),$(P(=O)[OX2H]),$([SX2H])]',
    'basisch_n': '[$([NX3;!$(N-C=[O,S,N]);!$(N-c);!$(N-S(=O)=O);!$(N-[N,O]);!$(N-C#N)]),$([NX3][CX3]=[NX2]),$([nX2])]',
    'donor_h': '[OX2H,NX3;H1,H2;!$([NX4])]', 'carbonyl': '[CX3]=[OX1]',
}


@functools.lru_cache(maxsize=None)
def _patterns():
    from rdkit import Chem
    out = {k: Chem.MolFromSmarts(v) for k, v in SMARTS.items()}
    assert all(v is not None for v in out.values()), [k for k, v in out.items() if v is None]
    return out


def groups(mol):
    g = {k: len(mol.GetSubstructMatches(p, maxMatches=50)) for k, p in _patterns().items()}
    g['o'] = sum(a.GetSymbol() == 'O' for a in mol.GetAtoms())
    g['n'] = sum(a.GetSymbol() == 'N' for a in mol.GetAtoms())
    return g


def penalty(adduct, g):
    """0 (fits) .. 1 (does not fit), with the reason."""
    water = g['oh_alifatisch'] + g['cooh']
    acid = g['cooh'] + g['s_p_zuur'] + g['fenol'] + g['enol'] + g['nh_zuur']
    donors = g['o'] + g['n']
    if adduct == '[M+H]+':
        return (0.0, 'N of O aanwezig om te protoneren') if donors else (1.0, 'geen N of O om te protoneren')
    if adduct in ('[M-H2O+H]+', '[M-H2O-H]-'):
        if water:
            return 0.0, f'{water} OH/COOH voor waterverlies'
        return (0.5, 'alleen fenol-, ether- of carbonyl-O voor waterverlies') if g['o'] else (1.0, 'geen O voor waterverlies')
    if adduct == '[M-2H2O+H]+':
        p = max(0, 2 - water) / 2
        return p, f'{water} OH/COOH voor dubbel waterverlies'
    if adduct == '[M-H]-':
        if acid:
            return 0.0, f'{acid} zure groepen'
        return (0.4, 'alleen alifatische OH') if g['oh_alifatisch'] else (1.0, 'geen zure waterstof')
    if adduct in ('[M+Na]+', '[M+K]+'):
        if g['o'] >= 2:
            return 0.0, f"{g['o']} O-donoren voor het metaalion"
        return (0.4, 'weinig donoren voor het metaalion') if donors >= 2 else (1.0, 'geen donorplaats voor het metaalion')
    if adduct == '[M+NH4]+':
        if not g['o']:
            return 1.0, 'geen O-donor voor NH4+'
        return (0.5, 'basische N: protonering ligt meer voor de hand') if g['basisch_n'] else (0.0, 'O-donoren en geen basische N')
    if adduct in ('[M+CH2O2-H]-', '[M+Cl]-'):
        if not g['donor_h']:
            return 1.0, 'geen H-donor voor anion-binding'
        return (0.5, 'sterk zuur: deprotonering ligt meer voor de hand') if g['cooh'] + g['s_p_zuur'] else (0.0, f"{g['donor_h']} H-donoren")
    return 0.0, 'geen regel voor dit adduct'


@register
class R8AdductChemistry(Rule):
    """R8: the candidate has the groups that the measured adducts need (mean penalty over the distinct adducts of the case)."""
    rule_id, version, action = 'R8_adduct_chemistry', '1', 'SOFT'
    inputs = ('adduct', 'smiles')
    tolerance = 'penalty 0 (fits) to 1 (does not fit) per adduct, fixed table'
    feature_name, feature_sign = 'f_adduct_pen', -1

    def apply(self, c: CandidateContext):
        if c.mol is None or c.formula_charge != 0:
            return self.result(True, None, 0.0, 'niet toetsbaar: geen neutrale structuur')
        g = groups(c.mol)
        ad = list(dict.fromkeys(s['adduct'] for s in c.spectra))
        if not ad:
            return self.result(True, None, 0.0, 'geen adduct')
        res = [(a, *penalty(a, g)) for a in ad]
        v = sum(p for _, p, _ in res) / len(res)
        return self.result(v == 0.0, v, v, '; '.join(f'{a}: {w}' for a, _, w in res))
