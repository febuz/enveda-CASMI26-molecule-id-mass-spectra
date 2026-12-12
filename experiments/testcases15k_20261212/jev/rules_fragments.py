"""JEV rule plug-in: fragmentation chemistry (12-12-2026, Claude 0440f7).

  R7_bond_energy      fragments from breaking bonds of the candidate's own structure (one bond, two bonds of one ring, or one of these
                      plus a further single bond); a peak counts more when the cheapest break that explains it costs less energy.
  R12_neutral_loss    diagnostic neutral losses seen in the spectra, against the substructure that can lose them.
  R14_diagnostic_ion  diagnostic ions seen in the spectra, against the substructure that produces them.
Unlike the formula rules these separate isomers. All tables and constants were fixed before any result on H was seen; only the
size of each ranker weight is learned, out of fold. Bond energies are rounded average bond enthalpies (kJ/mol) as found in
general chemistry tables; they rank breaks, they are not a quantum-chemical calculation.
"""
from __future__ import annotations

import functools
import itertools

import numpy as np

from . import jev_rules_v0 as V0
from .registry import CandidateContext, Rule, register
from .rules import ADDUCTS, E, MASS

BOND_KJ = {('C', 'C', 1): 347, ('C', 'C', 2): 614, ('C', 'C', 3): 839, ('C', 'N', 1): 305, ('C', 'N', 2): 615, ('C', 'N', 3): 891, ('C', 'O', 1): 358,
           ('C', 'O', 2): 745, ('C', 'S', 1): 272, ('C', 'S', 2): 573, ('C', 'P', 1): 264, ('C', 'F', 1): 485, ('C', 'Cl', 1): 327, ('Br', 'C', 1): 285,
           ('C', 'I', 1): 213, ('N', 'N', 1): 163, ('N', 'N', 2): 418, ('N', 'O', 1): 201, ('N', 'O', 2): 607, ('O', 'O', 1): 146, ('O', 'S', 1): 265,
           ('O', 'S', 2): 523, ('O', 'P', 1): 335, ('O', 'P', 2): 544, ('S', 'S', 1): 226, ('N', 'S', 1): 200, ('N', 'P', 1): 200}
AROMATIC_KJ = {('C', 'C'): 518, ('C', 'N'): 460, ('N', 'N'): 290, ('C', 'O'): 450, ('C', 'S'): 420, ('N', 'O'): 300, ('N', 'S'): 300}
DEFAULT_KJ, E0, RADICAL = 350.0, 350.0, 0.5
MAX_FRAGMENTS, MAX_RING, N_PEAKS = 20000, 20, 20


def _bond_energy(b):
    k = tuple(sorted((b.GetBeginAtom().GetSymbol(), b.GetEndAtom().GetSymbol())))
    if b.GetIsAromatic():
        return float(AROMATIC_KJ.get(k, DEFAULT_KJ + 100))
    return float(BOND_KJ.get((*k, int(round(b.GetBondTypeAsDouble()))), DEFAULT_KJ))


