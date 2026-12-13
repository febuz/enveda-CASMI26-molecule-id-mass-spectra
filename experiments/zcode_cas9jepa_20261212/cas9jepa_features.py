"""cas9_jepa feature computation on the U class-0 panel (zcode, 12-12). CPU only; runs on node2.

Reads: shard test.parquet (spectra), z4 shard metas (candidates, rank_e5, folds), U_labels (truth, class),
U_test (molecule ids per shard come from the shard metas themselves). Model classes are extracted from the
sha-pinned trainer source and must load the checkpoint strictly (parity by construction).
Writes per-shard parquet: molecule_id, cand_key, cas9_bi, cas9_jepa, n_spectra.
"""
import ast, hashlib, json, math, os, sys, time
from pathlib import Path

import numpy as np
import polars as pl
import torch
import torch.nn.functional as F

TRAINER = Path('/mnt/pmem1/casmi26/src/cas9_pilot_ddp_lr1e4.py')
CKPT = Path('/media/knight2/claude-data/knight1/casmi26_cas9/cas9_100M_s2_lr1e4_20261211/out/cas9.pt')
FWD = Path('/media/knight2/claude-data/knight1/casmi26_cas9/cas9_100M_s2_lr1e4_20261211/out/forward_ms2.pt')
BASE = Path('/media/knight2/claude-data/knight1/testcases15k_20261212')
INP = Path('/mnt/pmem1/casmi26/tc15k_inputs/V39cp_v2_U')
RUNS = Path('/media/knight2/claude-data/knight1/testcases15k_20261212/runs/V39cp_v2_U')
OUT = Path('/media/knight2/claude-data/knight1/cas9jepa_20261212')
SHARDS = range(35)                 # 00-34 only
TOPK = 100
NPEAK = 64
ADDUCTS = ['[M+H]+', '[M-H]-', '[2M+Na]+', '[M+Na]+', '[2M+H]+', '[M+CH2O2-H]-', '[2M-H]-',
           '[M+NH4]+', '[M+Cl]-', '[M-H2O+H]+', '[M+K]+', '[M]+']          # fpnet v6 production config
torch.set_num_threads(8)

def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()

# ---- extract the model classes verbatim from the pinned trainer (parity via strict load below) ----
TRAINER_SHA = sha(TRAINER)
assert TRAINER_SHA.startswith('7a65681794600500'), TRAINER_SHA
tree = ast.parse(TRAINER.read_text())
want = {'PeakTransformer', 'ResBlock', 'CAS9Spec', 'CAS9', 'ForwardMS2Net'}
parts = []
for node in tree.body:
    if isinstance(node, ast.ClassDef) and node.name in want:
        parts.append(ast.get_source_segment(TRAINER.read_text(), node))
assert len(parts) == 5, sorted({n.name for n in tree.body if isinstance(n, ast.ClassDef)})
header = ('import math\nimport torch\nimport torch.nn as nn\nimport torch.nn.functional as F\n'
          'NBITS_R2 = 4096\nNBITS_R3 = 2048\nNBITS_MACCS = 167\nNDESC = 12\nMOL_DIM = 6323\n'
          'NBITS_R2 = 4096\nSPEC_BINS = 2000\nFRAG_BINS = 1500\nLOSS_BINS = 500\n')
mod_path = OUT / 'cas9_extract.py'
mod_path.write_text(header + '\n\n'.join(parts) + '\n')
sys.path.insert(0, str(OUT))
from cas9_extract import CAS9, ForwardMS2Net   # noqa: E402

# ---- data ----
def h64(s):
    return int.from_bytes(hashlib.sha256(s.encode()).digest()[:8], 'big')

ul = pl.read_parquet(BASE / 'U' / 'U_labels.parquet')
ul = ul.with_columns(pl.col('inchikey14_raw').map_elements(lambda ik: h64(ik + 'fpval') % 100,
                                                         return_dtype=pl.Int64).alias('hcls'))
