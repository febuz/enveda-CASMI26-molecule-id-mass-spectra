#!/usr/bin/env python3
"""C6 step D2: is DreaMS similarity a better analog-neighbour finder than our binned cosine? (Claude, 04-12; issue #15)

Pre-registered in PREREGISTRATION.md (committed before any D2 output). Colab CPU, read-only.
Inputs: train.parquet (competition), develuse/casmi26-library-asset kernel output (production multi library: LT.npz, refs.parquet),
develuse/casmi26-dreams-ssl-embeddings (D1: emb256.npy, pca.npz), COCONUT catalogue (develuse/casmi26-ensemble-assets).
Production code reused verbatim: numeric_contract.py (identity = stereo-stripped tautomer-canonical metric key, GEN = Morgan
r2/2048, spectral_matrix, neutral_mass) and the analog formula of query_features.candidate_panel (first 8 distinct library
identities among the top-256 hits of the query's polarity, w = score^3, analog(c) = sum w/sum(w) * Tanimoto(nb, c),
averaged over the query's spectra).
Arms: cos = binned cosine (production); dre = DreaMS cosine on emb256; mix = z(cos) + z(dre) within the candidate set.
Hiding on the METRIC key (no alias leak): class 2 = every library row whose metric key equals the truth's; class 3 = also
every library metric key with Tanimoto >= 0.7 to the truth.
Panels: TIMSDEV = manifest identities from enveda-np-examples, timsTOF spectra only; NPDEV = NP-DEV (324) ∩ manifest, all
spectra. Gate pool = TIMSDEV ∪ NPDEV deduplicated by key (TIMSDEV unit kept). Strata: non-MSG / MSG (any train row of the
identity from a MassSpecGym ingest_lib).
Stage 0 (parity): re-embed 256 library rows on CPU in fp32 with the same core and pca.npz; median cosine vs emb256 (fp16
autocast) must be >= 0.99, else a negative D2 is not interpretable.
"""
import os, sys, json, subprocess, time, zipfile, pickle, hashlib, urllib.request
from multiprocessing import Pool
from pathlib import Path
import faulthandler; faulthandler.enable()   # v2 (04-12): v1 died silently after 401/434 units; native crashes now print a trace
T0 = time.monotonic(); W = Path('/content/d2'); D = W/'data'; D.mkdir(parents=True, exist_ok=True); sys.path.insert(0, str(W))
log = lambda **k: print(json.dumps({**k, 't': round(time.monotonic()-T0, 1)}, default=str), flush=True)
subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'polars', 'pyarrow', 'kaggle==2.2.5', 'rdkit==2026.3.3', 'scipy'], check=True)
os.environ['KAGGLE_API_TOKEN'] = (Path.home()/'.kaggle/access_token').read_text().strip()
import numpy as np, polars as pl, pyarrow.parquet as pq
from scipy import sparse
from rdkit import Chem, DataStructs
from rdkit.Chem import rdMolDescriptors
import numeric_contract as NC
from kaggle.api.kaggle_api_extended import KaggleApi
api = KaggleApi(); api.authenticate()
if not (D/'train.parquet').exists():
    api.competition_download_file('enveda-CASMI26-molecule-id-mass-spectra', 'train.parquet', path=str(D), quiet=True)
    for z in D.glob('*.zip'): zipfile.ZipFile(z).extractall(D); z.unlink()
if not (D/'lib').exists():
    (D/'lib').mkdir(); api.kernels_output('develuse/casmi26-library-asset', path=str(D/'lib'), force=True, quiet=True)
if not (D/'dreams').exists():
    (D/'dreams').mkdir(); api.kernels_output('develuse/casmi26-dreams-ssl-embeddings', path=str(D/'dreams'), force=True, quiet=True)
if not (D/'coconut_catalog.parquet').exists():
    api.dataset_download_file('develuse/casmi26-ensemble-assets', 'coconut_catalog.parquet', path=str(D), quiet=True)
    for z in D.glob('*.zip'): zipfile.ZipFile(z).extractall(D); z.unlink()
N = pq.ParquetFile(D/'train.parquet').metadata.num_rows
EMB = np.load(next((D/'dreams').rglob('emb256.npy')), mmap_mode='r'); assert EMB.shape == (N, 256), (EMB.shape, N)
LT = sparse.load_npz(next((D/'lib').rglob('LT.npz'))).tocsr()
refs = pl.read_parquet(next((D/'lib').rglob('refs.parquet')))
meta = pl.read_parquet(D/'train.parquet', columns=['inchikey14', 'normalized_smiles', 'ingest_lib', 'instrument_type', 'adduct', 'ionization_mode', 'precursor_mz']).with_row_index('row_id')
lib_rows = refs['row_id'].to_numpy(); assert LT.shape[1] == len(lib_rows)
smp = np.random.default_rng(1).choice(len(lib_rows), 2000, replace=False)
assert all(meta['inchikey14'][int(lib_rows[i])] == refs['inchikey14'][int(i)] for i in smp), 'library asset row_id misaligned with train.parquet'
log(stage='inputs', train_rows=N, lib=len(lib_rows), LT=LT.shape, ingest_libs=sorted(meta['ingest_lib'].unique().to_list()))

