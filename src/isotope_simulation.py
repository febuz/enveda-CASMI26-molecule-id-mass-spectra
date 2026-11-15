"""Composition-constrained nominal MS1 isotope envelopes, not MS/MS truth.

Natural isotope abundances and masses come from the pinned RDKit periodic table.
Each nominal isotope bin reports its probability-weighted exact-mass centroid.
Fine isotope structure inside a bin is intentionally unresolved and labelled.
"""
import re
import numpy as np
from rdkit import Chem
PT=Chem.GetPeriodicTable();ELECTRON=.000548579909065
SUPPORTED=set('C H N O P S F Cl Br I Si Na K Mg'.split())

def composition(formula):
 parts=re.findall(r'([A-Z][a-z]?)(\d*)',formula)
 if ''.join(e+n for e,n in parts)!=formula:raise ValueError('Unsupported formula syntax')
 if any(e not in SUPPORTED for e,_ in parts):raise ValueError('Unsupported isotope element')
 return {e:int(n or 1) for e,n in parts}

def envelope(formula,max_order=32,adduct='[M+H]+'):
 comp=composition(formula);p=np.zeros(max_order+1);moment=np.zeros_like(p);p[0]=1.;base=0.
 for symbol,count in comp.items():
  z=PT.GetAtomicNumber(symbol);m0=PT.GetMostCommonIsotopeMass(z);base+=count*m0
  isotopes=[]
  for number in range(1,301):
   abundance=PT.GetAbundanceForIsotope(z,number)/100
   if abundance<=0:continue
   delta=PT.GetMassForIsotope(z,number)-m0;order=int(round(delta))
   if order<0:raise ValueError('Element has abundant isotopes lighter than the chosen monoisotope')
   isotopes.append((order,delta,abundance))
  norm=sum(a for _,_,a in isotopes)
  if norm<=0:raise ValueError('No natural isotope data')
  for _ in range(count):
   newp=np.zeros_like(p);newm=np.zeros_like(moment)
   for shift,delta,abundance in isotopes:
    if shift>max_order:continue
    n=max_order+1-shift;weight=abundance/norm
    newp[shift:]+=p[:n]*weight;newm[shift:]+=(moment[:n]+p[:n]*delta)*weight
   p,moment=newp,newm
 proton=PT.GetMostCommonIsotopeMass('H')-ELECTRON
 if adduct=='[M+H]+':offset=proton
 elif adduct=='[M-H]-':offset=-proton
 else:raise ValueError('Only protonated/deprotonated MS1 simulation implemented')
 keep=p>=1e-8;mass=base+offset+moment[keep]/p[keep]
 return {'mzs':mass,'relative_intensities':p[keep]/p.max(),'probabilities':p[keep],
  'nominal_orders':np.flatnonzero(keep),'retained_probability':float(p.sum()),
  'monoisotopic_neutral_mass':float(base),'ms_level':1,'origin':'simulated_physics',
  'resolution':'Nominal isotope bins with probability-weighted mass centroids; fine structure unresolved'}

def sample_checks():
 c=envelope('C');prob=c['probabilities'];expected=PT.GetAbundanceForIsotope(6,13)/100
 assert np.isclose(prob[1],expected,atol=1e-12)
 assert np.isclose(c['mzs'][1]-c['mzs'][0],PT.GetMassForIsotope(6,13)-12,atol=1e-9)
 cl=envelope('Cl2');a=PT.GetAbundanceForIsotope(17,35)/100;b=PT.GetAbundanceForIsotope(17,37)/100
 assert np.allclose(cl['probabilities'],[a*a,2*a*b,b*b],atol=1e-12)
 assert np.isclose(cl['retained_probability'],1,atol=1e-12)
 return {'carbon13_mass_and_abundance':True,'chlorine_binomial_pattern':True,'probability_conservation':True}
