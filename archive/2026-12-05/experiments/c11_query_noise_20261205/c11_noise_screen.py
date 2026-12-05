#!/usr/bin/env python3
"""C11: query-side noise floor for the spectral matching (Claude, 04-12; mission 0.45; issue #15).

Pre-registered in PREREGISTRATION.md (committed before output). Colab CPU, read-only.
NOISE-1: 92.6% of test peaks are below 1% of the base peak; production clean_peaks keeps peaks >= 0.5% of the max for
library AND query spectra. Arms change ONLY the query side: peaks below f * max are dropped before
numeric_contract.spectral_matrix (whose own 0.5% floor is then a no-op). Library = production asset (cap 3), unchanged.
  f in {0.005 (production), 0.01, 0.02, 0.05}.
Measured on the same panels/hiding as C6 D2 (TIMSDEV timsTOF-only, NP-DEV; metric-key hiding):
  class 1 (truth's library rows kept; the query's own rows removed): direct `library` MRR@25 among COCONUT window + truth;
  class 2 / class 3: production analog-alone MRR@25.
Production code: numeric_contract (identity, GEN, spectral_matrix, neutral_mass), query_features analog formula.
"""
import os, sys, json, subprocess, time, zipfile, pickle
import faulthandler; faulthandler.enable()
from multiprocessing import Pool
from pathlib import Path
T0 = time.monotonic(); W = Path('/content/c11'); D = W/'data'; D.mkdir(parents=True, exist_ok=True); sys.path.insert(0, str(W))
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
if not (D/'coconut_catalog.parquet').exists():
    api.dataset_download_file('develuse/casmi26-ensemble-assets', 'coconut_catalog.parquet', path=str(D), quiet=True)
    for z in D.glob('*.zip'): zipfile.ZipFile(z).extractall(D); z.unlink()
LT = sparse.load_npz(next((D/'lib').rglob('LT.npz'))).tocsr(); refs = pl.read_parquet(next((D/'lib').rglob('refs.parquet')))
meta = pl.read_parquet(D/'train.parquet', columns=['inchikey14', 'normalized_smiles', 'ingest_lib', 'instrument_type', 'adduct', 'ionization_mode', 'precursor_mz']).with_row_index('row_id')
lib_rows = refs['row_id'].to_numpy(); assert LT.shape[1] == len(lib_rows)
def _ident(s):
    r = NC.identity(s) if s else None
    return r if r else (None, None)
usmi = sorted(set(refs['normalized_smiles'].to_list())); IDM = W/'idm_cache.pkl'
if IDM.exists(): idm = pickle.loads(IDM.read_bytes())
else:
    with Pool(os.cpu_count()) as pool: idm = dict(zip(usmi, pool.map(_ident, usmi, chunksize=2000)))
    IDM.write_bytes(pickle.dumps(idm))
lib_mkey = np.asarray([idm[s][0] or f'?{i}' for i, s in enumerate(refs['normalized_smiles'].to_list())], dtype=object)
lib_rep = [idm[s][1] or s for s in refs['normalized_smiles'].to_list()]
lib_pol = np.asarray([str(x).lower() for x in refs['ionization_mode'].to_list()])
mk_rep = {}
for k, s in zip(lib_mkey.tolist(), lib_rep): mk_rep.setdefault(k, s)
mk_ids = [k for k in mk_rep if not k.startswith('?')]
def safe_fp(s):
    m = Chem.MolFromSmiles(s) if s else None
    return NC.GEN.GetFingerprint(m) if m is not None else None
