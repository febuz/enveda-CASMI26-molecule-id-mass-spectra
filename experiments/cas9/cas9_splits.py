"""Leakage-resistant structure-family keys and deterministic CAS9 splits."""
import hashlib


SPLIT_SALT = 'cas9_v2_scaffold_split_20261129'


def structure_family_key(smiles, identity):
    """Return (family_key, key_type) for ring or acyclic structures.

    Ring compounds use canonical Bemis-Murcko scaffold SMILES. Acyclic
    compounds use canonical topology after removing atom identity, charge,
    isotope, stereochemistry and bond order. Parse failures are isolated by
    identity and explicitly countable.
    """
    from rdkit import Chem
    from rdkit.Chem.Scaffolds import MurckoScaffold

    mol = Chem.MolFromSmiles(smiles) if isinstance(smiles, str) else None
    if mol is None:
        return 'unparsed:' + str(identity), 'unparsed_identity_fallback'
    scaffold = MurckoScaffold.GetScaffoldForMol(mol)
    if scaffold.GetNumAtoms() > 0:
        key = Chem.MolToSmiles(scaffold, canonical=True, isomericSmiles=False)
        return 'murcko:' + key, 'murcko'

    graph = Chem.RWMol(Chem.RemoveHs(mol))
    for atom in graph.GetAtoms():
        atom.SetAtomicNum(0)
        atom.SetFormalCharge(0)
        atom.SetIsotope(0)
        atom.SetChiralTag(Chem.ChiralType.CHI_UNSPECIFIED)
        atom.SetNoImplicit(True)
    for bond in graph.GetBonds():
        bond.SetBondType(Chem.BondType.SINGLE)
        bond.SetIsAromatic(False)
        bond.SetStereo(Chem.BondStereo.STEREONONE)
    key = Chem.MolToSmiles(graph.GetMol(), canonical=True, isomericSmiles=False)
    return 'acyclic:' + key, 'acyclic_generic_topology'


def build_family_split(identities, smiles, salt=SPLIT_SALT):
    """Return family maps and fixed 80/10/10 identity sets.

    The assignment is by family, not identity, so a family is all in train,
    dev-selection, or confirmation. Identity order cannot change the result.
    """
    if len(identities) != len(smiles):
        raise ValueError('identities and smiles must have equal lengths')
    family_by_id = {}
    kind_by_id = {}
    for identity, value in zip(identities, smiles):
        key, kind = structure_family_key(value, identity)
        family_by_id[identity] = key
        kind_by_id[identity] = kind
    buckets = {
        key: int.from_bytes(hashlib.sha256((salt + ':' + key).encode()).digest()[:8], 'big') % 100
        for key in set(family_by_id.values())
    }
    dev_ids = {identity for identity, key in family_by_id.items() if buckets[key] < 10}
    confirm_ids = {identity for identity, key in family_by_id.items() if 10 <= buckets[key] < 20}
    train_ids = set(family_by_id) - dev_ids - confirm_ids
    family_sets = [
        {family_by_id[identity] for identity in split_ids}
        for split_ids in (train_ids, dev_ids, confirm_ids)
    ]
    if (family_sets[0] & family_sets[1]) or (family_sets[0] & family_sets[2]) or (family_sets[1] & family_sets[2]):
        raise AssertionError('A structure family crossed split boundaries')
    return {
        'family_by_id': family_by_id,
        'kind_by_id': kind_by_id,
        'family_bucket': buckets,
        'train_ids': train_ids,
        'dev_ids': dev_ids,
        'confirm_ids': confirm_ids,
    }