# ---- stage 0: fp32 parity of the fp16-autocast D1 embeddings
import torch, dreams_b_core as C
class _Stub:
    def __init__(self, *a, **k): pass
    def __setstate__(self, s): self.__dict__.update(s if isinstance(s, dict) else {'_state': s})
class _Unpickler(pickle.Unpickler):
    def find_class(self, module, name):
        try: return super().find_class(module, name)
        except Exception: return _Stub
class _PM:
    Unpickler = _Unpickler
    @staticmethod
    def load(f, **kw): return _Unpickler(f, **kw).load()
ck = D/'ssl_model.ckpt'
if not ck.exists(): urllib.request.urlretrieve('https://zenodo.org/api/records/10997887/files/ssl_model.ckpt/content', ck)
h = hashlib.sha256()
with open(ck, 'rb') as f:
    for b in iter(lambda: f.read(1 << 24), b''): h.update(b)
assert h.hexdigest() == '4b73da583a4b4e4abef4bb3ab496dc12f716ed484ea0e4066ad45d6952856fef'
raw = torch.load(ck, map_location='cpu', weights_only=False, pickle_module=_PM); sd = raw.get('state_dict', raw)
model = C.DreaMSBackbone(n_frozen=7); own = model.state_dict()
model.load_backbone({k: sd[[s for s in sd if s == k or s.endswith('.'+k)][0]] for k in own}); model.eval(); del raw, sd
pca = np.load(next((D/'dreams').rglob('pca.npz'))); mu, Wp = pca['mean'], pca['components']
def dprep(mz, it, prec, n=C.N_PEAKS):
    mz = np.asarray(mz if mz is not None else [], np.float64); it = np.asarray(it if it is not None else [], np.float64)
    ok = np.isfinite(mz) & np.isfinite(it) & (mz > 0) & (it > 0); mz, it = mz[ok], it[ok]
    out = np.zeros((n+1, 2), np.float32); out[0] = [prec, C.PREC_INTENS]
    if len(it):
        it = it/it.max()
        if len(it) > n: ix = np.argsort(it)[-n:]; mz, it = mz[ix], it[ix]
        o = np.argsort(mz); out[1:len(mz)+1, 0] = mz[o]; out[1:len(mz)+1, 1] = it[o]/it.max()
    return out
prow = np.sort(lib_rows[np.random.default_rng(2).choice(len(lib_rows), 256, replace=False)])
tab = pq.read_table(D/'train.parquet', columns=['ms2_mzs', 'ms2_normalized_intensities', 'precursor_mz']).take(prow)
S0 = np.stack([dprep(m, i, p or 0.) for m, i, p in zip(tab.column(0).to_pylist(), tab.column(1).to_pylist(), tab.column(2).to_pylist())]); del tab
with torch.inference_mode():
    e = torch.nn.functional.normalize(model(torch.from_numpy(S0)).float(), dim=-1).numpy()
y = (e - mu) @ Wp; y /= np.linalg.norm(y, axis=1, keepdims=True) + 1e-9
pc = (y * np.asarray(EMB[prow], np.float32)).sum(1); parity = {'median_cos': round(float(np.median(pc)), 5), 'min_cos': round(float(pc.min()), 5), 'pass': bool(np.median(pc) >= .99)}
log(stage='parity', **parity); del model; ck.unlink()

# ---- metric keys (production identity) for library refs, truths and candidates
def _ident(s):
    r = NC.identity(s) if s else None
    return r if r else (None, None)
usmi = sorted(set(refs['normalized_smiles'].to_list())); IDM = W/'idm_cache.pkl'
if IDM.exists():
    idm = pickle.loads(IDM.read_bytes())
else:
    with Pool(os.cpu_count()) as pool: idm = dict(zip(usmi, pool.map(_ident, usmi, chunksize=2000)))
    IDM.write_bytes(pickle.dumps(idm))
lib_mkey = np.asarray([idm[s][0] or f'?{i}' for i, s in enumerate(refs['normalized_smiles'].to_list())], dtype=object)
lib_rep = [idm[s][1] or s for s in refs['normalized_smiles'].to_list()]
lib_pol = np.asarray([str(x).lower() for x in refs['ionization_mode'].to_list()])
LE = np.asarray(EMB[lib_rows], dtype=np.float32)
mk_rep = {}
for k, s in zip(lib_mkey.tolist(), lib_rep): mk_rep.setdefault(k, s)
mk_ids = [k for k in mk_rep if not k.startswith('?')]
def safe_fp(s):
    m = Chem.MolFromSmiles(s) if s else None
    return NC.GEN.GetFingerprint(m) if m is not None else None