class0 = set(ul.filter(pl.col('hcls') == 0)['molecule_id'].to_list())
truth = dict(zip(ul['molecule_id'].to_list(), ul['metric_key'].to_list()))
print('klasse 0 moleculen:', len(class0), flush=True)

def peaks_of(m, v, p):   # verbatim recipe
    m = np.asarray(m if m is not None else [], np.float64)
    v = np.asarray(v if v is not None else [], np.float64)
    ok = np.isfinite(m) & np.isfinite(v) & (m > 0) & (v > 0) & (m < p - 0.5)
    m, v = m[ok], v[ok]
    if len(v) > NPEAK:
        ix = np.argpartition(v, -NPEAK)[-NPEAK:]
        m, v = m[ix], v[ix]
    if len(v):
        v = np.sqrt(v / v.max())
    return m, v

def meta_vec(prec, pol, ce, adduct):
    a = np.zeros(len(ADDUCTS) + 1, np.float32)
    a[ADDUCTS.index(adduct) if adduct in ADDUCTS else len(ADDUCTS)] = 1.0
    return np.array([prec / 1000.0, pol, 0.0 if ce is None else ce / 100.0,
                     1.0 if ce is None else 0.0, *a], np.float32)

# ---- model: CAS9 '100M' (d 768, 14 lagen, 12 heads, mol 2048 / 3 blokken) zoals in de trainerbron ----
meta_dim = 4 + len(ADDUCTS) + 1
model = CAS9(meta_dim, {'d': 768, 'layers': 14, 'heads': 12, 'mol_w': 2048, 'mol_blocks': 3})
sd = torch.load(CKPT, map_location='cpu', weights_only=True)
model.load_state_dict(sd)          # strict: parity check
model.eval()
fwd = ForwardMS2Net(meta_dim, d=1536)
fwd.load_state_dict(torch.load(FWD, map_location='cpu', weights_only=True))   # strict
fwd.eval()
print('model geladen, META_DIM', meta_dim, '| ckpt sha16', sha(CKPT)[:16], '| fwd sha16', sha(FWD)[:16], flush=True)

FRAG_BINS, LOSS_BINS = 1500, 500

def bin_spec(mzs, its, prec):
    x = np.zeros(FRAG_BINS + LOSS_BINS, np.float32)
    m = np.asarray(mzs, np.float64); v = np.asarray(its, np.float64)
    ok = (v > 0) & (m >= 0)
    fi = np.clip(m[ok].astype(np.int64), 0, FRAG_BINS - 1)
    np.maximum.at(x, fi, v[ok])
    loss = prec - m
    li = FRAG_BINS + np.clip(loss[ok].astype(np.int64), 0, LOSS_BINS - 1)
    sel = ok & (loss > 0) & (loss < LOSS_BINS)
    li2 = FRAG_BINS + np.clip(loss[sel].astype(np.int64), 0, LOSS_BINS - 1)
    np.maximum.at(x, li2, v[sel])
    n = np.linalg.norm(x)
    return x / n if n > 0 else x

@torch.no_grad()
def encode_spectra(rows):
    M = np.zeros((len(rows), NPEAK), np.float32)
    V = np.zeros((len(rows), NPEAK), np.float32)
    META = np.zeros((len(rows), meta_dim), np.float32)
    PREC = np.zeros(len(rows), np.float32)
    for i, (mzs, its, prec, pol, ce, ad) in enumerate(rows):
        m, v = peaks_of(mzs, its, prec)
        k = min(len(m), NPEAK)
        M[i, :k] = m[:k]; V[i, :k] = v[:k]
        META[i] = meta_vec(prec, pol, ce, ad)
        PREC[i] = prec
    z = model.encode_spec(torch.from_numpy(M), torch.from_numpy(V), torch.from_numpy(META),
                          torch.from_numpy(PREC))
    return z, META, (V.max(1) > 0)