mk_fps = [safe_fp(mk_rep[k]) for k in mk_ids]; ok_mk = [i for i, f in enumerate(mk_fps) if f is not None]; okfps = [mk_fps[i] for i in ok_mk]
plain2m = dict(zip(refs['inchikey14'].to_list(), lib_mkey.tolist()))
log(stage='library', rows=len(lib_rows), metric_keys=len(mk_ids))
coco = pl.read_parquet(D/'coconut_catalog.parquet', columns=['smiles', 'mass']).filter(pl.col('mass').is_finite()).sort('mass')
CM = coco['mass'].to_numpy(); CS = coco['smiles'].to_list()
manifest = set(json.loads((W/'fpnet_excluded_identities.json').read_text())); np_keys = {k[:14] for k in json.loads((W/'t9_np_dev_keys.json').read_text())}
qrows = meta.filter(pl.col('inchikey14').is_in(sorted(manifest))); units = []
for pn in ('TIMSDEV', 'NPDEV'):
    x = (qrows.filter((pl.col('ingest_lib') == 'enveda-np-examples') & pl.col('instrument_type').cast(pl.String).str.to_lowercase().str.contains('timstof'))
         if pn == 'TIMSDEV' else qrows.filter(pl.col('inchikey14').is_in(sorted(np_keys))))
    for k, g in x.group_by('inchikey14', maintain_order=True): units.append((pn, k[0], g.head(8).to_dicts()))
rows_all = np.asarray(sorted({r['row_id'] for _, _, sp in units for r in sp}), np.int64); peaks = {}; off = 0
for b in pq.ParquetFile(D/'train.parquet').iter_batches(batch_size=65536, columns=['ms2_mzs', 'ms2_normalized_intensities']):
    lo, hi = int(np.searchsorted(rows_all, off)), int(np.searchsorted(rows_all, off+len(b)))
    if hi > lo:
        bb = b.take(rows_all[lo:hi]-off)
        for t, (m_, v_) in enumerate(zip(bb.column(0).to_pylist(), bb.column(1).to_pylist())): peaks[int(rows_all[lo+t])] = (m_ or [], v_ or [])
    off += len(b)
row_pos = {int(r): j for j, r in enumerate(lib_rows)}
log(stage='units', n=len(units))
H = np.concatenate([[0.0], np.cumsum(1.0/np.arange(1, 26))]); FLOORS = (0.005, 0.01, 0.02, 0.05)
_ck = {}
def cand(s, tform, tk):
    if s not in _ck:
        m = Chem.MolFromSmiles(s) if s else None
        _ck[s] = (Chem.MolToInchiKey(m)[:14], rdMolDescriptors.CalcMolFormula(m), NC.GEN.GetFingerprint(m)) if m is not None else (None, None, None)
    pk, form, f_ = _ck[s]
    if pk is None: return None, None
    if form == tform and _ident(s)[0] == tk: return tk, f_
    return plain2m.get(pk) or 'p:'+pk, f_
def floor_peaks(m, v, f):
    m = np.asarray(m, float); v = np.asarray(v, float)
    if len(v) and np.isfinite(v).any():
        keep = v >= f*np.nanmax(v); m, v = m[keep], v[keep]
    return m, v
def topk(sc, kk=256):
    idx = np.argpartition(sc, -kk)[-kk:]; return idx[np.argsort(-sc[idx], kind='stable')]
def rr(score, tpos):
    ts = score[tpos]; better = int((score > ts).sum()); ties = int((score == ts).sum())
    return float(np.mean([1/r if r <= 25 else 0 for r in range(better+1, better+ties+1)]))
