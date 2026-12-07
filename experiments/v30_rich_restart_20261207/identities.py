"""Exact representation for research, separate stereo-free official metric identity."""
import hashlib
from rdkit import Chem, rdBase
from rdkit.Chem import rdFingerprintGenerator,rdMolDescriptors
from rdkit.Chem.MolStandardize import rdMolStandardize


def identities(source_smiles):
    if rdBase.rdkitVersion!='2026.03.3':
        raise RuntimeError('RDKit 2026.03.3 is required')
    mol=Chem.MolFromSmiles(source_smiles)
    if mol is None or not mol.GetNumHeavyAtoms():
        raise ValueError('Invalid source molecule')
    exact=Chem.MolToSmiles(mol,canonical=True,isomericSmiles=True)
    structure_key=Chem.MolToInchiKey(Chem.Mol(mol),options='-W5')
    metric_mol=Chem.Mol(mol)
    Chem.RemoveStereochemistry(metric_mol)
    metric_mol=rdMolStandardize.TautomerEnumerator().Canonicalize(metric_mol)
    metric_key=Chem.MolToInchiKey(metric_mol,options='-W5')
    if len(structure_key)!=27 or len(metric_key)!=27:
        raise ValueError('Unresolved InChI identity')
    assigned=Chem.FindMolChiralCenters(Chem.Mol(mol),includeUnassigned=True,useLegacyImplementation=False)
    stereo_types=(Chem.BondStereo.STEREOE,Chem.BondStereo.STEREOZ,Chem.BondStereo.STEREOCIS,Chem.BondStereo.STEREOTRANS)
    return {'source_smiles':source_smiles,'isomeric_smiles':exact,
            'representation_key':hashlib.sha256(exact.encode()).hexdigest(),
            'structure_key':structure_key,'metric_key':metric_key[:14],
            'exact_mass':rdMolDescriptors.CalcExactMolWt(mol),'formula':rdMolDescriptors.CalcMolFormula(mol),
            'formal_charge':Chem.GetFormalCharge(mol),'isotopic_atoms':sum(a.GetIsotope()!=0 for a in mol.GetAtoms()),
            'assigned_atom_centres':sum(label!='?' for _,label in assigned),
            'unassigned_atom_centres':sum(label=='?' for _,label in assigned),
            'stereo_bond_count':sum(b.GetStereo() in stereo_types for b in mol.GetBonds()),
            'bond_stereo_annotations':[str(b.GetStereo()) for b in mol.GetBonds() if b.GetStereo()!=Chem.BondStereo.STEREONONE],
            'rdkit':rdBase.rdkitVersion}


def research_fingerprints(source_smiles):
    record=identities(source_smiles)
    mol=Chem.MolFromSmiles(record['isomeric_smiles'])
    arrays=[]
    for chirality in (False,True):
        generator=rdFingerprintGenerator.GetMorganGenerator(radius=2,fpSize=2048,includeChirality=chirality)
        arrays.append(generator.GetFingerprintAsNumPy(mol))
    return record,*arrays
