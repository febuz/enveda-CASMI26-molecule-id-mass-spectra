"""27 mutually exclusive structure categories for CASMI spectra.

The label is a function of the molecular graph only. Spectral models must not
see these rule bits, the SMILES, or a fingerprint. Priority is top to bottom:
the first matching rule wins. Rules were checked against AlphaFill CCD names
and the molecules in TESTS before any held-out score was computed.
"""
from __future__ import annotations

from rdkit import Chem
from rdkit import RDLogger

RDLogger.DisableLog("rdApp.*")

CATEGORIES = (
    "inorganic_or_multicomponent",
    "porphyrin",
    "nucleotide",
    "nucleobase",
    "flavin_pterin",
    "steroid",
    "oligosaccharide",
    "monosaccharide",
    "peptide",
    "amino_acid",
    "glycerophospholipid",
    "glycerolipid",
    "sphingolipid",
    "fatty_acyl",
    "macrolide",
    "terpenoid",
    "halogenated",
    "organosulfur",
    "organophosphorus",
    "phenolic",
    "n_heterocycle",
    "aromatic_hydrocarbon",
    "aliphatic_hydrocarbon",
    "carboxylic_acid",
    "alcohol_polyol",
    "amine",
    "other",
)
assert len(CATEGORIES) == 27

ORGANIC = frozenset("H B C N O F Si P S Cl Se Br I".split())
HALOGEN = frozenset("F Cl Br I".split())

def _s(smarts: str):
    mol = Chem.MolFromSmarts(smarts)
    if mol is None:
        raise ValueError(smarts)
    return mol

CYTOSINE = _s("Nc1cc[nH]c(=O)n1")
URACIL = _s("O=c1cc[nH]c(=O)[nH]1")
PHOSPHATE = _s("[P,p](=O)([O,OH])[O,OH]")
GONANE = _s(
    "[#6]1~[#6]~[#6]~[#6]2~[#6]~[#6]~[#6]~[#6]3~[#6]~[#6]~[#6]~[#6]4"
    "~[#6]~[#6]~[#6]~[#6]~[#6]~4~[#6]~[#6]~3~[#6]~[#6]~2~[#6]~1"
)
PTERIDINE = _s("n1c(=O)nc(N)nc2[nH]cnc12")
ISOALLOXAZINE = _s("O=c1[nH0,nH1]c(=O)c2nc3ccccc3[nH0,nH1]c2[nH0,nH1]1")
SUGAR_PYR = _s("[C]1[O][C][C][C][C]1")
SUGAR_FUR = _s("[C]1[O][C][C][C]1")
AA_BACKBONE = _s("[NX3,NX4+][CX4][CX3](=[OX1])[OX2H,OX1-,NX3]")
AMIDE = _s("[CX3](=[OX1])[NX3]")
GLYCEROL = _s("[CH2]([OX2])[CH]([OX2])[CH2][OX2]")
# Sphingoid head HO-CH2-CH(N)-CH(OH)-. The next carbon is often an alkene CH, not CH2.
SPHINGOSINE = _s("[CH2]([OX2])[CH]([NX3,NX4+])[CH]([OX2])")
ACYL = _s("[CX3](=[OX1])[OX2]")
LACTONE = _s("[CX3](=[OX1])[OX2;R]")
PHENOL = _s("[c][OX2H]")
AROMATIC_N_RING = _s("[n;r5,r6]")
CARBOXYL = _s("[CX3](=[OX1])[OX2H1,OX1-]")
ALCOHOL = _s("[CX4][OX2H]")
AMINE = _s("[NX3;!$(NC=O)]")
CHAIN8 = _s("[CH2][CH2][CH2][CH2][CH2][CH2][CH2][CH3,CH2]")


def parse_mol(smiles: str):
    if not isinstance(smiles, str) or not smiles:
        return None
    return Chem.MolFromSmiles(smiles)


def _symbols(mol):
    return [a.GetSymbol() for a in mol.GetAtoms()]


