from functools import lru_cache
import re
import numpy as np
from scipy import sparse
import rdkit
from rdkit import Chem,DataStructs,RDLogger
from rdkit.Chem import rdFingerprintGenerator,Descriptors,rdMolDescriptors
from rdkit.Chem.MolStandardize import rdMolStandardize
assert rdkit.__version__=='2026.03.3'
RDLogger.DisableLog('rdApp.*')
TAUT=rdMolStandardize.TautomerEnumerator();GEN=rdFingerprintGenerator.GetMorganGenerator(radius=2,fpSize=2048,includeChirality=False)
PT=Chem.GetPeriodicTable();ELECTRON=.000548579909065
KNOWN_IDENTITIES={}
FEATURES=['analog','library','coconut','mass_error_ppm','log_candidate_count','mass','logp','tpsa','hbd','hba','rings','rotatable','sp3','heavy','fp_density']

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
def fp(s):
 return GEN.GetFingerprint(Chem.MolFromSmiles(s))


@lru_cache(maxsize=100000)
def formula_mass(f):
 if not isinstance(f,str):return np.nan
 parts=re.findall(r'([A-Z][a-z]?)(\d*)',f)
 if ''.join(e+n for e,n in parts)!=f:return np.nan
 try:return sum(PT.GetMostCommonIsotopeMass(e)*int(n or 1) for e,n in parts)
 except RuntimeError:return np.nan


@lru_cache(maxsize=100000)
def heavy_formula(f):
 """Safe validation prefilter: metric-equal identities have equal heavy atoms.

 Hydrogen/protonation and isotope information cannot be used to rule out aliases.
 Unknown formula syntax is handled by canonicalizing that reference too.
 """
 if not isinstance(f,str):return ''
 parts=re.findall(r'([A-Z][a-z]?)(\d*)',f)
 if ''.join(e+n for e,n in parts)!=f:return ''
 totals={}
 for e,n in parts:
  if e!='H':totals[e]=totals.get(e,0)+int(n or 1)
 return tuple(sorted(totals.items()))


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


def clean_peaks(m,v,precursor,n=128):
 m=np.asarray(m,float);v=np.asarray(v,float)
 ok=np.isfinite(m)&np.isfinite(v)&(m>0)&(v>0)&(abs(m-precursor)>1)
 m=m[ok];v=v[ok]
 if len(v):
  ok=v>=v.max()*.005;m=m[ok];v=v[ok]
 if len(v)>n:
  ix=np.argpartition(v,-n)[-n:];m=m[ix];v=v[ix]
 ix=np.argsort(m);return m[ix],np.sqrt(v[ix]/max(v.max(),1e-9)) if len(v) else v


def spectral_matrix(rows):
 ri=[];ci=[];vv=[];width=16002
 count=0
 for i,(m,v,p) in enumerate(rows):
  m,v=clean_peaks(m,v,p);count=i+1
  for ch,values,w in [(0,m,.7),(1,m+.05,.7),(2,p-m,.3)]:
   bins=np.floor(values/.1).astype(int);ok=(bins>=0)&(bins<width)
   ri.extend([i]*int(ok.sum()));ci.extend((bins[ok]+ch*width).tolist());vv.extend((v[ok]*np.sqrt(w)).tolist())
 mat=sparse.csr_matrix((np.asarray(vv,np.float32),(ri,ci)),shape=(count,width*3))
 norm=np.sqrt(mat.multiply(mat).sum(1)).A.ravel();mat=sparse.diags(1/np.maximum(norm,1e-12))@mat
 return mat.astype(np.float32).tocsr()


@lru_cache(maxsize=50000)
def descriptors(s):
 m=Chem.MolFromSmiles(s);bits=fp(s)
 return np.asarray([Descriptors.ExactMolWt(m),Descriptors.MolLogP(m),rdMolDescriptors.CalcTPSA(m),
    rdMolDescriptors.CalcNumHBD(m),rdMolDescriptors.CalcNumHBA(m),rdMolDescriptors.CalcNumRings(m),
    rdMolDescriptors.CalcNumRotatableBonds(m),rdMolDescriptors.CalcFractionCSP3(m),m.GetNumHeavyAtoms(),bits.GetNumOnBits()/2048],np.float32)


def pair_features(records,mass):
 rows=[]
 for r in records:
  d=descriptors(r['smiles']);err=abs(float(d[0])-mass)/max(abs(mass),1)*1e6 if np.isfinite(mass) else 0
  rows.append([r['analog'],r['library'],int(r['coconut']),err,np.log1p(len(records)),*d])
 return np.asarray(rows,np.float32)


def rrf(scores):
 order=np.argsort(-np.asarray(scores),kind='stable');ranks=np.empty(len(order));ranks[order]=np.arange(1,len(order)+1)
 return 1/(10+ranks)