def fragments(mol):
    """(mass, energy, cuts) arrays of the fragments of one structure; None when it has an element without a mass here."""
    n = mol.GetNumAtoms()
    try:
        am = np.array([MASS[a.GetSymbol()] + MASS['H'] * a.GetTotalNumHs() for a in mol.GetAtoms()])
    except KeyError:
        return None
    bonds = [(b.GetBeginAtomIdx(), b.GetEndAtomIdx(), _bond_energy(b), b.IsInRing()) for b in mol.GetBonds()]
    adj = [0] * n
    for i, j, _, _ in bonds:
        adj[i] |= 1 << j
        adj[j] |= 1 << i

    def side(start, cut):
        """Atoms reachable from `start` when the bonds in `cut` are broken (bit mask)."""
        a = list(adj)
        for c in cut:
            i, j = bonds[c][0], bonds[c][1]
            a[i] &= ~(1 << j)
            a[j] &= ~(1 << i)
        seen = todo = 1 << start
        while todo:
            low = todo & -todo
            todo ^= low
            new = a[low.bit_length() - 1] & ~seen
            seen |= new
            todo |= new
        return seen

    whole = side(0, ()) if n else 0              # the component of atom 0; salts keep their other parts out of the cuts
    best = {}

    def add(mask, e, cuts):
        if mask and (mask not in best or e < best[mask][0]):
            best[mask] = (e, cuts)

    bridges = []
    for k, (i, j, e, ring) in enumerate(bonds):
        if not ring and (whole >> i) & 1:
            s = side(i, (k,))
            bridges.append((k, i, j, e, s))
            add(s, e, 1)
            add(whole & ~s, e, 1)
    for ring in mol.GetRingInfo().BondRings():
        if len(ring) > MAX_RING or not (whole >> bonds[ring[0]][0]) & 1:
            continue
        for p, q in itertools.combinations(ring, 2):
            s = side(bonds[p][0], (p, q))
            if not (s >> bonds[p][1]) & 1:
                add(s, bonds[p][2] + bonds[q][2], 2)
                add(whole & ~s, bonds[p][2] + bonds[q][2], 2)
    for mask, (e, cuts) in list(best.items()):
        for _, i, j, eb, s in bridges:
            if (mask >> i) & 1 and (mask >> j) & 1:
                add(mask & s, e + eb, cuts + 1)
                add(mask & ~s, e + eb, cuts + 1)
        if len(best) > MAX_FRAGMENTS:
            break
    masks = list(best)
    lo = np.array([m & (2 ** 64 - 1) for m in masks], dtype=np.uint64)
    mass = ((lo[:, None] >> np.arange(min(n, 64), dtype=np.uint64)[None, :]) & np.uint64(1)).astype(float) @ am[:64] if masks else np.zeros(0)
    if n > 64:
        hi = np.array([(m >> 64) & (2 ** 64 - 1) for m in masks], dtype=np.uint64)
        k = min(n - 64, 64)
        mass = mass + ((hi[:, None] >> np.arange(k, dtype=np.uint64)[None, :]) & np.uint64(1)).astype(float) @ am[64:64 + k]
    return mass, np.array([best[m][0] for m in masks]), np.array([best[m][1] for m in masks])


def _ions(mass, energy, cuts, adduct):
    """Sorted (m/z, quality) of the ions the fragments can give: every broken bond moves one H either way (even-electron), or
    one H less or more than that (radical, weight 0.5). Sodium and potassium adducts may also keep the metal."""
    positive = ADDUCTS[adduct]['mode'] == 'positive'
    q = 1.0 / (1.0 + energy / E0)
    charge = -E if positive else E
    mz, ql = [], []
    metal = {'[M+Na]+': 'Na', '[M+K]+': 'K'}.get(adduct)
    for c in np.unique(cuts):
        s = cuts == c
        starts = [(1 if positive else -1, 0.0)] + ([(0, MASS[metal])] if metal else [])
        for base, extra in starts:
            for j in range(int(c) + 1):
                k = base + int(c) - 2 * j
                for dk, w in ((0, 1.0), (1, RADICAL)):
                    mz.append(mass[s] + extra + (k - dk) * MASS['H'] + charge)
                    ql.append(q[s] * w)
    mz, ql = np.concatenate(mz), np.concatenate(ql)
    o = np.argsort(mz)
    return mz[o], ql[o]


def _peaks(s, n=N_PEAKS):
    """The n strongest peaks below the precursor: (m/z, intensity)."""
    mz, it = np.asarray(s['mzs'], float), np.asarray(s['ints'], float)
    keep = mz < s['precursor_mz'] - 0.5
    mz, it = mz[keep], it[keep]
    top = np.argsort(-it)[:n]
    return mz[top], it[top]


