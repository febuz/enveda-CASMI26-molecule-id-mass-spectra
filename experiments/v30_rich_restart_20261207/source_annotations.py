"""Bind external structural hypotheses to the same official metric candidate, never truth."""
from rdkit import Chem
from identities import identities,research_fingerprints


def bind_variant(panel_smiles,source_smiles,provenance):
    panel=identities(panel_smiles)
    source,source_free,source_rich=research_fingerprints(source_smiles)
    _,panel_free,panel_rich=research_fingerprints(panel_smiles)
    if panel['metric_key']!=source['metric_key']:
        raise ValueError('Source annotation does not bind to the same official metric identity')
    if abs(panel['exact_mass']-source['exact_mass'])>1e-6 or panel['formula']!=source['formula']:
        raise ValueError('Source annotation differs in exact mass or formula')
    molecule=Chem.MolFromSmiles(panel_smiles);Chem.RemoveStereochemistry(molecule)
    other=Chem.MolFromSmiles(source_smiles);Chem.RemoveStereochemistry(other)
    stereo_only=Chem.MolToSmiles(molecule,isomericSmiles=True)==Chem.MolToSmiles(other,isomericSmiles=True)
    return {'panel_identity':panel,'source_identity':source,'provenance':dict(provenance),
            'same_nonstereo_representation':stereo_only,
            'source_annotation_is_query_ground_truth':False,
            'evidence_family':'source_structural_annotation_not_spectral_identity',
            'feature_delta':{'nonchiral_changed_bits':int((source_free!=panel_free).sum()),
                             'chiral_changed_bits':int((source_rich!=panel_rich).sum()),
                             'source_assigned_centres':source['assigned_atom_centres'],
                             'source_unassigned_centres':source['unassigned_atom_centres'],
                             'source_stereo_bonds':source['stereo_bond_count']}}
