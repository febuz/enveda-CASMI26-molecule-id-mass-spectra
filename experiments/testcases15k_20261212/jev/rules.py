"""JEV rules v1 (12-12-2026, Claude 0440f7): v0 of the other session (jev_rules_v0.py, sha256 b00b48ef…, unchanged) plus
extensions. Each rule is registered; none deletes a candidate.

v0, wrapped:      R1 mass (SOFT), R2 valence (DEMOTE), R3 DBE (DEMOTE), R4 nitrogen rule (DEMOTE), R5 precursor bound (INFO),
                  R9 polarity vs adduct (FLAG)
Extensions:       G1 H/C ratio, G2 heteroatom/C ratios, G3 element set (Seven Golden Rules, Kind & Fiehn 2007, BMC Bioinf 8:105;
                  "common range" limits that cover 99.7 % of known formulas), R6 fragment sub-formula coverage (the "physics on the
                  peaks" that v0 lists as missing, in a light form), R13 precursor consistency across the spectra of one case.
The adduct table extends v0 with the two test adducts it lacks ([M-2H2O+H]+, [M-H2O-H]-).
"""
from __future__ import annotations

import math
import re

import numpy as np

from . import jev_rules_v0 as V0
from .registry import CandidateContext, Rule, register

E = V0.ELECTRON
MASS = dict(V0.MASS)
ADDUCTS = dict(V0.ADDUCTS)
ADDUCTS['[M-2H2O+H]+'] = {'mult': 1, 'delta': -2 * (2 * MASS['H'] + MASS['O']) + V0.PROTON, 'z': 1, 'mode': 'positive'}
ADDUCTS['[M-H2O-H]-'] = {'mult': 1, 'delta': -(2 * MASS['H'] + MASS['O']) - V0.PROTON, 'z': 1, 'mode': 'negative'}
# atoms the adduct adds to (+) or removes from (-) the neutral formula, for the ion formula of R6
ADDUCT_ATOMS = {'[M+H]+': {'H': 1}, '[M+NH4]+': {'N': 1, 'H': 4}, '[M+Na]+': {'Na': 1}, '[M+K]+': {'K': 1},
                '[M-H2O+H]+': {'H': -1, 'O': -1}, '[M-2H2O+H]+': {'H': -3, 'O': -2}, '[M]+': {},
                '[M-H]-': {'H': -1}, '[M-H2O-H]-': {'H': -3, 'O': -1}, '[M+CH2O2-H]-': {'C': 1, 'H': 1, 'O': 2}, '[M+Cl]-': {'Cl': 1}}
CHNOPS_HAL = {'C', 'H', 'N', 'O', 'P', 'S', 'F', 'Cl', 'Br', 'I'}
MASS_TOL_PPM = V0.MASS_TOL_PPM


def ion_mz(formula, adduct):
    a = ADDUCTS[adduct]
    return (a['mult'] * V0.monoisotopic_mass(formula) + a['delta']) / a['z']


@register
class R1Mass(Rule):
    """R1: precursor m/z against the candidate's ion m/z for the stated adduct (worst spectrum of the case)."""
    rule_id, version, action = 'R1_mass', '1', 'SOFT'
    inputs = ('precursor_mz', 'adduct', 'formula')
    tolerance = 'abs(ppm) <= 10 no penalty; above: min(1, (abs(ppm) - 10)/40)'
    feature_name = 'f_mass_pen'

    def apply(self, c: CandidateContext):
        if not c.formula or c.formula_charge != 0:
            return self.result(True, None, 0.0, 'niet toetsbaar: geen neutrale formule')
        worst, pen = 0.0, 0.0
        for s in c.spectra:
            if s['adduct'] not in ADDUCTS:
                continue
            e = V0.ppm(s['precursor_mz'], ion_mz(c.formula, s['adduct']))
            if abs(e) > abs(worst):
                worst = e
        pen = 0.0 if abs(worst) <= MASS_TOL_PPM else min(1.0, (abs(worst) - MASS_TOL_PPM) / 40.0)
        return self.result(pen == 0.0, worst, pen, f'max |ppm| {abs(worst):.2f}' + (f': straf {pen:.3f}' if pen else ': binnen 10 ppm'))