@register
class R7BondEnergy(Rule):
    """R7: peaks explained by breaking bonds of the candidate's structure, weighted by the bond energy that the break costs."""
    rule_id, version, action = 'R7_bond_energy', '1', 'SOFT'
    inputs = ('ms2_mzs', 'ms2_normalized_intensities', 'adduct', 'smiles')
    tolerance = 'abs(error) <= max(10 ppm, 0.002 Da); quality 1/(1 + E/350 kJ/mol); radical x 0.5; top 20 peaks, weight sqrt(intensity)'
    feature_name, feature_sign = 'f_bond_energy', 1

    def apply(self, c: CandidateContext):
        if c.mol is None or c.formula_charge != 0:
            return self.result(True, None, 0.0, 'niet toetsbaar: geen neutrale structuur')
        key = ('r7', c.smiles)
        if key not in c.cache:
            c.cache[key] = fragments(c.mol)
        fr = c.cache[key]
        if fr is None or not len(fr[0]):
            return self.result(True, None, 0.0, 'niet toetsbaar: geen fragmenten')
        vals, expl, tot, ions = [], 0, 0, {}
        for s in c.spectra:
            if s['adduct'] not in ADDUCTS:
                continue
            mz, it = _peaks(s)
            if not mz.size:
                continue
            if s['adduct'] not in ions:
                ions[s['adduct']] = _ions(*fr, s['adduct'])
            im, iq = ions[s['adduct']]
            tol = np.maximum(mz * 10e-6, 0.002)
            lo, hi = np.searchsorted(im, mz - tol), np.searchsorted(im, mz + tol, 'right')
            q = np.array([iq[a:b].max() if b > a else 0.0 for a, b in zip(lo, hi)])
            w = np.sqrt(np.maximum(it, 0.0))
            vals.append(float((w * q).sum() / w.sum()) if w.sum() > 0 else 0.0)
            expl += int((q > 0).sum())
            tot += int(mz.size)
        if not vals:
            return self.result(True, None, 0.0, 'niet toetsbaar (adduct of pieken)')
        v = float(np.mean(vals))
        return self.result(v >= 0.15, v, v, f'{expl} van {tot} pieken verklaard door bindingsbreuk, energiescore {v:.3f}')


