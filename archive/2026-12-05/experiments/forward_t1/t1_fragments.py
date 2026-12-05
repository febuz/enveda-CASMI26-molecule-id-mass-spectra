"""T1 (pre-registered 23-11, AUDIT; chapter 88/89): fragment channels for a generative forward fragmentation model.
Own clean-room implementation (no third-party code). For a structure G (stereo removed, <= 60 heavy atoms):
  channels = every connected fragment left after cutting 1 or 2 bonds (>= 2 heavy atoms; an atom set is kept once, with the
  fewest cuts), each with hydrogen shifts k in {-2..+2}, plus the intact precursor; m/z for [M+H]+ = M(f) + k*m_H + m_proton.
Also returns graph tensors (atom/bond features, directed-edge index) and up to 4 basic protonation sites ranked by SMARTS.
Attribution: Claude (Opus 5.5), 23-11. No pandas.
"""
from __future__ import annotations
import numpy as np
from rdkit import Chem
from rdkit.Chem import rdchem

M_H = 1.00782503207; M_PROTON = 1.00727646688
KS = (-2, -1, 0, 1, 2); MAX_HEAVY = 60
ELEMS = ['C', 'N', 'O', 'S', 'P', 'F', 'Cl', 'Br', 'I', 'Si', 'B', 'Se']
SITES = [   # basicity order (most basic first): amidine/guanidine N > aliphatic amine > pyridine-type N > aniline N > amide O > carbonyl/sulfonyl O
    '[NX3;$(N~C=[NX2]),$([NX2]=C~N)]', '[NX3;H2,H1,H0;!$(N-[a]);!$(N-C=[O,S,N]);!$(N-S(=O)=O)]', '[nX2]', '[NX3;$(N-a);!$(N-C=O)]',
    '[OX1]=C-[NX3]', '[OX1]=[C,S]', '[OX2;H1]', '[OX2;H0;!$(O-C=O)]']   # last two: hydroxyl / ether O as fallback (own addition)
_SITE_PAT = [Chem.MolFromSmarts(s) for s in SITES]
_MASS = {}


def atom_mass(sym):
    if sym not in _MASS:
        _MASS[sym] = Chem.GetPeriodicTable().GetMostCommonIsotopeMass(sym)
    return _MASS[sym]


def featurize(mol):
    """Atom features (element one-hot + degree + H count + aromatic + ring + charge) and bond features (type + ring + conj)."""
    af = []
    for a in mol.GetAtoms():
        e = [float(a.GetSymbol() == x) for x in ELEMS] + [float(a.GetSymbol() not in ELEMS)]
        af.append(e + [a.GetDegree()/4., a.GetTotalNumHs()/3., float(a.GetIsAromatic()), float(a.IsInRing()), float(a.GetFormalCharge())])
    bt = {rdchem.BondType.SINGLE: 0, rdchem.BondType.DOUBLE: 1, rdchem.BondType.TRIPLE: 2, rdchem.BondType.AROMATIC: 3}
    src, dst, bf = [], [], []
    for b in mol.GetBonds():
        u, v = b.GetBeginAtomIdx(), b.GetEndAtomIdx(); f = [0.]*4; f[bt.get(b.GetBondType(), 0)] = 1.
        f += [float(b.IsInRing()), float(b.GetIsConjugated())]
        src += [u, v]; dst += [v, u]; bf += [f, f]   # directed edge 2i = u->v, 2i+1 = v->u for bond i
    return np.asarray(af, np.float32), np.asarray(bf, np.float32).reshape(-1, 6), np.asarray([src, dst], np.int64).reshape(2, -1)


def sites(mol, max_sites=4):
    out = []
    for pat in _SITE_PAT:
        for m in mol.GetSubstructMatches(pat):
            if m[0] not in out:
                out.append(m[0])
            if len(out) >= max_sites:
                return out
    return out