@torch.no_grad()
def encode_mols(X):
    outs = []
    for i in range(0, len(X), 2048):
        outs.append(model.encode_mol(torch.from_numpy(X[i:i + 2048])))
    return torch.cat(outs)

@torch.no_grad()
def jepa_scores(zmol, zspec, meta):
    # rows: every (candidate, spectrum) pair
    zm = model.predict_jepa(zmol, meta)
    return (zm * zspec).sum(-1)

# ---- descriptors, verbatim recipe ----
from rdkit import Chem, RDLogger
from rdkit.Chem import Descriptors, rdMolDescriptors
from rdkit.Chem import rdFingerprintGenerator, MACCSkeys
RDLogger.DisableLog('rdApp.*')
gen_r2 = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=4096, includeChirality=False)
gen_r3 = rdFingerprintGenerator.GetMorganGenerator(radius=3, fpSize=2048, includeChirality=False)

def mol_feat(smi):
    m = Chem.MolFromSmiles(smi)
    if m is None:
        return None
    b2 = np.zeros(4096, np.uint8); b2[list(gen_r2.GetFingerprint(m).GetOnBits())] = 1
    b3 = np.zeros(2048, np.uint8); b3[list(gen_r3.GetFingerprint(m).GetOnBits())] = 1
    bm = np.zeros(168, np.uint8)                      # trainer layout: bit b stored at position b, packed to 167
    for bit_i in MACCSkeys.GenMACCSKeys(m).GetOnBits():
        if 0 <= bit_i < 167:
            bm[bit_i] = 1
    mc = bm[:167]
    d = np.array([Descriptors.ExactMolWt(m) / 500.0,
                  rdMolDescriptors.CalcTPSA(m) / 150.0,
                  Descriptors.MolLogP(m) / 5.0,
                  rdMolDescriptors.CalcNumHBD(m) / 5.0,
                  rdMolDescriptors.CalcNumHBA(m) / 10.0,
                  rdMolDescriptors.CalcNumRotatableBonds(m) / 10.0,
                  rdMolDescriptors.CalcNumAromaticRings(m) / 4.0,
                  rdMolDescriptors.CalcNumRings(m) / 5.0,
                  rdMolDescriptors.CalcFractionCSP3(m),
                  m.GetNumHeavyAtoms() / 40.0,
                  rdMolDescriptors.CalcLabuteASA(m) / 200.0,
                  float(Chem.GetFormalCharge(m))], np.float32)
    d = np.clip(np.nan_to_num(d, nan=0.0, posinf=0.0, neginf=0.0), -10.0, 10.0)
    return np.concatenate([b2, b3, mc, d]).astype(np.float32)

