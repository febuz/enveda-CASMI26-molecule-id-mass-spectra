"""Neutral mass from precursor and adduct: the production functions, verbatim (zcode, 05-12, issue #56).

Source of the three functions: experiments/campaign_20261117/numeric_contract.py on main, sha256
48f93bafacaf09f9498b27b66833a09df7658b128c1d9eb7a551ca35e3adb5c6 (asserted by make_mass_module.py). RDKit is not needed here: the periodic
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
ELECTRON = 0.000548579909065

_ISOTOPE_MASS = {
 "H": 1.007825032,
 "He": 4.002603254,
 "Li": 7.01600455,
 "Be": 9.0121822,
 "B": 11.0093054,
 "C": 12.0,
 "N": 14.003074,
 "O": 15.99491462,
 "F": 18.99840322,
 "Ne": 19.99244018,
 "Na": 22.98976928,
 "Mg": 23.9850417,
 "Al": 26.98153863,
 "Si": 27.97692653,
 "P": 30.97376163,
 "S": 31.972071,
 "Cl": 34.96885268,
 "Ar": 39.96238312,
 "K": 38.96370668,
 "Ca": 39.96259098,
 "Sc": 44.9559119,
 "Ti": 47.9479463,
 "V": 50.9439595,
 "Cr": 51.9405075,
 "Mn": 54.9380451,
 "Fe": 55.9349375,
 "Co": 58.933195,
 "Ni": 57.9353429,
 "Cu": 62.9295975,
 "Zn": 63.9291422,
 "Ga": 68.9255736,
 "Ge": 73.9211778,
 "As": 74.9215965,
 "Se": 79.9165213,
 "Br": 78.9183371,
 "Kr": 83.911507,
 "Rb": 84.91178974,
 "Sr": 87.9056121,
 "Y": 88.9058483,
 "Zr": 89.9047044,
 "Nb": 92.9063781,
 "Mo": 97.9054082,
 "Tc": 96.906365,
 "Ru": 101.9043493,
 "Rh": 102.905504,
 "Pd": 105.903486,
 "Ag": 106.905097,
 "Cd": 113.9033585,
 "In": 114.903878,
 "Sn": 119.9021947,
 "Sb": 120.9038157,
 "Te": 129.9062244,
 "I": 126.904473,
 "Xe": 131.9041535,
 "Cs": 132.9054519,
 "Ba": 137.9052472,
 "La": 138.9063533,
 "Ce": 139.9054387,
 "Pr": 140.9076528,
 "Nd": 141.9077233,
 "Pm": 144.912749,
 "Sm": 151.9197324,
 "Eu": 152.9212303,
 "Gd": 157.9241039,
 "Tb": 158.9253468,
 "Dy": 163.9291748,
 "Ho": 164.9303221,
 "Er": 165.9302931,
 "Tm": 168.9342133,
 "Yb": 173.9388621,
 "Lu": 174.9407718,
 "Hf": 179.94655,
 "Ta": 180.9479958,
 "W": 183.9509312,
 "Re": 186.9557531,
 "Os": 191.9614807,
 "Ir": 192.9629264,
 "Pt": 194.9647911,
 "Au": 196.9665687,
 "Hg": 201.970643,
 "Tl": 204.9744275,
 "Pb": 207.9766521,
 "Bi": 208.9803987,
 "Po": 208.9824304,
 "At": 209.987148,
 "Rn": 222.0175706,
 "Fr": 223.0197359,
 "Ra": 226.0254026,
 "Ac": 227.0277521,
 "Th": 232.0380553,
 "Pa": 231.035884,
 "U": 238.0507882,
 "Np": 236.04657,
 "Pu": 238.0495599,
 "Am": 241.0568291,
 "Cm": 243.0613891,
 "Bk": 247.070307,
 "Cf": 249.0748535,
 "Es": 252.08298,
 "Fm": 257.095105,
 "Md": 258.098431,
 "No": 259.10103,
 "Lr": 262.10963,
 "Rf": 267.12153,
 "Db": 268.12545,
 "Sg": 271.13347,
 "Bh": 270.13362,
 "Hs": 269.13406,
 "Mt": 278.15481,
 "Ds": 281.16206,
 "Rg": 281.16537,
 "Cn": 285.17411,
 "Nh": 284.17873,
 "Fl": 289.19042,
 "Mc": 288.19274,
 "Lv": 293.20449,
 "Ts": 292.20746,
 "Og": 294.21392
}

@lru_cache(maxsize=100000)
def formula_mass(f):
 if not isinstance(f,str):return np.nan
 parts=re.findall(r'([A-Z][a-z]?)(\d*)',f)
 if ''.join(e+n for e,n in parts)!=f:return np.nan
 try:return sum(PT.GetMostCommonIsotopeMass(e)*int(n or 1) for e,n in parts)
 except RuntimeError:return np.nan


@lru_cache(maxsize=1000)
def adduct(a):
 if not isinstance(a,str):return None
 p=re.fullmatch(r'\[(\d*)M([^\]]*)\](\d*)([+-])',a)
 if not p:return None
 parts=re.findall(r'([+-])(\d*)([A-Z][A-Za-z0-9]*)',p[2])
 if ''.join(s+n+f for s,n,f in parts)!=p[2]:return None
 delta=sum((1 if s=='+' else -1)*int(n or 1)*formula_mass(f) for s,n,f in parts)
 return int(p[1] or 1),delta,int(p[3] or 1)*(1 if p[4]=='+' else -1)


def neutral_mass(mz,a):
 v=adduct(a)
 if v is None:return np.nan
 n,delta,z=v;return (float(mz)*abs(z)-delta+z*ELECTRON)/n


def neutral_mass_index(precursor, adduct_name, mode):
    """Neutral mass for an adduct string from recovered_prepare.common.ADDUCTS; the unknown adduct falls back by ion mode."""
    if adduct_name == '<unk>':
        adduct_name = '[M+H]+' if mode > 0 else '[M-H]-'
    return float(neutral_mass(float(precursor), adduct_name)), adduct_name