mk_fps = [safe_fp(mk_rep[k]) for k in mk_ids]; ok_mk = [i for i, f in enumerate(mk_fps) if f is not None]; okfps = [mk_fps[i] for i in ok_mk]
log(stage='metric_keys', lib_smiles=len(usmi), lib_metric_keys=len(mk_ids), unparsed=int(sum(1 for k in lib_mkey if k.startswith('?'))))

coco = pl.read_parquet(D/'coconut_catalog.parquet', columns=['smiles', 'mass']).filter(pl.col('mass').is_finite()).sort('mass')
CM = coco['mass'].to_numpy(); CS = coco['smiles'].to_list()
manifest = set(json.loads((W/'fpnet_excluded_identities.json').read_text()))
np_keys = {k[:14] for k in json.loads((W/'t9_np_dev_keys.json').read_text())}
libs_of = dict(meta.group_by('inchikey14').agg(pl.col('ingest_lib').unique()).iter_rows())
is_msg = lambda k: any(('massspecgym' in str(x).lower()) or str(x).lower() == 'msg' for x in libs_of.get(k, []))
qrows = meta.filter(pl.col('inchikey14').is_in(sorted(manifest)))
units = []
for pn in ('TIMSDEV', 'NPDEV'):
    if pn == 'TIMSDEV':
        x = qrows.filter((pl.col('ingest_lib') == 'enveda-np-examples') & pl.col('instrument_type').cast(pl.String).str.to_lowercase().str.contains('timstof'))
    else:
        x = qrows.filter(pl.col('inchikey14').is_in(sorted(np_keys)))
    for k, g in x.group_by('inchikey14', maintain_order=True):
        units.append((pn, k[0], g.head(8).to_dicts()))
rows_all = np.asarray(sorted({r['row_id'] for _, _, sp in units for r in sp}), np.int64); peaks = {}; off = 0
for b in pq.ParquetFile(D/'train.parquet').iter_batches(batch_size=65536, columns=['ms2_mzs', 'ms2_normalized_intensities']):
    lo, hi = int(np.searchsorted(rows_all, off)), int(np.searchsorted(rows_all, off+len(b)))
    if hi > lo:
        bb = b.take(rows_all[lo:hi]-off)
        for t, (m_, v_) in enumerate(zip(bb.column(0).to_pylist(), bb.column(1).to_pylist())): peaks[int(rows_all[lo+t])] = (m_ or [], v_ or [])
    off += len(b)
log(stage='units', n=len(units), by_panel={p: sum(1 for u in units if u[0] == p) for p in ('TIMSDEV', 'NPDEV')})
H = np.concatenate([[0.0], np.cumsum(1.0/np.arange(1, 26))])
_cand = {}
def cand_info(s):
    if s not in _cand:
        m = Chem.MolFromSmiles(s) if s else None
        _cand[s] = (NC.GEN.GetFingerprint(m), rdMolDescriptors.CalcMolFormula(m)) if m is not None else (None, None)
    return _cand[s]

def neighbours(scores, hide, pol):
    sc = np.where(~hide & (lib_pol == pol), scores, 0.0); kk = 256
    idx = np.argpartition(sc, -kk)[-kk:]; idx = idx[np.argsort(-sc[idx], kind='stable')]; nb, seen = [], set()
    for j in idx:
        if sc[j] <= 0 or len(nb) >= 8: break
        if lib_mkey[j] in seen: continue
        seen.add(lib_mkey[j]); nb.append((lib_rep[j], float(sc[j])**3))
    return nb

def rr(score, tpos):
    ts = score[tpos]; better = int((score > ts).sum()); ties = int((score == ts).sum())
    return float(np.mean([1/r if r <= 25 else 0 for r in range(better+1, better+ties+1)]))

JL = W/'d2_records.jsonl'; recs = [json.loads(l) for l in JL.read_text().splitlines()] if JL.exists() else []
done_units = {(r['panel'], r['key']) for r in recs}; log(stage='resume', already=len(done_units))
def _emit(rec):
    recs.append(rec)
    with open(JL, 'a') as fh: fh.write(json.dumps(rec) + '\n')
