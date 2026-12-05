"""Unchanged production chemistry functions, isolated from dataframe dependencies."""
from functools import lru_cache
import re
import numpy as np
from rdkit import Chem
from rdkit.Chem.MolStandardize import rdMolStandardize
TAUT=rdMolStandardize.TautomerEnumerator();PT=Chem.GetPeriodicTable();ELECTRON=.000548579909065
KNOWN_IDENTITIES={}

@lru_cache(maxsize=100000)
def identity(s):
 if s in KNOWN_IDENTITIES:return KNOWN_IDENTITIES[s]
 try:
  m=Chem.MolFromSmiles(s)
  if m is None:return None
  Chem.RemoveStereochemistry(m);m=TAUT.Canonicalize(m)
  k=Chem.MolToInchiKey(m)
  return (k[:14],Chem.MolToSmiles(m,isomericSmiles=False)) if k else None
 except (RuntimeError,ValueError,TypeError):return None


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