@register
class R2Valence(Rule):
    """R2: RDKit sanitizes the structure (valence, aromaticity, kekulization)."""
    rule_id, version, action = 'R2_valence', '1', 'DEMOTE'
    inputs = ('smiles',)
    tolerance = 'exact'

    def apply(self, c):
        ok = c.mol is not None
        return self.result(ok, None, 0.0 if ok else 1.0, 'RDKit-sanitisatie geslaagd' if ok else 'RDKit kan de SMILES niet saneren')


@register
class R3DBE(Rule):
    """R3: double-bond equivalent of the neutral formula is an integer >= 0."""
    rule_id, version, action = 'R3_dbe', '1', 'DEMOTE'
    inputs = ('formula',)
    tolerance = 'exact'

    def apply(self, c):
        if not c.formula or c.formula_charge != 0 or set(V0.parse_formula(c.formula)) - CHNOPS_HAL:
            return self.result(True, None, 0.0, 'niet toetsbaar (geladen of buiten CHNOPS+halogenen)')
        d = V0.dbe(c.formula)
        ok = d >= 0 and abs(d - round(d)) < 1e-9
        return self.result(ok, d, 0.0 if ok else 1.0, f'DBE {d:g}' + ('' if ok else ': niet geheel of negatief'))


@register
class R4Nitrogen(Rule):
    """R4: nitrogen rule for neutral closed-shell molecules: nominal mass parity equals N-count parity."""
    rule_id, version, action = 'R4_nitrogen', '1', 'DEMOTE'
    inputs = ('formula',)
    tolerance = 'exact'

    def apply(self, c):
        if not c.formula or c.formula_charge != 0 or set(V0.parse_formula(c.formula)) - CHNOPS_HAL:
            return self.result(True, None, 0.0, 'niet toetsbaar (geladen of buiten CHNOPS+halogenen)')
        r = V0.rule_nitrogen(c.formula)
        return self.result(r['ok'], r['nominal_mass'], 0.0 if r['ok'] else 1.0,
                           f"nominale massa {r['nominal_mass']}, N={r['n_count']}" + ('' if r['ok'] else ': pariteit klopt niet'))


@register
class R5PrecursorBound(Rule):
    """R5: no fragment above precursor + 1 Da (data quality of the input spectra; same for every candidate)."""
    rule_id, version, action = 'R5_precursor_bound', '1', 'INFO'
    inputs = ('ms2_mzs', 'precursor_mz')
    tolerance = '1 Da'

    def apply(self, c):
        n = sum(int(np.sum(np.asarray(s['mzs']) > s['precursor_mz'] + 1.0)) for s in c.spectra)
        return self.result(n == 0, n, 0.0, f'{n} pieken boven precursor + 1 Da')


@register
class R9Polarity(Rule):
    """R9: the stated ionization mode matches the adduct's polarity (data quality; same for every candidate)."""
    rule_id, version, action = 'R9_polarity', '1', 'FLAG'
    inputs = ('ionization_mode', 'adduct')
    tolerance = 'exact'

    def apply(self, c):
        bad = sum(1 for s in c.spectra if s['adduct'] in ADDUCTS and not (s['ionization_mode'] or '').lower().startswith(ADDUCTS[s['adduct']]['mode'][:3]))
        unk = sum(1 for s in c.spectra if s['adduct'] not in ADDUCTS)
        return self.result(bad == 0 and unk == 0, bad, 0.0, f'{bad} polariteitsfouten, {unk} onbekende adducten')


