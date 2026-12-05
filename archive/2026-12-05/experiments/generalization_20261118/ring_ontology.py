"""Reproducible structural targets for TRAINING/candidate structures, not query truth."""
import hashlib
from rdkit import Chem
from rdkit.Chem import rdMolDescriptors
from rdkit.Chem.Scaffolds import MurckoScaffold
from numeric_contract import identity
FAMILIES=['acyclic','macrocycle','spiro_or_bridged','fused_aromatic','fused_mixed_or_saturated',
          'single_aromatic_ring','single_nonaromatic_heterocycle','single_nonaromatic_carbocycle','multiple_unfused_rings']

def _describe(smiles):
    result=identity(smiles);m=Chem.MolFromSmiles(smiles)
    if result is None or m is None:return None
    Chem.RemoveStereochemistry(m);rings=[set(r) for r in m.GetRingInfo().AtomRings()]
    aromatic=[all(m.GetAtomWithIdx(i).GetIsAromatic() for i in r) for r in rings]
    fused=any(len(a&b)>=2 for i,a in enumerate(rings) for b in rings[i+1:])
    if not rings:family='acyclic'
    elif max(map(len,rings))>=12:family='macrocycle'
    elif rdMolDescriptors.CalcNumSpiroAtoms(m)>0 or rdMolDescriptors.CalcNumBridgeheadAtoms(m)>0:family='spiro_or_bridged'
    elif fused:family='fused_aromatic' if sum(aromatic)>=2 else 'fused_mixed_or_saturated'
    elif len(rings)>1:family='multiple_unfused_rings'
    elif aromatic[0]:family='single_aromatic_ring'
    elif any(m.GetAtomWithIdx(i).GetAtomicNum()!=6 for i in rings[0]):family='single_nonaromatic_heterocycle'
    else:family='single_nonaromatic_carbocycle'
    scaffold=MurckoScaffold.MurckoScaffoldSmiles(mol=m,includeChirality=False)
    if scaffold:group='MURCKO:'+scaffold
    else:
        # Empty Murcko is not one meaningful shared scaffold for every chain.
        generic=MurckoScaffold.MakeScaffoldGeneric(m)
        group='ACYCLIC_TOPOLOGY:'+Chem.MolToSmiles(generic,isomericSmiles=False)
    oxygen_rich=0
    for r in rings:
        if len(r) not in [5,6] or sum(m.GetAtomWithIdx(i).GetAtomicNum()==8 for i in r)!=1:continue
        outside_o={n.GetIdx() for i in r for n in m.GetAtomWithIdx(i).GetNeighbors() if n.GetIdx() not in r and n.GetAtomicNum()==8}
        oxygen_rich+=len(outside_o)>=3
    return {'metric_key':result[0],'ring_family':family,'class_id':FAMILIES.index(family),
        'scaffold_group':hashlib.sha256(group.encode()).hexdigest(),'ring_count':len(rings),
        'oxygen_rich_ring_proxy':oxygen_rich,'proxy_is_not_confirmed_glycoside':True}

def describe(smiles):
    try:return _describe(smiles)
    except (RuntimeError,ValueError,TypeError):return None
