import glob
import os
import subprocess
import sys
import zlib
from pathlib import Path

try:
    import rdkit  # noqa: F401
except ImportError:
    # Offline notebooks: install a bundled wheel if one is attached; otherwise fall back to PyPI (needs internet).
    tag = f"cp{sys.version_info.major}{sys.version_info.minor}"
    wheels = [w for w in glob.glob("/kaggle/input/**/rdkit-*.whl", recursive=True) if tag in w]
    cmd = [sys.executable, "-m", "pip", "install", "-q"] + ([wheels[0]] if wheels else ["rdkit"])
    subprocess.run(cmd, check=True)

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pyarrow.parquet as pq
import torch
import torch.nn as nn
import torch.nn.functional as F_
from rdkit import Chem, RDLogger
from rdkit.Chem import AllChem
from rdkit.Chem import rdFingerprintGenerator as rdFG

RDLogger.DisableLog("rdApp.*")
torch.set_num_threads(max(1, (os.cpu_count() or 2) // 2))
print("rdkit", Chem.rdBase.rdkitVersion, "| torch", torch.__version__)


def find_first(patterns):
    """Return the first existing path among glob patterns (Kaggle inputs first, then the local repository)."""
    for p in patterns:
        hits = sorted(glob.glob(p, recursive=True))
        if hits:
            return Path(hits[0])
    raise FileNotFoundError(patterns)


HERE = Path.cwd()
REPO = HERE.parents[2] if len(HERE.parents) > 2 else HERE   # local fallback: repository root when run from ml/isomer_rank/kaggle
CKPT = find_first(["/kaggle/input/**/gs_egnn_s0.pt", str(HERE / "dataset/gs_egnn_s0.pt"),
                   str(HERE.parent / "runs_remote/GS_egnn_s0/best.pt")])
FOLDS = find_first(["/kaggle/input/**/folds.parquet", str(HERE / "dataset/folds.parquet"),
                    str(REPO / "data/folds.parquet")])
TRAIN = find_first(["/kaggle/input/competitions/enveda-CASMI26-molecule-id-mass-spectra/train.parquet",
                    "/kaggle/input/enveda-CASMI26-molecule-id-mass-spectra/train.parquet",
                    str(REPO / "data/train.parquet")])
print("checkpoint:", CKPT, "\nfolds:", FOLDS, "\ntrain:", TRAIN)
H_MASS = 1.00782503207
E_MASS = 0.000549                     # electron mass used in training for channel m/z
SHIFTS = np.arange(-2, 3)             # hydrogen shifts per fragment channel
MIN_HEAVY, MAX_HEAVY = 2, 60
ELEMENTS = {e: i for i, e in enumerate(["C", "N", "O", "S", "P", "F", "Cl", "Br", "I", "Si", "B", "Se"])}
BOND_TYPES = {"SINGLE": 0, "DOUBLE": 1, "TRIPLE": 2, "AROMATIC": 3}
ATOM_VOCAB = (len(ELEMENTS) + 1, 7, 5, 5, 2, 7, 4, 8, 4, 7, 8)   # number of values per atom-feature column
N_BASE_FEATS = 6                                                  # columns the checkpoint embeds
BOND_VOCAB = 16
HYB = {Chem.HybridizationType.SP: 1, Chem.HybridizationType.SP2: 2, Chem.HybridizationType.SP3: 3}
# Basic sites, highest rank first: an approximation of where the proton sits in ESI [M+H]+.
BASIC = [(6, "[NX2;$(N=C(-[NX3])),$(N=C-[NX3])]"),                                     # amidine / guanidine imine N
         (5, "[NX3;!$(N-a);!$(N-[C,S,P]=[O,S,N]);!$(N-[#7,#8]);!$(N#*);!$([N+])]"),       # aliphatic amine
         (4, "[nX2]"),                                                                   # pyridine-type aromatic N
         (3, "[NX3;$(N-a);!$(N-[C,S]=[O,S])]"),                                          # aniline-type N
         (2, "[OX1]=C-[NX3]"),                                                           # amide O
         (1, "[OX1]=[C,S,P]")]                                                           # carbonyl / sulfonyl O
_BASIC = [(r, Chem.MolFromSmarts(s)) for r, s in BASIC]
_DONOR_EXO = Chem.MolFromSmarts("[N,O,S;!a;X2,X3;!$(*=*);!$([N+])]-a")          # exocyclic pi donor on an aromatic ring
_PYRROLE = Chem.MolFromSmarts("[$([nX3]),$([nH]),$([oX2;a]),$([sX2;a])]")       # lone pair inside the aromatic sextet
_PYRIDINE = Chem.MolFromSmarts("[nX2;!$([nH])]")                                 # in-plane lone pair (basic)


def _charge_feats(mol):
    """(n_atom, 5): hybridisation, Gasteiger charge bin, lone-pair type, basic-site rank, distance to the most basic site."""
    n = mol.GetNumAtoms()
    out = np.zeros((n, 5), np.int8)
    m2 = Chem.Mol(mol)
    try:
        AllChem.ComputeGasteigerCharges(m2)
        q = np.array([float(a.GetProp("_GasteigerCharge")) for a in m2.GetAtoms()])
        q = np.nan_to_num(q, nan=0.0, posinf=0.0, neginf=0.0)
    except Exception:
        q = np.zeros(n)
    out[:, 1] = np.clip(np.floor((q + 0.6) / 0.15), 0, 7)
    for a in mol.GetAtoms():
        out[a.GetIdx(), 0] = HYB.get(a.GetHybridization(), 0)
    for patt, code in ((_DONOR_EXO, 1), (_PYRROLE, 2), (_PYRIDINE, 3)):
        for (i,) in [m[:1] for m in mol.GetSubstructMatches(patt)]:
            out[i, 2] = code
    rank = np.zeros(n, int)
    for r, patt in _BASIC:
        for m in mol.GetSubstructMatches(patt):
            rank[m[0]] = max(rank[m[0]], r)
    out[:, 3] = rank
    if rank.max() > 0:
        dm = Chem.GetDistanceMatrix(mol)
        out[:, 4] = np.minimum(dm[:, rank == rank.max()].min(1), 6)
    else:
        out[:, 4] = 7
    return out


def _graph(mol):
    """Atom features (n, 11), bond end atoms (nb, 2), bond features (nb,) = type × ring × conjugation."""
    ri = mol.GetRingInfo()
    af = np.zeros((mol.GetNumAtoms(), len(ATOM_VOCAB)), np.int8)
    for a in mol.GetAtoms():
        i = a.GetIdx()
        # ring code: 0 = not in a ring, 1–5 = 3- to 7-membered ring, 6 = 8-membered or larger
        ring = min((r for r in range(3, 8) if ri.IsAtomInRingOfSize(i, r)), default=8 if ri.NumAtomRings(i) else 0)
        af[i, :N_BASE_FEATS] = (ELEMENTS.get(a.GetSymbol(), len(ELEMENTS)), min(a.GetDegree(), 6),
                                min(a.GetTotalNumHs(), 4), min(max(a.GetFormalCharge() + 2, 0), 4), int(a.GetIsAromatic()),
                                0 if ring == 0 else ring - 2)
    af[:, N_BASE_FEATS:] = _charge_feats(mol)
    ab = np.array([(b.GetBeginAtomIdx(), b.GetEndAtomIdx()) for b in mol.GetBonds()], np.int64).reshape(-1, 2)
    bf = np.array([BOND_TYPES.get(str(b.GetBondType()), 0) * 4 + 2 * int(b.IsInRing()) + int(b.GetIsConjugated())
                   for b in mol.GetBonds()], np.int64)
    return af, ab, bf


def mol_fragments(smiles):
    """Enumerate 1–2 bond-cut fragments. Returns None for unparsable or > 60 heavy-atom molecules.

    frag_b1, frag_b2: cut bond indices (b2 = -1 for a single cut); frag_mass: monoisotopic mass of the fragment atoms
    with their original hydrogens; frag_heavy: heavy-atom count; frag_mask: atom bitmask."""
    mol = Chem.MolFromSmiles(smiles)
    if mol is None or mol.GetNumAtoms() > MAX_HEAVY:
        return None
    n = mol.GetNumAtoms()
    pt = Chem.GetPeriodicTable()
    amass = np.array([pt.GetMostCommonIsotopeMass(a.GetSymbol()) + a.GetTotalNumHs() * H_MASS for a in mol.GetAtoms()])
    bonds = [(b.GetBeginAtomIdx(), b.GetEndAtomIdx()) for b in mol.GetBonds()]
    nb = len(bonds)
    adj = [[] for _ in range(n)]
    for i, (a, b) in enumerate(bonds):
        adj[a].append((b, i)); adj[b].append((a, i))
    full = (1 << n) - 1

    def components(cut):
        seen, comps = 0, []
        for s in range(n):
            if seen >> s & 1:
                continue
            stack, comp = [s], 1 << s
            seen |= 1 << s
            while stack:
                u = stack.pop()
                for v, bi in adj[u]:
                    if bi in cut or comp >> v & 1:
                        continue
                    comp |= 1 << v; seen |= 1 << v; stack.append(v)
            comps.append(comp)
        return comps

    frags = {}   # atom mask -> cut (first occurrence = fewest cuts, because single cuts are enumerated first)
    cuts = [(i,) for i in range(nb)] + [(i, j) for i in range(nb) for j in range(i + 1, nb)]
    for cut in cuts:
        comps = components(set(cut))
        if len(comps) == 1:
            continue
        for c in comps:
            if c != full and c not in frags:
                frags[c] = cut
    masks, b1, b2, fm, fh = [], [], [], [], []
    for mask, cut in frags.items():
        atoms = [a for a in range(n) if mask >> a & 1]
        if len(atoms) < MIN_HEAVY:
            continue
        masks.append(mask); b1.append(cut[0]); b2.append(cut[1] if len(cut) > 1 else -1)
        fm.append(amass[atoms].sum()); fh.append(len(atoms))
    af, ab, bf = _graph(mol)
    return dict(smiles=smiles, frag_b1=np.array(b1, np.int64), frag_b2=np.array(b2, np.int64), frag_mass=np.array(fm),
                frag_heavy=np.array(fh, np.int64), n_heavy=n, frag_mask=np.array(masks, np.uint64),
                atom_feat=af, bond_ab=ab, bond_feat=bf)
MAX_ISO = 30


def _ring_systems(mol):
    systems = []
    for ring in mol.GetRingInfo().AtomRings():
        ring = set(ring)
        for s in [s for s in systems if s & ring]:
            ring |= s
            systems.remove(s)
        systems.append(ring)
    return systems


def _attachments(mol, systems):
    """(ring-system index, ring atom, first substituent atom, bond index) for exocyclic single bonds only."""
    sys_of = {a: i for i, s in enumerate(systems) for a in s}
    out = []
    for b in mol.GetBonds():
        if b.IsInRing() or b.GetBondType() != Chem.BondType.SINGLE:
            continue
        a1, a2 = b.GetBeginAtomIdx(), b.GetEndAtomIdx()
        for r, s in ((a1, a2), (a2, a1)):
            if r in sys_of:
                out.append((sys_of[r], r, s, b.GetIdx()))
    return out


def _finish(rw):
    m = rw.GetMol()
    try:
        for a in m.GetAtoms():
            a.SetNoImplicit(False)
            a.SetNumExplicitHs(0)
        Chem.SanitizeMol(m)
        smi = Chem.MolToSmiles(m, isomericSmiles=False)
        return smi if Chem.MolFromSmiles(smi) is not None else None
    except Exception:
        return None


def ik14(smi):
    return Chem.MolToInchiKey(Chem.MolFromSmiles(smi))[:14]


def enumerate_isomers(smiles, max_out=200, swaps=True):
    """{inchikey14: smiles} of positional isomers, excluding the input molecule."""
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        return {}
    mol = Chem.RemoveHs(mol)
    Chem.Kekulize(mol, clearAromaticFlags=True)
    systems = _ring_systems(mol)
    att = _attachments(mol, systems)
    orig = ik14(Chem.MolToSmiles(mol))
    out = {}

    def add(smi):
        if smi is not None:
            k = ik14(smi)
            if k != orig and k not in out:
                out[k] = smi

    for sid, r, s, _ in att:
        for t in systems[sid]:
            at = mol.GetAtomWithIdx(t)
            if t == r or not (at.GetTotalNumHs() > 0 and at.GetFormalCharge() == 0):
                continue
            if at.GetSymbol() != mol.GetAtomWithIdx(r).GetSymbol():
                continue
            rw = Chem.RWMol(mol)
            rw.RemoveBond(r, s)
            rw.AddBond(t, s, Chem.BondType.SINGLE)
            add(_finish(rw))
            if len(out) >= max_out:
                return out
    if swaps:
        for i, (sa, ra, xa, _) in enumerate(att):
            for sb, rb, xb, _ in att[i + 1:]:
                if sa != sb or ra == rb or xa == xb or xa == rb or xb == ra:
                    continue
                rw = Chem.RWMol(mol)
                rw.RemoveBond(ra, xa); rw.RemoveBond(rb, xb)
                rw.AddBond(rb, xa, Chem.BondType.SINGLE); rw.AddBond(ra, xb, Chem.BondType.SINGLE)
                add(_finish(rw))
                if len(out) >= max_out:
                    return out
    return out


def candidates(key, smiles):
    """[(key, smiles), ...] with the true structure first, then the training-time isomer sample (at most MAX_ISO)."""
    m = Chem.MolFromSmiles(smiles)
    if m is None:
        return []
    base = Chem.MolToSmiles(m, isomericSmiles=False)
    items = sorted(enumerate_isomers(base, max_out=200).items())
    if len(items) > MAX_ISO:
        rng = np.random.default_rng(zlib.crc32(key.encode()))
        items = [items[i] for i in sorted(rng.choice(len(items), MAX_ISO, replace=False))]
    return [(key, base)] + items
DIM, N_LAYERS, SITE_K, SITE_H = 64, 4, 4, 32
COND_BUCKETS = 1 << 18
EPS = 1e-3


def cond_token(*xs):
    """Condition token exactly as in training: crc32 of repr(tuple) mod 2^19, then mod 2^18 (embedding size)."""
    return zlib.crc32(repr(xs).encode()) % (1 << 19) % COND_BUCKETS


def ce_code(ce):
    """Collision-energy code used in training: 'none', 'ramp' (several energies) or the 10 eV bin of a single energy."""
    ce = None if ce is None else list(ce)
    return "none" if not ce else ("ramp" if len(ce) > 1 else str(int(ce[0] // 10)))


class GSEdgeGNN(nn.Module):
    def __init__(self, dim=DIM, n_layers=N_LAYERS):
        super().__init__()
        D = dim
        # protonation-site mixture
        self.s_f, self.s_a = nn.Linear(D, SITE_H), nn.Linear(D, SITE_H)
        self.s_in, self.s_d = nn.Embedding(3, SITE_H), nn.Embedding(8, SITE_H)   # inside 0/1 or no site 2; distance 0–6, 7+
        self.s_out, self.s_int = nn.Linear(SITE_H, len(SHIFTS)), nn.Linear(D, 1)
        self.s_prior = nn.Sequential(nn.LayerNorm(D), nn.Linear(D, D), nn.GELU(), nn.Linear(D, 1))
        # conditions and fragment size
        self.cond = nn.Embedding(COND_BUCKETS, D)
        self.heavy, self.frac, self.ncut = nn.Embedding(41, D), nn.Embedding(11, D), nn.Embedding(2, D)
        self.mlp = nn.Sequential(nn.LayerNorm(D), nn.Linear(D, 2 * D), nn.GELU(), nn.Linear(2 * D, D), nn.GELU())
        self.out = nn.Linear(D, 1 + len(SHIFTS))       # fragment logit + per-H-shift correction
        self.intact = nn.Linear(D, 1)
        self.tau = nn.Parameter(torch.tensor(1.0))       # training-only temperatures (unused here)
        self.tau_pair = nn.Parameter(torch.tensor(1.0))
        # directed-edge message passing
        self.atom_emb = nn.ModuleList(nn.Embedding(v, D) for v in ATOM_VOCAB[:N_BASE_FEATS])
        self.edge_emb = nn.ModuleList(nn.Embedding(BOND_VOCAB, D) for _ in range(n_layers + 1))
        self.layers = nn.ModuleList(nn.Sequential(nn.Linear(D, 2 * D), nn.GELU(), nn.Linear(2 * D, D))
                                    for _ in range(n_layers))
        self.norms = nn.ModuleList(nn.LayerNorm(D) for _ in range(n_layers))
        self.proj = nn.Linear(4 * D, D)
        self.bond_mlp = nn.Sequential(nn.LayerNorm(D), nn.Linear(D, D), nn.GELU(), nn.Linear(D, 1))

    def edges(self, x_in):
        """Directed-edge states (2·Eb + 1, D) and atom states (A + 1, D); the last row of each is a zero vector."""
        x = sum(e(x_in["afeat"][:, k]) for k, e in enumerate(self.atom_emb))
        src, dst, ef = x_in["esrc"], x_in["edst"], x_in["efeat"]
        E = len(src); Eb = E // 2
        rev = (torch.arange(E) + Eb) % E                                   # edge j (s→d) <-> j + Eb (d→s)
        h = x.index_select(0, src) + self.edge_emb[0](ef)
        for t, (mlp, ln) in enumerate(zip(self.layers, self.norms)):
            a = torch.zeros_like(x).index_add(0, dst, h)                     # sum of edges entering each atom
            m = a.index_select(0, src) - h.index_select(0, rev)              # ... minus the reverse edge
            h = ln(h + mlp(h + m + self.edge_emb[t + 1](ef)))
        ah = x + torch.zeros_like(x).index_add(0, dst, h)
        z = torch.zeros(1, h.shape[1])
        return torch.cat([h, z]), torch.cat([ah, z])

    @torch.no_grad()
    def forward(self, x_in):
        """Per-candidate channel probabilities: list of arrays of length 5·n_frag + 1 (last = intact precursor)."""
        cond = self.cond(x_in["cinst"]) + self.cond(x_in["cce"])            # (1, D)
        H, ah = self.edges(x_in)
        Fn = len(x_in["frag_cand"])
        xe = H.index_select(0, x_in["cut_e"].reshape(-1)).reshape(Fn, 4, -1)
        c1 = self.bond_mlp(xe[:, 0] + xe[:, 1] + cond)[:, 0]
        c2 = self.bond_mlp(xe[:, 2] + xe[:, 3] + cond)[:, 0] * x_in["ncut"].float()   # second cut only if present
        h = (self.proj(xe.reshape(Fn, -1)) + self.heavy(x_in["heavy"]) + self.frac(x_in["frac"])
             + self.ncut(x_in["ncut"]) + cond)
        m = self.mlp(h)
        o = self.out(m)
        logit = o[:, :1] + (c1 + c2)[:, None] + o[:, 1:]                      # (F, 5)
        hs = ah.index_select(0, x_in["site_atom"].reshape(-1)).reshape(*x_in["site_atom"].shape, -1)  # (C, K, D)
        fc = x_in["frag_cand"]
        z = F_.gelu(self.s_f(m)[:, None, :] + self.s_a(hs).index_select(0, fc)
                    + self.s_in(x_in["fs_in"]) + self.s_d(x_in["fs_dist"]))   # (F, K, H)
        logit = (logit[:, :, None] + self.s_out(z).transpose(1, 2)).numpy()   # (F, 5, K)
        intact = (self.intact(self.mlp(cond))[:, 0][:, None] + self.s_int(hs)[..., 0]).numpy()   # (C, K)
        w = torch.softmax(self.s_prior(hs + cond[:, None, :])[..., 0].masked_fill(~x_in["site_ok"], -1e9), 1).numpy()
        fc = fc.numpy()
        out = []
        for c in range(len(intact)):
            L = np.concatenate([logit[fc == c].reshape(-1, logit.shape[2]), intact[c][None, :]])   # (channels + 1, K)
            p = np.exp(L - L.max(0)); p /= p.sum(0)
            out.append((p * w[c][None, :]).sum(1) / w[c].sum())
        return out


def load_model(path):
    sd = torch.load(path, map_location="cpu")
    model = GSEdgeGNN()
    model.load_state_dict(sd, strict=True)
    return model.eval()
def _sites(f, A_off, A_total):
    """Protonation sites of one candidate: atom indices (K,), validity (K,), and per-fragment inside flag / distance."""
    af, n = f["atom_feat"], f["n_heavy"]
    rank = af[:, 9].astype(int)
    order = [a for a in sorted(range(n), key=lambda a: (-rank[a], a)) if rank[a] > 0][:SITE_K]
    site = np.full(SITE_K, A_total); ok = np.zeros(SITE_K, bool)
    site[:len(order)] = np.array(order, int) + A_off; ok[:len(order)] = True
    none = len(order) == 0
    if none:
        ok[0] = True                                                       # "no site": one zero-vector slot
    # topological distance from each site slot (empty slots use atom 0, as in training; their weight is 0)
    adj = np.zeros((n, n), np.float32)
    adj[f["bond_ab"][:, 0], f["bond_ab"][:, 1]] = 1; adj[f["bond_ab"][:, 1], f["bond_ab"][:, 0]] = 1
    loc = np.where(site < A_total, site - A_off, 0)
    reach = np.zeros((SITE_K, n), np.float32); reach[np.arange(SITE_K), loc] = 1
    dist = np.where(reach > 0, 0, 7).astype(np.int64)
    for t in range(1, 7):
        reach = np.minimum(reach + reach @ adj, 1)
        dist = np.where((reach > 0) & (dist == 7), t, dist)
    return site, ok, none, loc, dist


def build_inputs(frag_list, inst, ce):
    """Tensors for candidates frag_list (each from mol_fragments) under one measurement condition."""
    n_at = np.array([f["n_heavy"] for f in frag_list]); n_b = np.array([len(f["bond_ab"]) for f in frag_list])
    aoff = np.concatenate([[0], np.cumsum(n_at)[:-1]]); boff = np.concatenate([[0], np.cumsum(n_b)[:-1]])
    A, Eb = int(n_at.sum()), int(n_b.sum())
    s = np.concatenate([f["bond_ab"][:, 0] + o for f, o in zip(frag_list, aoff)])
    d = np.concatenate([f["bond_ab"][:, 1] + o for f, o in zip(frag_list, aoff)])
    X = dict(esrc=np.concatenate([s, d]), edst=np.concatenate([d, s]),
             efeat=np.tile(np.concatenate([f["bond_feat"] for f in frag_list]), 2),
             afeat=np.concatenate([f["atom_feat"] for f in frag_list]).astype(np.int64))
    cut_e, heavy, frac, ncut, fcand, site_atom, site_ok, fs_in, fs_dist = [], [], [], [], [], [], [], [], []
    for c, f in enumerate(frag_list):
        mask, b1, b2, ab = f["frag_mask"], f["frag_b1"], f["frag_b2"], f["bond_ab"]

        def side(bi, valid):
            """Directed edges (inside→outside, outside→inside) and end atoms (inside, outside) of cut bond bi."""
            bb = np.maximum(bi, 0)
            s_in = (mask >> ab[bb, 0].astype(np.uint64)) & np.uint64(1) == 1
            j = boff[c] + bb
            io, oi = np.where(s_in, j, j + Eb), np.where(s_in, j + Eb, j)
            a_in, a_out = np.where(s_in, ab[bb, 0], ab[bb, 1]), np.where(s_in, ab[bb, 1], ab[bb, 0])
            return (np.where(valid, io, 2 * Eb), np.where(valid, oi, 2 * Eb),
                    np.where(valid, a_in, -1), np.where(valid, a_out, -1))

        io1, oi1, in1, out1 = side(b1, np.ones(len(b1), bool))
        io2, oi2, in2, out2 = side(b2, b2 >= 0)
        cut_e.append(np.stack([io1, oi1, io2, oi2], 1))
        heavy.append(np.minimum(f["frag_heavy"], 40))
        frac.append(np.clip(np.round(10 * f["frag_heavy"] / f["n_heavy"]), 0, 10).astype(np.int64))
        ncut.append((b2 >= 0).astype(np.int64))
        fcand.append(np.full(len(b1), c))
        site, ok, none, loc, dist = _sites(f, aoff[c], A)
        site_atom.append(site); site_ok.append(ok)
        ends = np.stack([in1, out1, in2, out2], 1)                           # local atom index, -1 = absent
        dd = np.where((ends >= 0)[:, None, :], dist[:, np.maximum(ends, 0)].transpose(1, 0, 2), 7).min(2)   # (F, K)
        inside = ((mask[:, None] >> loc[None, :].astype(np.uint64)) & np.uint64(1)).astype(np.int64)
        fs_in.append(np.full_like(inside, 2) if none else inside)
        fs_dist.append(np.full_like(dd, 7) if none else dd)
    X.update(cut_e=np.concatenate(cut_e), heavy=np.concatenate(heavy), frac=np.concatenate(frac),
             ncut=np.concatenate(ncut), frag_cand=np.concatenate(fcand), site_atom=np.stack(site_atom),
             site_ok=np.stack(site_ok), fs_in=np.concatenate(fs_in), fs_dist=np.concatenate(fs_dist),
             cinst=np.array([cond_token("inst", str(inst))]), cce=np.array([cond_token("inst_ce", str(inst), ce_code(ce))]))
    return {k: torch.from_numpy(v) for k, v in X.items()}


def channel_mz(f):
    """Theoretical m/z of the 5 H-shift channels of every fragment, flattened in model order."""
    return (f["frag_mass"][:, None] + SHIFTS[None, :] * H_MASS - E_MASS).ravel()


def observed_y(mz, it, prec):
    """Training representation of a spectrum: top 50 peaks in [40, prec + 0.5], y = √I normalised to sum 1."""
    mz, it = np.asarray(mz, float), np.asarray(it, float)
    k = (mz >= 40.0) & (mz <= prec + 0.5)
    mz, it = mz[k], it[k]
    o = np.argsort(-it)[:50]
    o = o[np.argsort(mz[o])]
    y = np.sqrt(it[o])
    return mz[o], y / y.sum()


def score(p, ch_mz, prec, pmz, py):
    """S = Σ y · log(q + ε): each channel's probability goes to the nearest peak within 20 ppm (≥ 0.003 Da)."""
    allmz = np.concatenate([ch_mz, [prec]])
    pos = np.searchsorted(pmz, allmz)
    best, bestd = np.full(len(allmz), -1), np.full(len(allmz), np.inf)
    tol = np.maximum(0.003, 20e-6 * allmz)
    for off in (-1, 0):
        j = np.clip(pos + off, 0, len(pmz) - 1)
        dd = np.abs(pmz[j] - allmz)
        ok = (dd <= tol) & (dd < bestd)
        best, bestd = np.where(ok, j, best), np.where(ok, dd, bestd)
    q = np.zeros(len(pmz))
    np.add.at(q, best[best >= 0], p[best >= 0])
    return float((py * np.log(q + EPS)).sum()), q


def predict_spectrum(model, smiles, inst, ce):
    """Channel table for one structure: fragment SMILES, H shift, number of cuts, theoretical m/z, probability."""
    base = Chem.MolToSmiles(Chem.MolFromSmiles(smiles), isomericSmiles=False)
    f = mol_fragments(base)
    if f is None or not len(f["frag_mass"]):
        raise ValueError("cannot enumerate fragments (unparsable or > 60 heavy atoms)")
    p = model(build_inputs([f], inst, ce))[0]
    mol = Chem.MolFromSmiles(base)
    rows = []
    for j in np.flatnonzero(p[:-1] > 1e-4):
        fi, h = divmod(int(j), len(SHIFTS))
        atoms = [a for a in range(f["n_heavy"]) if int(f["frag_mask"][fi]) >> a & 1]
        rows.append(dict(mz=f["frag_mass"][fi] + SHIFTS[h] * H_MASS - E_MASS, p=p[j], h_shift=int(SHIFTS[h]),
                         n_cut=1 if f["frag_b2"][fi] < 0 else 2,
                         fragment=Chem.MolFragmentToSmiles(mol, atoms, canonical=True)))
    tab = pd.DataFrame(rows).sort_values("p", ascending=False).reset_index(drop=True)
    return tab, float(p[-1]), f, p


def rank_candidates(model, key, smiles, mz, it, prec, inst, ce):
    """Score the true structure and its training-time isomer sample on one measured spectrum (higher S = better)."""
    cands, frags = [], []
    for k, s in candidates(key, smiles):
        f = mol_fragments(s)
        if f is not None and len(f["frag_mass"]):
            cands.append((k, s)); frags.append(f)
    pmz, py = observed_y(mz, it, prec)
    P = model(build_inputs(frags, inst, ce))
    S = [score(p, channel_mz(f), prec, pmz, py)[0] for p, f in zip(P, frags)]
    out = pd.DataFrame(dict(key=[k for k, _ in cands], smiles=[s for _, s in cands], S=S, true=[i == 0 for i in range(len(cands))]))
    out["rank"] = out.S.rank(ascending=False, method="first").astype(int)
    return out.sort_values("S", ascending=False).reset_index(drop=True)
model = load_model(CKPT)
print("parameters:", sum(p.numel() for p in model.parameters()))

folds = pd.read_parquet(FOLDS)[["inchikey14", "fold"]]
LIGHT = ["inchikey14", "normalized_smiles", "adduct", "instrument_type", "ingest_lib", "num_peaks"]
HEAVY = ["ms2_mzs", "ms2_normalized_intensities", "precursor_mz", "collision_energy_ev"]
meta = pq.read_table(TRAIN, columns=LIGHT).to_pandas()
meta["row"] = np.arange(len(meta))
meta = meta.merge(folds, on="inchikey14", how="left")


def read_rows(rows, columns=HEAVY):
    """Read only the requested rows (sorted) one row group at a time."""
    rows = np.sort(np.asarray(rows))
    pf = pq.ParquetFile(TRAIN)
    parts, start = [], 0
    for rg in range(pf.num_row_groups):
        n = pf.metadata.row_group(rg).num_rows
        lo, hi = np.searchsorted(rows, [start, start + n])
        if hi > lo:
            parts.append(pf.read_row_group(rg, columns=columns).take(rows[lo:hi] - start).to_pandas())
        start += n
    out = pd.concat(parts, ignore_index=True)
    out.index = rows
    return out


def spectrum(row):
    """(meta row, heavy row) for one train.parquet row."""
    return meta.loc[row], read_rows([row]).loc[row]


REF_ROW = 49779
# Reference from the original code: p at m/z 179.0815, intact-precursor probability, and S of every candidate.
REF_P179, REF_P_INTACT = 0.005251, 0.155546
REF_S = {"AZJPYHIJVHPYDG": -3.873098, "BVGIBTKOAHARLR": -3.817617, "CMCUZDJFBAEJCZ": -3.898317,
         "CMTTXTXHZDUTSM": -3.949145, "FQXZWMBSCIAJDW": -3.931474, "GKASBNFSGDPHLG": -3.803267,
         "IBFAJSYULXHYPJ": -3.856341, "IJWXINVKAFQZRO": -3.865910, "JQFSYGBBRAOXSJ": -3.880001,
         "KHVWODVBJZHXAQ": -3.897576, "LTURUDJKSRYKHE": -3.914942, "MJSKPNIKYAXUMD": -3.891832,
         "OFNZPWAHGKZHBK": -4.052579, "PIXBSCXPTWNNQR": -3.953735, "PIYSANKRNYPJAW": -3.890876,
         "SESCFSKYFVUZBU": -3.970439}
m0, h0 = spectrum(REF_ROW)
tab, p_intact, f0, p0 = predict_spectrum(model, m0.normalized_smiles, m0.instrument_type, h0.collision_energy_ev)
p179 = p0[:-1][np.abs(channel_mz(f0) - 179.0815) < 0.003].sum()
rk0 = rank_candidates(model, m0.inchikey14, m0.normalized_smiles, h0.ms2_mzs, h0.ms2_normalized_intensities,
                      h0.precursor_mz, m0.instrument_type, h0.collision_energy_ev)
dS = max(abs(rk0.set_index("key").S[k] - v) for k, v in REF_S.items())
print(f"row {REF_ROW}: fold {m0.fold}, {m0.adduct}, {m0.instrument_type}, CE {list(h0.collision_energy_ev)}")
print(f"p(m/z 179.0815) {p179:.6f} (ref {REF_P179}) · p(intact) {p_intact:.6f} (ref {REF_P_INTACT}) · "
      f"candidates {len(rk0)} (ref {len(REF_S)}) · max |ΔS| {dS:.2e}")
assert abs(p179 - REF_P179) < 2e-5 and abs(p_intact - REF_P_INTACT) < 2e-5, "regression check failed (probabilities)"
assert set(rk0.key) == set(REF_S) and dS < 1e-4, "regression check failed (candidate scores)"
def predicted_peaks(ch, p, prec):
    """Merge channels (and the intact precursor) within 0.005 Da; return m/z and predicted intensity (p / p_max)²."""
    m = np.concatenate([ch, [prec]])
    o = np.argsort(m); m, p = m[o], p[o]
    g = np.concatenate([[0], np.cumsum(np.diff(m) > 0.005)])
    pm = np.bincount(g, p); cm = np.bincount(g, m * p) / np.maximum(pm, 1e-30)
    return cm, (pm / pm.max()) ** 2


def show(row, n_top=12):
    mt, hv = spectrum(row)
    assert mt.fold == 0 and mt.adduct == "[M+H]+", "use fold-0 [M+H]+ spectra only (the model was trained on folds 1–4)"
    tab, p_int, f, p = predict_spectrum(model, mt.normalized_smiles, mt.instrument_type, hv.collision_energy_ev)
    mz, it = np.asarray(hv.ms2_mzs), np.asarray(hv.ms2_normalized_intensities)
    it = it / it.max()
    pm, pi = predicted_peaks(channel_mz(f), p, hv.precursor_mz)
    fig, ax = plt.subplots(figsize=(11, 4))
    ax.vlines(mz, 0, it, color="#1f77b4", lw=1, label="measured")
    ax.vlines(pm, 0, -pi, color="#d62728", lw=1, label="GS_egnn (p²)")
    ax.axhline(0, color="k", lw=0.5)
    ax.set_xlabel("m/z"); ax.set_ylabel("relative intensity"); ax.legend(loc="upper left")
    ax.set_title(f"row {row} · {mt.normalized_smiles} · {mt.instrument_type} · CE {list(hv.collision_energy_ev)}", fontsize=9)
    plt.show()
    print(f"intact precursor probability: {p_int:.3f}")
    display(tab.head(n_top).round({"mz": 4, "p": 4}))
    rk = rank_candidates(model, mt.inchikey14, mt.normalized_smiles, hv.ms2_mzs, hv.ms2_normalized_intensities,
                         hv.precursor_mz, mt.instrument_type, hv.collision_energy_ev)
    print(f"true structure rank {int(rk.loc[rk.true, 'rank'].iat[0])} of {len(rk)} candidates")
    display(rk.head(10).round({"S": 3}))


try:
    display
except NameError:          # running as a plain script
    def display(x):
        print(x.to_string() if hasattr(x, "to_string") else x)

show(REF_ROW)
N_SAMPLE = 200
pool = meta[(meta.fold == 0) & (meta.adduct == "[M+H]+") & (meta.ingest_lib != "spectraverse") & (meta.num_peaks >= 5)]
sample = pool.sample(N_SAMPLE, random_state=0).sort_values("row")
heavy = read_rows(sample.row.values)


def binned(mz, w, step=0.01):
    b = np.round(np.asarray(mz) / step).astype(np.int64)
    u, inv = np.unique(b, return_inverse=True)
    return dict(zip(u, np.bincount(inv, w)))


rec = []
for r in sample.itertuples():
    hv = heavy.loc[r.row]
    try:
        _, _, f, p = predict_spectrum(model, r.normalized_smiles, r.instrument_type, hv.collision_energy_ev)
    except ValueError:
        continue
    mz, it = np.asarray(hv.ms2_mzs), np.asarray(hv.ms2_normalized_intensities)
    pm, pi = predicted_peaks(channel_mz(f), p, hv.precursor_mz)
    a, b = binned(mz, np.sqrt(it / it.max())), binned(pm, np.sqrt(pi))
    dot = sum(v * b.get(k, 0.0) for k, v in a.items())
    cos = dot / (np.sqrt(sum(v * v for v in a.values())) * np.sqrt(sum(v * v for v in b.values())))
    hit = abs(mz[np.argmax(it)] - pm[np.argmax(pi)]) <= 0.01
    rk = rank_candidates(model, r.inchikey14, r.normalized_smiles, mz, it, hv.precursor_mz, r.instrument_type, hv.collision_energy_ev)
    rec.append(dict(row=r.row, lib=r.ingest_lib, inst=r.instrument_type, cos=cos, main_hit=hit,
                    n_cand=len(rk), true_rank=int(rk.loc[rk.true, "rank"].iat[0])))
res = pd.DataFrame(rec)
iso = res[res.n_cand > 1]
print(f"spectra {len(res)} · mean cosine {res.cos.mean():.3f} · main-peak hit {res.main_hit.mean():.3f}")
print(f"with isomers: {len(iso)} · true top-1 {(iso.true_rank == 1).mean():.3f} "
      f"(random {np.mean(1 / iso.n_cand):.3f}) · mean candidates {iso.n_cand.mean():.1f}")
display(res.groupby("lib")[["cos", "main_hit"]].mean().round(3))