@register
class R13PrecursorConsistency(Rule):
    """R13: the neutral masses implied by the case's spectra (precursor m/z and adduct) agree."""
    rule_id, version, action = 'R13_precursor_consistency', '1', 'FLAG'
    inputs = ('precursor_mz', 'adduct')
    tolerance = 'spread <= 10 ppm'

    def apply(self, c):
        ms = []
        for s in c.spectra:
            a = ADDUCTS.get(s['adduct'])
            if a:
                ms.append((s['precursor_mz'] * a['z'] - a['delta']) / a['mult'])
        if len(ms) < 2:
            return self.result(True, 0.0, 0.0, 'één spectrum: niets te vergelijken')
        spread = (max(ms) - min(ms)) / (sum(ms) / len(ms)) * 1e6
        return self.result(spread <= 10.0, spread, 0.0, f'spreiding neutrale massa {spread:.1f} ppm over {len(ms)} spectra')


@register
class G1HCRatio(Rule):
    """G1: H/C ratio within 0.2-3.1 (Seven Golden Rules, rule 4, common range)."""
    rule_id, version, action = 'G1_hc_ratio', '1', 'SOFT'
    inputs = ('formula',)
    tolerance = '0.2 <= H/C <= 3.1'
    feature_name = 'f_hc_out'

    def apply(self, c):
        if not c.formula:
            return self.result(True, None, 0.0, 'geen formule')
        f = V0.parse_formula(c.formula)
        if not f.get('C'):
            return self.result(False, None, 1.0, 'geen koolstof')
        r = f.get('H', 0) / f['C']
        ok = 0.2 <= r <= 3.1
        return self.result(ok, r, 0.0 if ok else 1.0, f'H/C {r:.2f}' + ('' if ok else ': buiten 0,2-3,1'))


@register
class G2HeteroRatios(Rule):
    """G2: heteroatom/C ratios within the common ranges (Seven Golden Rules, rule 5)."""
    rule_id, version, action = 'G2_hetero_ratios', '1', 'SOFT'
    inputs = ('formula',)
    LIM = {'N': 1.3, 'O': 1.2, 'P': 0.3, 'S': 0.8, 'F': 1.5, 'Cl': 0.8, 'Br': 0.8}
    tolerance = 'N/C<=1.3 O/C<=1.2 P/C<=0.3 S/C<=0.8 F/C<=1.5 Cl/C<=0.8 Br/C<=0.8'
    feature_name = 'f_hetero_viol'

    def apply(self, c):
        if not c.formula:
            return self.result(True, None, 0.0, 'geen formule')
        f = V0.parse_formula(c.formula)
        cc = f.get('C', 0) or 1e-9
        viol = [f'{el}/C {f[el] / cc:.2f}' for el, lim in self.LIM.items() if f.get(el, 0) / cc > lim]
        return self.result(not viol, len(viol), float(len(viol)), 'binnen de verhoudingen' if not viol else 'buiten: ' + ', '.join(viol))


@register
class G3ElementSet(Rule):
    """G3: elements outside CHNOPS + halogens (B, Si, Se, Na, K, metals) are rare in the test population."""
    rule_id, version, action = 'G3_element_set', '1', 'SOFT'
    inputs = ('formula',)
    tolerance = 'elements in C,H,N,O,P,S,F,Cl,Br,I'
    feature_name = 'f_elem_rare'

    def apply(self, c):
        if not c.formula:
            return self.result(True, None, 0.0, 'geen formule')
        rare = sorted(set(V0.parse_formula(c.formula)) - CHNOPS_HAL)
        return self.result(not rare, len(rare), float(bool(rare)), 'CHNOPS + halogenen' if not rare else 'zeldzame elementen: ' + ','.join(rare))


def _subformula_masses(ion_counts, max_mass):
    """Sorted masses of every sub-formula of the ion formula up to max_mass (numpy outer sums with pruning)."""
    arr = np.zeros(1)
    for el, n in sorted(ion_counts.items(), key=lambda kv: -MASS[kv[0]]):
        if n <= 0:
            continue
        arr = (arr[:, None] + MASS[el] * np.arange(n + 1)[None, :]).ravel()
        arr = arr[arr <= max_mass + 0.01]
        if arr.size > 4_000_000:
            return None
    return np.sort(arr)