def _components(n, edges):
    parent = list(range(n))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]; x = parent[x]
        return x
    for u, v in edges:
        ru, rv = find(u), find(v)
        if ru != rv:
            parent[ru] = rv
    comp = {}
    for i in range(n):
        comp.setdefault(find(i), []).append(i)
    return list(comp.values())


def channels(smiles):
    """Returns dict with graph tensors and fragment table, or None. Fragment table: for each fragment f an atom mask (bool[n]),
    its cut bond indices (1-2 values, or [] for the precursor), neutral mass M(f); channel m/z array [F, 5]."""
    mol = Chem.MolFromSmiles(smiles or '')
    if mol is None:
        return None
    Chem.RemoveStereochemistry(mol); n = mol.GetNumAtoms()
    if n < 2 or n > MAX_HEAVY:
        return None
    heavy = np.asarray([atom_mass(a.GetSymbol()) + a.GetTotalNumHs()*M_H for a in mol.GetAtoms()])
    bonds = [(b.GetBeginAtomIdx(), b.GetEndAtomIdx()) for b in mol.GetBonds()]
    frags = {(1 << n) - 1: ()}   # mask -> cut tuple (precursor = all atoms, no cut)
    nb = len(bonds)
    for i in range(nb):
        for j in range(i, nb):
            cut = (i,) if i == j else (i, j)
            keep = [bonds[x] for x in range(nb) if x not in cut]
            comps = _components(n, keep)
            if len(comps) < 2:
                continue
            for c in comps:
                if len(c) < 2:
                    continue
                mask = 0
                for a in c:
                    mask |= 1 << a
                inc = tuple(x for x in cut if (mask >> bonds[x][0] & 1) != (mask >> bonds[x][1] & 1))   # bonds actually severing this fragment
                if mask not in frags or len(inc) < len(frags[mask]):
                    frags[mask] = inc
    masks = list(frags); F = len(masks)
    am = np.zeros((F, n), bool); fm = np.zeros(F); cuts = []
    for fi, mk in enumerate(masks):
        idx = [a for a in range(n) if mk >> a & 1]; am[fi, idx] = True; fm[fi] = heavy[idx].sum(); cuts.append(list(frags[mk]))
    # hydrogens: a bond cut leaves radicals; H shifts k model rearrangements; mass of fragment with all original H on its atoms
    mz = fm[:, None] + np.asarray(KS)[None, :]*M_H + M_PROTON
    af, bf, ei = featurize(mol); st = sites(mol)
    D = Chem.GetDistanceMatrix(mol).astype(int); S = len(st)
    inside = np.zeros((F, max(S, 1)), bool); dist = np.full((F, max(S, 1)), 7, np.int64)
    for fi in range(F):
        ends = sorted({a for c in cuts[fi] for a in bonds[c]})
        for si, sa in enumerate(st):
            inside[fi, si] = am[fi, sa]
            if ends:
                dist[fi, si] = min(7, int(min(D[sa, e] for e in ends)))
    return {'n_atoms': n, 'atom_feat': af, 'bond_feat': bf, 'edge_index': ei, 'frag_atoms': am, 'frag_cuts': cuts, 'frag_mass': fm,
            'channel_mz': mz, 'sites': st, 'site_inside': inside, 'site_dist': dist, 'bonds': bonds, 'precursor_mz': float(heavy.sum() + M_PROTON)}


if __name__ == '__main__':   # small self-test
    import time
    for s in ('COc1ccc(C=CC(=O)O)cc1', 'OC1C(O)C(O)C(CO)OC1Oc1ccccc1', 'CN1CCC[C@H]1c1cccnc1'):
        t = time.time(); c = channels(s)
        print(s, 'atoms', c['n_atoms'], 'fragments', len(c['frag_mass']), 'sites', c['sites'], 'prec', round(c['precursor_mz'], 4), f'{1000*(time.time()-t):.1f} ms')