for ui, (pn, k, sp) in enumerate(units):
    if (pn, k) in done_units: continue
    smi = sp[0]['normalized_smiles']; tid = _ident(smi); tk = tid[0]; base = {'panel': pn, 'key': k, 'msg': is_msg(k), 'n_spec': len(sp)}
    masses = [x for x in (NC.neutral_mass(r['precursor_mz'], r['adduct']) for r in sp) if np.isfinite(x)]
    tm = Chem.MolFromSmiles(smi) if smi else None
    if not masses or tk is None or tm is None: _emit({**base, 'status': 'no_mass_or_key'}); continue
    mass = float(np.median(masses)); tol = max(.003, mass*30e-6); tform = rdMolDescriptors.CalcMolFormula(tm)
    i0, i1 = int(np.searchsorted(CM, mass-tol)), int(np.searchsorted(CM, mass+tol, side='right'))
    cf, tpos = [], []
    for s in CS[i0:i1]:
        f_, form = cand_info(s)
        if f_ is None: continue
        if form == tform and _ident(s)[0] == tk:
            if tpos: continue   # tautomer/stereo duplicate of the truth: keep one
            tpos.append(len(cf))
        cf.append(f_)
    if not tpos or len(cf) < 2: _emit({**base, 'status': 'truth_not_in_window', 'n': len(cf)}); continue
    tpos = tpos[0]
    Q = NC.spectral_matrix((peaks[r['row_id']][0], peaks[r['row_id']][1], r['precursor_mz']) for r in sp)
    qe = np.asarray(EMB[[r['row_id'] for r in sp]], np.float32)
    S = {'cos': [(Q[i] @ LT).toarray().ravel() for i in range(len(sp))], 'dre': [LE @ qe[i] for i in range(len(sp))]}
    tf = NC.GEN.GetFingerprint(tm); sims = np.asarray(DataStructs.BulkTanimotoSimilarity(tf, okfps))
    near = {mk_ids[ok_mk[i]] for i in np.flatnonzero(sims >= .7)} | {tk}
    hide = {'class2': lib_mkey == tk, 'class3': np.isin(lib_mkey, list(near))}
    out = {**base, 'status': 'scored', 'n': len(cf), 'class3_hidden_keys': len(near)}
    for cls, hd in hide.items():
        A = {}
        for name in ('cos', 'dre'):
            acc = np.zeros(len(cf))
            for i, r in enumerate(sp):
                nb = neighbours(S[name][i], hd, str(r['ionization_mode']).lower()); tot = sum(w for _, w in nb)
                for s_, w in nb:
                    f_ = safe_fp(s_)
                    if f_ is not None and tot > 0: acc += w/tot*np.asarray(DataStructs.BulkTanimotoSimilarity(f_, cf))
            A[name] = acc/len(sp)
        z = lambda a: (a-a.mean())/(a.std()+1e-9)
        A['mix'] = z(A['cos']) + z(A['dre'])
        for name, a in A.items(): out[f'{cls}_{name}'] = rr(a, tpos)
        out[f'{cls}_random'] = H[min(len(cf), 25)]/len(cf)
    _emit(out)
    if ui % 25 == 0: log(stage='progress', done=ui+1, of=len(units))
pl.DataFrame(recs, infer_schema_length=None).write_parquet(W/'d2_records.parquet')

rng = np.random.default_rng(20261205)
def summarise(R):
    d = {'n': len(R)}
    for cls in ('class2', 'class3'):
        for name in ('random', 'cos', 'dre', 'mix'): d[f'{cls}_{name}'] = round(float(np.mean([r[f'{cls}_{name}'] for r in R])), 4) if R else None
        for name in ('dre', 'mix'):
            diff = np.asarray([r[f'{cls}_{name}'] - r[f'{cls}_cos'] for r in R])
            if len(diff):
                bt = diff[rng.integers(0, len(diff), (2000, len(diff)))].mean(1)
                d[f'{cls}_{name}_minus_cos'] = {'mean': round(float(diff.mean()), 4), 'lo90': round(float(np.quantile(bt, .05)), 4), 'hi90': round(float(np.quantile(bt, .95)), 4)}
    return d
scored = [r for r in recs if r['status'] == 'scored']
pool_ = {}
for r in scored:
    if r['key'] not in pool_ or r['panel'] == 'TIMSDEV': pool_[r['key']] = r
pool_ = list(pool_.values())
rep = {'parity': parity, 'coverage': {p: {'units': sum(1 for r in recs if r['panel'] == p), 'scored': sum(1 for r in scored if r['panel'] == p)} for p in ('TIMSDEV', 'NPDEV')},
       'TIMSDEV': summarise([r for r in scored if r['panel'] == 'TIMSDEV']), 'NPDEV': summarise([r for r in scored if r['panel'] == 'NPDEV']),
       'POOL': summarise(pool_), 'POOL_nonMSG': summarise([r for r in pool_ if not r['msg']]), 'POOL_MSG': summarise([r for r in pool_ if r['msg']])}
for kx, v in rep.items(): log(stage='summary', part=kx, **(v if isinstance(v, dict) else {}))
(W/'d2_report.json').write_text(json.dumps(rep, indent=1)); log(stage='done')
