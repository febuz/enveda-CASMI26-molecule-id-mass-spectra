"""Canonical molecular graphs and measured peak sets; no learned weights."""
import hashlib
import math
import numpy as np
from rdkit import Chem, RDLogger
from rdkit.Chem.MolStandardize import rdMolStandardize

RDLogger.DisableLog('rdApp.*')


def xce_molecule(smiles):
    mol=Chem.MolFromSmiles(smiles)
    if mol is None: return None
    mol=Chem.RemoveHs(mol)
    Chem.RemoveStereochemistry(mol)
    return rdMolStandardize.TautomerEnumerator().Canonicalize(mol)


def xce_identity(smiles):
    mol=xce_molecule(smiles)
    assert mol is not None
    return Chem.MolToInchiKey(mol)[:14]


def xce_graph(smiles):
    mol=xce_molecule(smiles)
    if (mol is None or not 1<=mol.GetNumAtoms()<=60 or len(Chem.GetMolFrags(mol))!=1
        or Chem.GetFormalCharge(mol)!=0
        or any(a.GetAtomicNum() not in (6,7,8,15,16) or a.GetNumRadicalElectrons() for a in mol.GetAtoms())):
        return None
    atoms=np.zeros((60,9),np.float32); bonds=np.zeros((60,60),np.uint8)
    for i,a in enumerate(mol.GetAtoms()):
        atoms[i]=[a.GetAtomicNum(),a.GetDegree()/4,a.GetTotalNumHs()/4,a.GetFormalCharge()/2,
                  a.GetIsAromatic(),a.IsInRing(),a.GetHybridization()==Chem.HybridizationType.SP2,
                  a.GetHybridization()==Chem.HybridizationType.SP3,a.GetMass()/100]
    for bond in mol.GetBonds():
        kind=4 if bond.GetIsAromatic() else min(3,int(bond.GetBondTypeAsDouble()))
        a,b=bond.GetBeginAtomIdx(),bond.GetEndAtomIdx(); bonds[a,b]=bonds[b,a]=kind
    distance=np.full((60,60),9,np.uint8); n=mol.GetNumAtoms()
    distance[:n,:n]=np.minimum(Chem.GetDistanceMatrix(mol),9).astype(np.uint8)
    return atoms,distance,bonds,Chem.MolToInchiKey(mol)[:14]


def xce_peak_record(row):
    precursor=float(row['precursor_mz'])
    adduct=row['adduct']
    pairs=[(float(m),float(i)) for m,i in zip(row['ms2_mzs'] or [],row['ms2_normalized_intensities'] or [])
           if m is not None and i is not None and math.isfinite(m) and math.isfinite(i)
           and i>0 and 5<m<precursor-1.5]
    pairs=sorted(pairs,key=lambda p:(-p[1],p[0]))[:96]
    peaks=np.zeros((96,2),np.float64)
    if pairs:
        values=np.asarray(pairs,np.float64); values[:,1]/=values[:,1].max()
        peaks[:len(values)]=values
    ce=row.get('collision_energy_ev')
    if isinstance(ce,(list,tuple)):
        finite=[float(v) for v in ce if v is not None and math.isfinite(float(v))]
        ce=sum(finite)/len(finite) if finite else None
    try: ce=float(ce)
    except (TypeError,ValueError): ce=float('nan')
    missing=not math.isfinite(ce)
    inst=1+int(hashlib.sha256(str(row.get('instrument_type') or '').encode()).hexdigest()[:8],16)%64
    metadata=np.array([precursor/1000,0 if missing else ce/100,float(missing),
                       -1 if adduct=='[M-H]-' else 1,inst,
                       0 if adduct=='[M+H]+' else 1 if adduct=='[M-H]-' else 2],np.float64)
    return peaks,metadata,bool(pairs) and adduct in ('[M+H]+','[M-H]-')