SUGAR6 = '[OX2,NX3,#6][CX4]1O[CX4]([CH2]O)[CX4](O)[CX4](O)[CX4]1O'
LOSSES = (  # name, neutral formula, SMARTS of the substructure that can lose it
    ('hexose', 'C6H10O5', SUGAR6),
    ('deoxyhexose', 'C6H10O4', '[OX2,NX3][CX4]1O[CX4]([CH3])[CX4](O)[CX4](O)[CX4]1O'),
    ('pentose', 'C5H8O4', '[$([OX2,NX3][CX4]1O[CH2][CX4](O)[CX4](O)[CX4]1O),$([OX2,NX3][CX4]1O[CX4]([CH2]O)[CX4](O)[CX4]1O)]'),
    ('hexuronzuur', 'C6H8O6', '[OX2,NX3][CX4]1O[CX4](C(=O)O)[CX4](O)[CX4](O)[CX4]1O'),
    ('SO3', 'O3S', '[OX2,NX3]S(=O)(=O)[OX2H,OX1-]'),
    ('H3PO4', 'H3O4P', '[OX2]P(=O)([OX2H,OX1-])[OX2H,OX1-]'),
    ('CO2', 'CO2', 'C(=O)[OX2H1]'),
    ('mierenzuur', 'CH2O2', '[CX3](=O)[OX2H1]'),
    ('methylradicaal', 'CH3', '[$(c[OX2][CH3]),$(c[NX3][CH3])]'),
    ('methanol', 'CH4O', '[OX2][CH3]'),
    ('azijnzuur', 'C2H4O2', '[CH3]C(=O)[OX2]'),
    ('keteen', 'C2H2O', '[CH3]C(=O)[OX2,NX3]'),
    ('NH3', 'H3N', '[$([NX3;H2]),$(NC=[NX2,NX3+])]'),
    ('HCl', 'HCl', '[Cl]'),
    ('HF', 'HF', '[F]'),
    ('C4H8', 'C4H8', '[$([CX4]([CH3])([CH3])[CH3]),$([CH3]C([CH3])=[CH][CH2]),$([CH2][CH]([CH3])[CH3])]'),
    ('C3H6', 'C3H6', '[CH]([CH3])[CH3]'),
    ('benzoëzuur', 'C7H6O2', 'c1ccccc1C(=O)[OX2]'),
)
IONS = (  # name, ion formula, mode, SMARTS
    ('fosfocholine', 'C5H15NO4P', '+', 'OP(=O)([OX2H,OX1-])OCC[NX4+]([CH3])([CH3])[CH3]'),
    ('choline', 'C5H14NO', '+', 'OCC[NX4+]([CH3])([CH3])[CH3]'),
    ('hexose-oxonium', 'C6H11O5', '+', SUGAR6),
    ('hexose - H2O', 'C6H9O4', '+', SUGAR6),
    ('hexose - 2 H2O', 'C6H7O3', '+', SUGAR6),
    ('deoxyhexose-oxonium', 'C6H11O4', '+', '[OX2,NX3][CX4]1O[CX4]([CH3])[CX4](O)[CX4](O)[CX4]1O'),
    ('deoxyhexose - H2O', 'C6H9O3', '+', '[OX2,NX3][CX4]1O[CX4]([CH3])[CX4](O)[CX4](O)[CX4]1O'),
    ('suiker C4H5O2', 'C4H5O2', '+', '[OX2,NX3,#6][CX4]1O[CX4][CX4](O)[CX4](O)[CX4]1O'),
    ('HexNAc', 'C8H14NO5', '+', 'CC(=O)N[CX4]1[CX4]O[CX4]([CH2]O)[CX4](O)[CX4]1O'),
    ('benzoyl', 'C7H5O', '+', '[cH]1[cH][cH][cH][cH]c1C(=O)'),
    ('benzyl', 'C7H7', '+', '[cH]1[cH][cH][cH][cH]c1[CX4]'),
    ('hydroxybenzyl', 'C7H7O', '+', '[$([OX2H]c1ccc([CX4])cc1),$([OX2H]c1cccc([CX4])c1),$([OX2H]c1ccccc1[CX4])]'),
    ('caffeoyl', 'C9H7O3', '+', 'O=CC=Cc1ccc([OX2H])c([OX2H])c1'),
    ('feruloyl', 'C10H9O3', '+', 'O=CC=Cc1ccc([OX2H])c(O[CH3])c1'),
    ('cumaroyl', 'C9H7O2', '+', 'O=CC=Cc1ccc([OX2H])cc1'),
    ('Phe-immonium', 'C8H10N', '+', '[NX3][CX4]([CH2]c1ccccc1)C(=O)'),
    ('Tyr-immonium', 'C8H10NO', '+', '[NX3][CX4]([CH2]c1ccc(O)cc1)C(=O)'),
    ('indolylmethyl', 'C9H8N', '+', 'c1ccc2c(c1)c([CX4])c[nH]2'),
    ('His-immonium', 'C5H8N3', '+', '[NX3][CX4]([CH2]c1c[nH]cn1)C(=O)'),
    ('pyrrolidine', 'C4H8N', '+', '[CH2]1[CH2][CH2][NX3][CX4]1'),
    ('Leu/Ile-immonium', 'C5H12N', '+', '[$([NX3][CX4]([CH2][CH]([CH3])[CH3])C(=O)),$([NX3][CX4]([CH]([CH3])[CH2][CH3])C(=O))]'),
    ('Val-immonium', 'C4H10N', '+', '[NX3][CX4]([CH]([CH3])[CH3])C(=O)'),
    ('dimethylaminomethyl', 'C3H8N', '+', '[CX4][NX3]([CH3])[CH3]'),
    ('flavonoïd A-ring', 'C7H5O4', '+', '[OX2H]c1cc([OX2H])c2c(c1)oc(-c)cc2=O'),
    ('waterstofsulfaat', 'HO4S', '-', 'OS(=O)(=O)[OX2H,OX1-]'),
    ('metafosfaat', 'O3P', '-', 'OP(=O)'),
    ('diwaterstoffosfaat', 'H2O4P', '-', 'OP(=O)(O)O'),
    ('caffeaat', 'C9H7O4', '-', 'O=CC=Cc1ccc([OX2H])c([OX2H])c1'),
    ('chinaat', 'C7H11O6', '-', 'O=C(O)C1(O)CC(O)C(O)C(O)C1'),
    ('gallaat', 'C7H5O5', '-', 'O=Cc1cc([OX2H])c([OX2H])c([OX2H])c1'),
    ('ferulaat', 'C10H9O4', '-', 'O=CC=Cc1ccc([OX2H])c(O[CH3])c1'),
    ('cumaraat', 'C9H7O3', '-', 'O=CC=Cc1ccc([OX2H])cc1'),
)
MIN_REL = 0.02