def _sugar_rings(mol) -> int:
    seen = set()
    for query in (SUGAR_PYR, SUGAR_FUR):
        for match in mol.GetSubstructMatches(query):
            key = frozenset(match)
            if key in seen:
                continue
            ring = set(match)
            oxy = 0
            for idx in match:
                atom = mol.GetAtomWithIdx(idx)
                if atom.GetSymbol() != "C":
                    continue
                for nb in atom.GetNeighbors():
                    if nb.GetIdx() not in ring and nb.GetSymbol() == "O":
                        oxy += 1
            if oxy >= 2:
                seen.add(key)
    return len(seen)


def _porphyrin(mol) -> bool:
    rings = mol.GetRingInfo()
    pyrrole_n = 0
    for atom in mol.GetAtoms():
        if atom.GetSymbol() != "N" or not atom.GetIsAromatic():
            continue
        if rings.IsAtomInRingOfSize(atom.GetIdx(), 5):
            pyrrole_n += 1
    big = any(len(ring) >= 15 for ring in rings.AtomRings())
    return pyrrole_n >= 4 and big


def _purine(mol) -> bool:
    rings = [set(r) for r in mol.GetRingInfo().AtomRings()]
    for i, left in enumerate(rings):
        for right in rings[i + 1 :]:
            if len(left & right) < 2 or sorted((len(left), len(right))) != [5, 6]:
                continue
            six, five = (left, right) if len(left) == 6 else (right, left)
            if not all(mol.GetAtomWithIdx(k).GetIsAromatic() for k in six | five):
                continue
            n6 = sum(mol.GetAtomWithIdx(k).GetSymbol() == "N" for k in six)
            n5 = sum(mol.GetAtomWithIdx(k).GetSymbol() == "N" for k in five)
            if n6 >= 2 and n5 >= 1:
                return True
    return False


def _pyrimidine_base(mol) -> bool:
    return mol.HasSubstructMatch(CYTOSINE) or mol.HasSubstructMatch(URACIL)


def _nucleobase(mol) -> bool:
    return _purine(mol) or _pyrimidine_base(mol)


def _steroid(mol) -> bool:
    rings = [tuple(r) for r in mol.GetRingInfo().AtomRings() if len(r) in (5, 6)]
    sets = [set(r) for r in rings]
    fused = [[] for _ in rings]
    for i in range(len(rings)):
        for j in range(i + 1, len(rings)):
            if len(sets[i] & sets[j]) >= 2:
                fused[i].append(j)
                fused[j].append(i)

    def walk(path):
        if len(path) == 4:
            return sorted(len(rings[i]) for i in path) == [5, 6, 6, 6]
        return any(walk(path + [nxt]) for nxt in fused[path[-1]] if nxt not in path)

    return any(walk([i]) for i in range(len(rings)))