JL = W/'c11_records.jsonl'; recs = [json.loads(l) for l in JL.read_text().splitlines()] if JL.exists() else []
done_units = {(r['panel'], r['key']) for r in recs}
for ui, (pn, k, sp) in enumerate(units):
    if (pn, k) in done_units: continue
    smi = sp[0]['normalized_smiles']; tk = _ident(smi)[0]; tm = Chem.MolFromSmiles(smi) if smi else None
    masses = [x for x in (NC.neutral_mass(r['precursor_mz'], r['adduct']) for r in sp) if np.isfinite(x)]
    rec = {'panel': pn, 'key': k}
    if not masses or tk is None or tm is None:
        rec['status'] = 'no_mass_or_key'
    else:
        mass = float(np.median(masses)); tol = max(.003, mass*30e-6); tform = rdMolDescriptors.CalcMolFormula(tm)
        i0, i1 = int(np.searchsorted(CM, mass-tol)), int(np.searchsorted(CM, mass+tol, side='right'))
        ckeys, cfps, seen = [], [], set()
        for s in CS[i0:i1]:
            ck, f_ = cand(s, tform, tk)
            if ck and ck not in seen and f_ is not None: seen.add(ck); ckeys.append(ck); cfps.append(f_)
        if tk not in seen: ckeys.append(tk); cfps.append(NC.GEN.GetFingerprint(tm))
        tpos = ckeys.index(tk)
        sims = np.asarray(DataStructs.BulkTanimotoSimilarity(NC.GEN.GetFingerprint(tm), okfps))
        near = {mk_ids[ok_mk[i]] for i in np.flatnonzero(sims >= .7)} | {tk}
        own = np.zeros(len(lib_rows), bool)
        for r in sp:
            if int(r['row_id']) in row_pos: own[row_pos[int(r['row_id'])]] = True
        hides = {'class1': own, 'class2': lib_mkey == tk, 'class3': np.isin(lib_mkey, list(near))}
        rec.update(status='scored', n=len(ckeys))
        for f in FLOORS:
            Q = NC.spectral_matrix((*floor_peaks(peaks[r['row_id']][0], peaks[r['row_id']][1], f), r['precursor_mz']) for r in sp)
            raws = [(Q[i] @ LT).toarray().ravel() for i in range(len(sp))]
            for cls, hd in hides.items():
                lib = np.zeros(len(ckeys)); acc = np.zeros(len(ckeys)); cpos = {c: j for j, c in enumerate(ckeys)}
                for raw, r in zip(raws, sp):
                    sc = np.where(~hd & (lib_pol == str(r['ionization_mode']).lower()), raw, 0.); nb, d = [], {}
                    for j in topk(sc):
                        if sc[j] <= 0: break
                        kk_ = lib_mkey[j]
                        if kk_ in d: continue
                        d[kk_] = float(sc[j])
                        if len(nb) < 8: nb.append((lib_rep[j], float(sc[j])**3))
                    for c, v in d.items():
                        if c in cpos: lib[cpos[c]] += v
                    tot = sum(w for _, w in nb)
                    for s_, w in nb:
                        f_ = safe_fp(s_)
                        if f_ is not None and tot > 0: acc += w/tot*np.asarray(DataStructs.BulkTanimotoSimilarity(f_, cfps))
                key = f'{cls}_f{f}'
                rec[key] = rr(lib/len(sp), tpos) if cls == 'class1' else rr(acc/len(sp), tpos)
        rec['random'] = H[min(len(ckeys), 25)]/len(ckeys)
    recs.append(rec)
    with open(JL, 'a') as fh: fh.write(json.dumps(rec) + '\n')
    if ui % 25 == 0: log(stage='progress', done=ui+1, of=len(units))
rng = np.random.default_rng(20261205); scored = [r for r in recs if r['status'] == 'scored']; pool_ = {}
for r in scored:
    if r['key'] not in pool_ or r['panel'] == 'TIMSDEV': pool_[r['key']] = r
def summ(R):
    d = {'n': len(R)}
    for cls in ('class1', 'class2', 'class3'):
        base = np.asarray([r[f'{cls}_f0.005'] for r in R])
        d[f'{cls}_f0.005'] = round(float(base.mean()), 4) if len(R) else None
        for f in FLOORS[1:]:
            a = np.asarray([r[f'{cls}_f{f}'] for r in R]); df = a - base
            if len(df):
                bt = df[rng.integers(0, len(df), (2000, len(df)))].mean(1)
                d[f'{cls}_f{f}'] = {'mrr': round(float(a.mean()), 4), 'delta': round(float(df.mean()), 4), 'lo90': round(float(np.quantile(bt, .05)), 4), 'hi90': round(float(np.quantile(bt, .95)), 4)}
    return d
rep = {'TIMSDEV': summ([r for r in scored if r['panel'] == 'TIMSDEV']), 'NPDEV': summ([r for r in scored if r['panel'] == 'NPDEV']), 'POOL': summ(list(pool_.values()))}
for kx, v in rep.items(): log(stage='summary', part=kx, **v)
(W/'c11_report.json').write_text(json.dumps(rep, indent=1)); log(stage='done')
