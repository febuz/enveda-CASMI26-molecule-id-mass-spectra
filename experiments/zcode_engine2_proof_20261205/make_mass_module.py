"""Generate engine2_mass.py: the production neutral-mass functions, verbatim, with a frozen isotope table (zcode, 05-12).

`formula_mass`, `adduct` and `neutral_mass` are copied as source text from the production module
experiments/campaign_20261117/numeric_contract.py, so engine 2 uses exactly the definition of the submission. Only the
periodic table is replaced by a stand-in that returns the values RDKit 2026.03.3 returns; parity is asserted here.
Usage: python make_mass_module.py
"""
from pathlib import Path
import hashlib, json, re, sys
import numpy as np
import rdkit
from rdkit import Chem

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PRODUCTION = ROOT/'experiments/campaign_20261117/numeric_contract.py'
ELECTRON = .000548579909065


def between(text, start, stop):
    a = text.index(start); b = text.index(stop, a)
    return text[a:b].rstrip()+'\n\n\n'


def main():
    assert rdkit.__version__ == '2026.03.3'
    production = PRODUCTION.read_text()
    formula = between(production, '@lru_cache(maxsize=100000)\ndef formula_mass', '@lru_cache(maxsize=100000)\ndef heavy_formula')
    adduct = between(production, '@lru_cache(maxsize=1000)\ndef adduct', 'def clean_peaks')
    assert 'def neutral_mass' in adduct and 'PT.GetMostCommonIsotopeMass' in formula
    table = Chem.GetPeriodicTable()
    masses = {table.GetElementSymbol(i): table.GetMostCommonIsotopeMass(i) for i in range(1, 119)}
    module = f'''"""Neutral mass from precursor and adduct: the production functions, verbatim (zcode, 05-12, issue #56).

Source of the three functions: experiments/campaign_20261117/numeric_contract.py on main, sha256
{hashlib.sha256(production.encode()).hexdigest()} (asserted by make_mass_module.py). RDKit is not needed here: the periodic
table is a stand-in that returns exactly what RDKit 2026.03.3 returns for the most common isotope of each element.
"""
from functools import lru_cache
import re
import numpy as np


class _PeriodicTable:
    """Stands in for rdkit.Chem.GetPeriodicTable(); values frozen from RDKit 2026.03.3."""

    def GetMostCommonIsotopeMass(self, element):
        return _ISOTOPE_MASS[element]


PT = _PeriodicTable()
ELECTRON = {ELECTRON!r}

_ISOTOPE_MASS = {json.dumps(masses, indent=1)}

{formula}{adduct}def neutral_mass_index(precursor, adduct_name, mode):
    """Neutral mass for an adduct string from recovered_prepare.common.ADDUCTS; the unknown adduct falls back by ion mode."""
    if adduct_name == '<unk>':
        adduct_name = '[M+H]+' if mode > 0 else '[M-H]-'
    return float(neutral_mass(float(precursor), adduct_name)), adduct_name
'''
    (HERE/'engine2_mass.py').write_text(module)
    # parity with production, which uses RDKit itself
    reference = {'lru_cache': __import__('functools').lru_cache, 're': re, 'np': np, 'PT': Chem.GetPeriodicTable(), 'ELECTRON': ELECTRON}
    sys.path.insert(0, str(HERE)); import engine2_mass as mine
    exec(production[production.index('@lru_cache(maxsize=100000)\ndef formula_mass'):production.index('@lru_cache(maxsize=100000)\ndef heavy_formula')], reference)
    exec(production[production.index('@lru_cache(maxsize=1000)\ndef adduct'):production.index('def clean_peaks')], reference)
    sys.path.insert(0, str(ROOT/'experiments/own_engine2_recovery_20261205'))
    from recovered_prepare.common import ADDUCTS
    cases = [(a, m) for a in ADDUCTS for m in (50.1234, 300.1234567, 1500.5)] + [('[M+3H]3+', 333.3), ('[3M+Na]+', 400.2), ('[M+NH4-2H]+', 200.1)]
    different = 0
    for adduct_name, mz in cases:
        a, b = reference['neutral_mass'](mz, adduct_name), mine.neutral_mass(mz, adduct_name)
        different += not (a == b or (np.isnan(a) and np.isnan(b)))
    assert different == 0, different
    for adduct_name in ADDUCTS:
        assert (reference['adduct'](adduct_name) == mine.adduct(adduct_name)), adduct_name
    print(json.dumps({'written': 'engine2_mass.py', 'elements': len(masses), 'parity_cases': len(cases), 'different': different,
                      'production_sha256': hashlib.sha256(production.encode()).hexdigest()[:16]}))


if __name__ == '__main__':
    sys.exit(main())