t0 = time.monotonic()
n_rows_total = 0
rows_out = []
for s in SHARDS:
    zp = RUNS / f'shard_{s:02d}' / 'work' / 'e5_dump.parquet'
    if not zp.exists():
        print('geen e5_dump voor shard', s, flush=True)
        continue
    raw = pl.read_parquet(zp)
    # top-100 per molecule volgens de E5-score (dichtheid, gelijkspel op ci), deterministische vervanger van de
    # gewiste /dev/shm-z4-metas; zelfde inhoud (cand_key, cand_smiles, rank_e5)
    raw = raw.filter(pl.col('molecule_id').is_in(sorted(class0)))
    raw = (raw.sort(['molecule_id', '_e5', 'ci'], descending=[False, True, False])
              .with_row_index('_r')
              .with_columns(pl.col('_r').rank('dense').over('molecule_id').alias('rank_e5')))
    meta = raw.filter(pl.col('rank_e5') <= TOPK)
    if meta.is_empty():
        continue
    spec_p = INP / f'shard_{s:02d}' / 'competitions' / 'enveda-CASMI26-molecule-id-mass-spectra' / 'test.parquet'
    sp = pl.read_parquet(spec_p)
    # spectra per molecule
    per_mol = {}
    for mid, grp in sp.group_by('molecule_id'):
        if isinstance(mid, tuple):
            mid = mid[0]
        if mid not in class0:
            continue
        rows, keys = [], []
        for r in grp.iter_rows(named=True):
            ce = r.get('collision_energy_ev')
            # training cast ce strikt naar Float64: lijsten (stappen-CE) en tekst worden NaN -> onbekend-CE-codering
            ce = float(ce) if isinstance(ce, (int, float)) and not isinstance(ce, bool) else None
            rows.append((r['ms2_mzs'], r['ms2_normalized_intensities'], float(r['precursor_mz']),
                         1.0 if str(r['ionization_mode']).lower() == 'positive' else -1.0, ce, r['adduct']))
            keys.append(r['spectrum_id'])
        z, mt, has = encode_spectra(rows)
        per_mol[mid] = (z[torch.from_numpy(has)], mt[has], keys)
    if not per_mol:
        continue
    # unique candidate structures
    smis = meta['cand_smiles'].to_list()
    uniq = sorted(set(smis))
    cache_path = OUT / f'molfp_{s:02d}.npy'
    if cache_path.exists():
        X = np.load(cache_path)
    else:
        X = np.zeros((len(uniq), 6323), np.float32)
        ok_idx = []
        for i, smi in enumerate(uniq):
            f = mol_feat(smi)
            if f is not None:
                X[i] = f
                ok_idx.append(i)
        np.save(cache_path, X)
    uidx = {smi: i for i, smi in enumerate(uniq)}
    zm_all = encode_mols(X)
    # per (molecule, candidate) features
    mids = meta['molecule_id'].to_list()
    keys = meta['cand_key'].to_list()
    bi = np.zeros(len(mids), np.float32)
    jp = np.zeros(len(mids), np.float32)
    fw = np.zeros(len(mids), np.float32)
    nsp = np.zeros(len(mids), np.int16)
    # voorgebinte spectra per molecule (binning exact als de trainingsbron)
    bins_of = {}
    for mid, (z, mt, ks) in per_mol.items():
        grp = sp.filter(pl.col('molecule_id') == mid)
        vecs = []
        for r in grp.iter_rows(named=True):
            ce = r.get('collision_energy_ev')
            # training cast ce strikt naar Float64: lijsten (stappen-CE) en tekst worden NaN -> onbekend-CE-codering
            ce = float(ce) if isinstance(ce, (int, float)) and not isinstance(ce, bool) else None
            m, v = peaks_of(r['ms2_mzs'], r['ms2_normalized_intensities'], float(r['precursor_mz']))
            keep = v > 0
            vecs.append(bin_spec(m[keep], v[keep], float(r['precursor_mz'])))
        bins_of[mid] = np.stack(vecs) if vecs else None
    for i in range(len(mids)):
        mid = mids[i]
        zmol = zm_all[uidx[smis[i]]]
        z, mt, _ = per_mol[mid]
        bi[i] = float((zmol.expand(z.shape[0], -1) * z).sum(-1).mean())
        jp[i] = float(jepa_scores(zmol.expand(z.shape[0], -1), z, torch.from_numpy(mt)).mean())
        bv = bins_of[mid]
        with torch.no_grad():
            pred = fwd(torch.from_numpy(np.repeat(X[uidx[smis[i]]][None, :], z.shape[0], 0)),
                       torch.from_numpy(mt))
            fw[i] = float((pred * torch.from_numpy(bv)).sum(-1).mean())
        nsp[i] = z.shape[0]
    pl.DataFrame({'molecule_id': mids, 'cand_key': keys, 'cas9_bi': bi, 'cas9_jepa': jp,
                  'cas9_fwd': fw, 'n_spectra': nsp}) \
        .write_parquet(OUT / f'cas9feat_{s:02d}.parquet')
    n_rows_total += len(mids)
    print('shard', s, 'rijen', len(mids), 'uniek', len(uniq), '|', round(time.monotonic() - t0), 's', flush=True)

print(json.dumps({'rows': n_rows_total, 'seconds': round(time.monotonic() - t0)}))