@functools.lru_cache(maxsize=None)
def _tables():
    from rdkit import Chem
    loss = [(n, V0.monoisotopic_mass(f), Chem.MolFromSmarts(s)) for n, f, s in LOSSES]
    ion = [(n, V0.monoisotopic_mass(f) + (-E if m == '+' else E), m, Chem.MolFromSmarts(s)) for n, f, m, s in IONS]
    assert all(x[-1] is not None for x in (*loss, *ion)), 'ongeldige SMARTS in de tabellen'
    return loss, ion


def _observed(spectra, kind):
    """{index in the table: largest relative intensity} of the diagnostic losses or ions in the case's spectra."""
    loss, ion = _tables()
    out = {}
    for s in spectra:
        ad = ADDUCTS.get(s['adduct'])
        if ad is None or not len(s['mzs']):
            continue
        mz, it = np.asarray(s['mzs'], float), np.asarray(s['ints'], float)
        top = it.max()
        if not top > 0:
            continue
        start = s['precursor_mz']
        if s['adduct'] == '[M+NH4]+':                        # losses start from [M+H]+
            start -= MASS['N'] + 3 * MASS['H']
        mode = '+' if ad['mode'] == 'positive' else '-'
        targets = [(k, start - m) for k, (_, m, _) in enumerate(loss)] if kind == 'loss' else [(k, m) for k, (_, m, md, _) in enumerate(ion) if md == mode]
        for k, x in targets:
            if x < 50:
                continue
            hit = np.abs(mz - x) <= max(x * 10e-6, 0.002)
            if hit.any() and it[hit].max() / top >= MIN_REL:
                out[k] = max(out.get(k, 0.0), float(it[hit].max() / top))
    return out


class _Diagnostic(Rule):
    kind = ''

    def apply(self, c):
        key = ('diag', self.kind)
        if key not in c.cache:
            c.cache[key] = _observed(c.spectra, self.kind)
        obs = c.cache[key]
        if c.mol is None or not obs:
            return self.result(True, None, 0.0, 'geen diagnostisch signaal in de spectra')
        tab = _tables()[0 if self.kind == 'loss' else 1]
        yes, no, num, den = [], [], 0.0, 0.0
        for k, inten in sorted(obs.items()):
            ok = c.mol.HasSubstructMatch(tab[k][-1])
            w = float(np.sqrt(inten))
            num += w if ok else -w
            den += w
            (yes if ok else no).append(tab[k][0])
        v = num / den
        return self.result(v >= 0, v, v, '; '.join(x for x in ('past bij: ' + ', '.join(yes) if yes else '', 'mist: ' + ', '.join(no) if no else '') if x))


@register
class R12NeutralLoss(_Diagnostic):
    """R12: diagnostic neutral losses in the spectra against the substructures the candidate has."""
    rule_id, version, action, kind = 'R12_neutral_loss', '1', 'SOFT', 'loss'
    inputs = ('ms2_mzs', 'ms2_normalized_intensities', 'precursor_mz', 'adduct', 'smiles')
    tolerance = f'{len(LOSSES)} losses, relative intensity >= 0.02; score = (supported - missing)/observed, weight sqrt(intensity)'
    feature_name, feature_sign = 'f_loss_support', 1


@register
class R14DiagnosticIon(_Diagnostic):
    """R14: diagnostic ions in the spectra against the substructures the candidate has."""
    rule_id, version, action, kind = 'R14_diagnostic_ion', '1', 'SOFT', 'ion'
    inputs = ('ms2_mzs', 'ms2_normalized_intensities', 'adduct', 'smiles')
    tolerance = f'{len(IONS)} ions, relative intensity >= 0.02; score = (supported - missing)/observed, weight sqrt(intensity)'
    feature_name, feature_sign = 'f_ion_support', 1
