"""Fingerprint canonical chemistry without requiring a lossless SMILES roundtrip."""
import numpy as np
from rdkit import Chem
from rdkit.Chem.MolStandardize import rdMolStandardize


def canonical_bits(source_smiles, canonical_smiles, metric_key, generator):
    mol = Chem.MolFromSmiles(canonical_smiles)
    reason = None
    if mol is None or Chem.MolToInchiKey(mol)[:14] != metric_key:
        reason = 'canonical_smiles_roundtrip_failed' if mol is None else 'canonical_smiles_metric_mismatch'
        mol = Chem.MolFromSmiles(source_smiles)
        if mol is None:
            raise ValueError('invalid original source structure')
        Chem.RemoveStereochemistry(mol)
        mol = rdMolStandardize.TautomerEnumerator().Canonicalize(mol)
        if Chem.MolToInchiKey(mol)[:14] != metric_key:
            raise ValueError('direct canonical molecule does not match crosswalk metric')
    return generator.GetFingerprintAsNumPy(mol).astype(np.float32), reason