@register
class R6FragmentCoverage(Rule):
    """R6 (light): share of the top-10 peak intensity explained by a sub-formula of the candidate's ion formula."""
    rule_id, version, action = 'R6_fragment_coverage', '1', 'SOFT'
    inputs = ('ms2_mzs', 'ms2_normalized_intensities', 'adduct', 'formula')
    tolerance = 'abs(error) <= max(10 ppm, 0.002 Da); peaks below precursor - 0.5 Da'
    feature_name, feature_sign = 'f_frag_cov', 1

    def apply(self, c):
        if not c.formula or c.formula_charge != 0:
            return self.result(True, None, 0.0, 'niet toetsbaar: geen neutrale formule')
        base = V0.parse_formula(c.formula)
        covs = []
        for s in c.spectra:
            if s['adduct'] not in ADDUCT_ATOMS or not len(s['mzs']):
                continue
            key = ('r6', c.formula, s['adduct'], s['spectrum_id'])
            if key in c.cache:
                covs.append(c.cache[key])
                continue
            ion = dict(base)
            for el, d in ADDUCT_ATOMS[s['adduct']].items():
                ion[el] = ion.get(el, 0) + d
            if any(v < 0 for v in ion.values()):
                continue
            mz, it = np.asarray(s['mzs'], float), np.asarray(s['ints'], float)
            sel = mz < s['precursor_mz'] - 0.5
            mz, it = mz[sel], it[sel]
            if not mz.size:
                continue
            top = np.argsort(-it)[:10]
            mz, it = mz[top], it[top]
            sub = _subformula_masses(ion, float(mz.max()) + 2.0)
            if sub is None:
                continue
            charge_shift = -E if ADDUCTS[s['adduct']]['mode'] == 'positive' else E
            target = mz - charge_shift            # neutral sub-formula mass that gives this ion m/z
            tol = np.maximum(target * 10e-6, 0.002)
            j = np.clip(np.searchsorted(sub, target), 1, len(sub) - 1)
            err = np.minimum(np.abs(sub[j] - target), np.abs(sub[j - 1] - target))
            cov = float(it[err <= tol].sum() / it.sum()) if it.sum() > 0 else 0.0
            c.cache[key] = cov
            covs.append(cov)
        if not covs:
            return self.result(True, None, 0.0, 'niet toetsbaar (adduct of pieken)')
        v = float(np.mean(covs))
        return self.result(v >= 0.5, v, v, f'{100 * v:.0f}% van de top-10-intensiteit verklaard door subformules')


def explain_peaks(formula, spectrum, n=10):
    """The n strongest peaks of one spectrum with the best sub-formula of `formula` as an ion (logging only, no ranker input).

    Returns {mz: (ion, ppm)} for explained peaks; the precursor region (within 0.5 Da) is labelled 'precursor'. Sub-formulas
    with a double-bond equivalent below -0.5 are skipped; of the remaining ones within max(10 ppm, 0.002 Da) the closest wins."""
    out = {}
    mz, it = np.asarray(spectrum['mzs'], float), np.asarray(spectrum['ints'], float)
    if not mz.size:
        return out
    top = np.argsort(-it)[:n]
    for j in top:
        if abs(mz[j] - spectrum['precursor_mz']) <= 0.5:
            out[float(mz[j])] = ('precursor', (mz[j] - spectrum['precursor_mz']) / spectrum['precursor_mz'] * 1e6)
    ad = spectrum['adduct']
    if not formula or ad not in ADDUCT_ATOMS:
        return out
    ion = dict(V0.parse_formula(formula))
    for el, d in ADDUCT_ATOMS[ad].items():
        ion[el] = ion.get(el, 0) + d
    if any(v < 0 for v in ion.values()):
        return out
    els = sorted([e for e, v in ion.items() if v > 0], key=lambda e: -MASS[e])
    mass, code = np.zeros(1), np.zeros(1, np.int64)
    lim = float(mz[top].max()) + 2.0
    for el in els:
        k = np.arange(ion[el] + 1)
        mass = (mass[:, None] + MASS[el] * k[None, :]).ravel()
        code = (code[:, None] * (ion[el] + 1) + k[None, :]).ravel()
        keep = mass <= lim
        mass, code = mass[keep], code[keep]
        if mass.size > 4_000_000:
            return out
    o = np.argsort(mass)
    mass, code = mass[o], code[o]
    positive = ADDUCTS[ad]['mode'] == 'positive'
    for j in top:
        x = float(mz[j])
        if x in out:
            continue
        target = x + (E if positive else -E)
        tol = max(target * 10e-6, 0.002)
        best = None
        for i in range(int(np.searchsorted(mass, target - tol)), int(np.searchsorted(mass, target + tol, 'right'))):
            c, cnt = int(code[i]), {}
            for el in reversed(els):
                c, cnt[el] = divmod(c, ion[el] + 1)
            unsat = 1 + cnt.get('C', 0) + cnt.get('Si', 0) + (cnt.get('N', 0) + cnt.get('P', 0)) / 2 - sum(cnt.get(e, 0) for e in ('H', 'F', 'Cl', 'Br', 'I', 'Na', 'K')) / 2
            if unsat < -0.5:
                continue
            err = (target - mass[i]) / x * 1e6
            if best is None or abs(err) < abs(best[1]):
                name = ''.join(f"{e}{cnt[e] if cnt[e] > 1 else ''}" for e in ('C', 'H', *sorted(set(els) - {'C', 'H'})) if cnt.get(e))
                best = (name + ('+' if positive else '-'), err)
        if best:
            out[x] = best
    return out