def category_of_mol(mol) -> str:
    if mol is None:
        return "other"
    symbols = _symbols(mol)
    nfrag = len(Chem.GetMolFrags(mol))
    if nfrag != 1 or any(s not in ORGANIC for s in symbols) or "C" not in symbols:
        return "inorganic_or_multicomponent"
    if _porphyrin(mol):
        return "porphyrin"
    base = _nucleobase(mol)
    heavy = mol.GetNumHeavyAtoms()
    has_p = "P" in symbols
    if mol.HasSubstructMatch(ISOALLOXAZINE) or mol.HasSubstructMatch(PTERIDINE):
        return "flavin_pterin"
    if base and (has_p or _sugar_rings(mol) >= 1):
        return "nucleotide"
    if base and heavy <= 30 and not has_p:
        return "nucleobase"
    n_rings = mol.GetRingInfo().NumRings()
    if n_rings >= 4 and _steroid(mol):
        return "steroid"
    sugars = _sugar_rings(mol) if "O" in symbols else 0
    if sugars >= 2:
        return "oligosaccharide"
    if sugars == 1 and heavy <= 18:
        return "monosaccharide"
    n_aa = len(mol.GetSubstructMatches(AA_BACKBONE))
    n_amide = len(mol.GetSubstructMatches(AMIDE))
    if n_aa >= 2 or (n_amide >= 2 and n_aa >= 1 and heavy <= 40):
        return "peptide"
    if n_aa == 1 and heavy <= 24:
        return "amino_acid"
    glycerol = mol.HasSubstructMatch(GLYCEROL)
    if glycerol and has_p and mol.HasSubstructMatch(ACYL):
        return "glycerophospholipid"
    if glycerol and mol.HasSubstructMatch(ACYL):
        return "glycerolipid"
    if mol.HasSubstructMatch(SPHINGOSINE) and (mol.HasSubstructMatch(CHAIN8) or heavy >= 18):
        return "sphingolipid"
    rings = n_rings
    n_o = sum(s == "O" for s in symbols)
    n_n = sum(s == "N" for s in symbols)
    if (
        mol.HasSubstructMatch(CHAIN8)
        and (mol.HasSubstructMatch(ACYL) or mol.HasSubstructMatch(CARBOXYL))
        and 1 <= n_o <= 6
        and n_n <= 2
        and rings <= 1
        and not has_p
    ):
        return "fatty_acyl"
    if mol.HasSubstructMatch(LACTONE):
        for ring in mol.GetRingInfo().AtomRings():
            if len(ring) >= 12:
                return "macrolide"
    n_halo = sum(s in HALOGEN for s in symbols)
    c_count = sum(s == "C" for s in symbols)
    if (
        n_n == 0
        and n_halo == 0
        and not has_p
        and "S" not in symbols
        and 10 <= c_count <= 50
        and n_o <= max(4, c_count // 8)
        and (rings >= 1 or sum(b.GetBondType() == Chem.BondType.DOUBLE for b in mol.GetBonds()) >= 2)
    ):
        return "terpenoid"
    if n_halo:
        return "halogenated"
    if "S" in symbols:
        return "organosulfur"
    if has_p:
        return "organophosphorus"
    if mol.HasSubstructMatch(PHENOL):
        return "phenolic"
    if mol.HasSubstructMatch(AROMATIC_N_RING):
        return "n_heterocycle"
    only_ch = set(symbols) <= {"C", "H"}
    aromatic = any(a.GetIsAromatic() for a in mol.GetAtoms())
    if only_ch and aromatic:
        return "aromatic_hydrocarbon"
    if only_ch:
        return "aliphatic_hydrocarbon"
    if mol.HasSubstructMatch(CARBOXYL):
        return "carboxylic_acid"
    if mol.HasSubstructMatch(ALCOHOL):
        return "alcohol_polyol"
    if mol.HasSubstructMatch(AMINE):
        return "amine"
    return "other"


def category_of_smiles(smiles: str) -> str:
    return category_of_mol(parse_mol(smiles))


TESTS = {
    "nucleotide": "Nc1ncnc2c1ncn2[C@@H]1O[C@H](COP(=O)(O)OP(=O)(O)OP(=O)(O)O)[C@@H](O)[C@H]1O",
    "nucleobase": "Nc1ncnc2[nH]cnc12",
    "monosaccharide": "OC[C@H]1O[C@H](O)[C@H](O)[C@@H](O)[C@@H]1O",
    "steroid": "C[C@H](CCCC(C)C)[C@H]1CC[C@@H]2[C@@]1(C)CC[C@H]1[C@@H]2CC=C2C[C@@H](O)CC[C@]12C",
    "fatty_acyl": "CCCCCCCCCCCCCCCC(=O)O",
    "amino_acid": "C[C@H](N)C(=O)O",
    "peptide": "NCC(=O)NCC(=O)O",
    "aromatic_hydrocarbon": "c1ccccc1",
    "aliphatic_hydrocarbon": "CCCCCC",
    "alcohol_polyol": "CCO",
    "phenolic": "Oc1ccccc1",
    "amine": "CCN",
    "carboxylic_acid": "CC(=O)O",
    "organosulfur": "CCS",
    "organophosphorus": "CP(=O)(O)O",
    "halogenated": "CCCl",
    "n_heterocycle": "c1ccncc1",
    "glycerolipid": "CCCCCCCC(=O)OCC(O)CO",
    "sphingolipid": "CCCCCCCCCCCCCC=C[C@H](O)[C@H](N)CO",
    "oligosaccharide": "OC[C@H]1O[C@H](O[C@H]2O[C@H](CO)[C@@H](O)[C@H](O)[C@H]2O)[C@H](O)[C@@H](O)[C@@H]1O",
}
