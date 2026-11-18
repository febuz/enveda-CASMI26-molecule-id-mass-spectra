"""Untrained bond-cut mass heuristics for ablation, not a physical CID simulator.

Uses candidate connectivity and observed spectra only. Original atom hydrogens are
retained after each single, acyclic bond cut; ion/hydrogen-transfer hypotheses are
approximate. No NIST data, target labels, or learned weights are used.
"""
from functools import lru_cache
import numpy as np
from rdkit import Chem
from numeric_contract import clean_peaks, adduct, ELECTRON

NAMES=['cut_intensity_coverage','cut_peak_coverage','cut_top10_coverage',
       'cut_log_hypotheses','cut_match_precision','loss_intensity_coverage',
       'cut_applicable','cut_spectrum_count']
PT=Chem.GetPeriodicTable();H=PT.GetMostCommonIsotopeMass('H')
LOSSES=[{'H':2,'O':1},{'C':1,'O':1},{'C':1,'O':2},{'N':1,'H':3},
        {'C':1,'H':2,'O':1},{'C':1,'H':4,'O':1},{'C':6,'H':10,'O':5},
        {'S':1,'O':3},{'H':3,'P':1,'O':4}]

@lru_cache(maxsize=40000)
def hypotheses(smiles):
 m=Chem.MolFromSmiles(smiles)
 if m is None or len(Chem.GetMolFrags(m))!=1:return np.array([]),np.array([])
 atoms=list(m.GetAtoms());n=len(atoms);adj=[[] for _ in atoms];counts={}
 atom_mass=[]
 for a in atoms:
  symbol=a.GetSymbol();counts[symbol]=counts.get(symbol,0)+1
  counts['H']=counts.get('H',0)+a.GetTotalNumHs()
  isotope=a.GetIsotope()
  am=PT.GetMassForIsotope(a.GetAtomicNum(),isotope) if isotope else PT.GetMostCommonIsotopeMass(a.GetAtomicNum())
  atom_mass.append(am+a.GetTotalNumHs()*H)
 for b in m.GetBonds():
  i,j=b.GetBeginAtomIdx(),b.GetEndAtomIdx();adj[i].append(j);adj[j].append(i)
 eligible=[b for b in m.GetBonds() if not b.IsInRing() and b.GetBondType()==Chem.BondType.SINGLE]
 eligible.sort(key=lambda b:(not any(m.GetAtomWithIdx(i).GetAtomicNum() in (7,8,15,16) for i in (b.GetBeginAtomIdx(),b.GetEndAtomIdx())),b.GetIdx()))
 masses=[]
 for b in eligible[:16]:
  a,z=b.GetBeginAtomIdx(),b.GetEndAtomIdx();seen={a};todo=[a]
  while todo:
   i=todo.pop()
   for j in adj[i]:
    if (i==a and j==z) or (i==z and j==a):continue
    if j not in seen:seen.add(j);todo.append(j)
  if len(seen)==n:continue
  for group in (seen,set(range(n))-seen):
   mass=sum(atom_mass[i] for i in group)
   if mass>12:masses.append(mass)
 loss=[sum(PT.GetMostCommonIsotopeMass(e)*c for e,c in comp.items()) for comp in LOSSES
       if all(counts.get(e,0)>=c for e,c in comp.items())]
 return np.unique(masses),np.asarray(loss)

def matches(observed,predicted):
 if not len(observed) or not len(predicted):return np.zeros(len(observed),bool)
 p=np.sort(predicted);j=np.searchsorted(p,observed);lo=np.clip(j-1,0,len(p)-1);hi=np.clip(j,0,len(p)-1)
 error=np.minimum(abs(observed-p[lo]),abs(observed-p[hi]))
 return error<=np.maximum(.003,abs(observed)*20e-6)

def score(smiles,spectra):
 masses,losses=hypotheses(smiles);rows=[]
 for q in spectra:
  peaks,intensity=clean_peaks(q['ms2_mzs'],q['ms2_normalized_intensities'],q['precursor_mz'])
  parsed=adduct(q['adduct'])
  if not parsed or abs(parsed[2])!=1 or not len(peaks):continue
  _,delta,z=parsed
  # Radical and +/- one H transfer hypotheses, plus precursor adduct retention.
  ion_masses=np.unique(np.concatenate([masses-z*ELECTRON,masses+z*(H-ELECTRON),masses+delta-z*ELECTRON]))
  ion_masses=ion_masses[(ion_masses>0)&(ion_masses<q['precursor_mz']-1)]
  hit=matches(peaks,ion_masses);loss_hit=matches(float(q['precursor_mz'])-peaks,losses)
  top=np.argsort(-intensity,kind='stable')[:10];total=max(float(intensity.sum()),1e-12)
  rows.append([float(intensity[hit].sum())/total,float(hit.mean()),float(hit[top].mean()),
     np.log1p(len(ion_masses)),float(hit.sum())/max(len(ion_masses),1),
     float(intensity[loss_hit].sum())/total,float(bool(len(masses))),1.])
 if not rows:return np.zeros(len(NAMES),np.float32)
 values=np.mean(rows,axis=0);values[-1]=len(rows);return values.astype(np.float32)

def sample_checks():
 mass,_=hypotheses('CCO')
 assert np.min(abs(mass-(12+3*H)))<1e-8
 assert np.min(abs(mass-(24+5*H)))<1e-8
 q={'ms2_mzs':[31.01839,29.038576],'ms2_normalized_intensities':[1,.5],
    'precursor_mz':47.04914,'adduct':'[M+H]+'}
 a=score('CCO',[q]);b=score('CCO',[{**q,'ms2_mzs':q['ms2_mzs'][::-1],
    'ms2_normalized_intensities':[5,10]}])
 assert np.allclose(a,b)
 assert not np.any(score('invalid',[]))
 assert matches(np.array([100.002]),np.array([100.])).item()
 assert not matches(np.array([100.01]),np.array([100.])).item()
 return {'ethanol_mass_check':True,'intensity_scale_order_invariant':True,
         'invalid_and_empty_handled':True,'ppm_absolute_tolerance_checked':True}

if __name__=='__main__':print(sample_checks())