def candidate_context(smiles, spectra, cache):
    """CandidateContext from a SMILES and the case's spectra (RDKit needed)."""
    from rdkit import Chem, RDLogger
    from rdkit.Chem.Descriptors import ExactMolWt
    from rdkit.Chem.rdMolDescriptors import CalcMolFormula
    RDLogger.DisableLog('rdApp.*')
    mol = Chem.MolFromSmiles(smiles) if smiles else None
    formula, charge, mass = None, 0, None
    if mol is not None:
        charge = Chem.GetFormalCharge(mol)
        formula = re.sub(r'[+-]\d*$', '', CalcMolFormula(mol))   # 'C5H12N+' -> 'C5H12N'; neutral formulas are unchanged
        try:
            V0.parse_formula(formula) if formula else None
        except ValueError:
            formula = None
        mass = float(ExactMolWt(mol))
    return CandidateContext(smiles=smiles, formula=formula, formula_charge=int(charge), exact_mass=mass, mol=mol, spectra=spectra, cache=cache)


def _selftest():
    sp = [{'spectrum_id': 's1', 'precursor_mz': 195.087652, 'adduct': '[M+H]+', 'ionization_mode': 'positive',
           'mzs': [138.0662, 110.0713, 195.0877], 'ints': [1.0, 0.4, 0.2]}]
    c = candidate_context('CN1C=NC2=C1C(=O)N(C(=O)N2C)C', sp, {})
    assert c.formula == 'C8H10N4O2', c.formula
    r = {x.rule_id: x for x in (R(). apply(c) for R in (R1Mass, R3DBE, R4Nitrogen, G1HCRatio, R6FragmentCoverage))}
    assert r['R1_mass'].feature == 0.0 and r['R3_dbe'].ok and r['R4_nitrogen'].ok and r['G1_hc_ratio'].ok
    assert r['R6_fragment_coverage'].value > 0.9, r['R6_fragment_coverage']   # caffeine: 138.0662 = C6H8N3O+ (loss of CH3NCO), 110.0713 = C5H8N3+
    x = explain_peaks('C8H10N4O2', sp[0])
    assert x[138.0662][0] == 'C6H8N3O+' and x[110.0713][0] == 'C5H8N3+' and x[195.0877][0] == 'precursor', x
    assert explain_peaks('C8H10N4O2', {**sp[0], 'mzs': [100.5], 'ints': [1.0]}) == {}   # no sub-formula near 100.5
    print('jev.rules selftest OK')


if __name__ == '__main__':
    _selftest()
