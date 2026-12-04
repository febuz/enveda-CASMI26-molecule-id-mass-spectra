#!/usr/bin/env python3
"""C10b: does the all-spectra library starve the analog channel at k = 256? (Claude, 05-12; mission 0.45; issue #15)

Pre-registered in PREREGISTRATION_C10B.md (committed before output). Colab CPU, read-only.
Risk: production takes the first 8 distinct library identities among the top-256 rows. With every train spectrum (median
170 rows for a test-like identity) the top 256 rows may hold fewer distinct identities, so classes 2/3 (about 75% of the
test) may lose analog neighbours, which the class-1 C10 screen did not measure.
Arms (query side and everything else production): (cap3, k=256) = V33a; (all, k=256) = V39r; (all, k=2048).
Panels and hiding as C6 D2 / C11 (TIMSDEV timsTOF-only, NP-DEV, POOL dedup; metric key): class 1 = the query's own rows
hidden, direct `library` MRR@25; classes 2/3 = production analog-alone MRR@25. Also reports the mean number of distinct
identities found in the top-k rows.
"""
import os, sys, json, subprocess, time, zipfile, pickle
import faulthandler; faulthandler.enable()
from multiprocessing import Pool
from pathlib import Path
T0 = time.monotonic(); W = Path('/content/c10b'); D = W/'data'; D.mkdir(parents=True, exist_ok=True); sys.path.insert(0, str(W))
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
for sub, ref in (('cap3', 'develuse/casmi26-library-asset'), ('all', 'develuse/casmi26-library-asset-all')):
    if not (D/sub).exists(): (D/sub).mkdir(); api.kernels_output(ref, path=str(D/sub), force=True, quiet=True)
if not (D/'coconut_catalog.parquet').exists():
    api.dataset_download_file('develuse/casmi26-ensemble-assets', 'coconut_catalog.parquet', path=str(D), quiet=True)
    for z in D.glob('*.zip'): zipfile.ZipFile(z).extractall(D); z.unlink()
def _ident(s):
    r = NC.identity(s) if s else None
    return r if r else (None, None)
LIB = {}
for sub in ('cap3', 'all'):
    LT = sparse.load_npz(next((D/sub).rglob('LT.npz'))).tocsr(); refs = pl.read_parquet(next((D/sub).rglob('refs.parquet')))
    assert LT.shape[1] == refs.height; LIB[sub] = {'LT': LT, 'refs': refs}
usmi = sorted(set(LIB['all']['refs']['normalized_smiles'].to_list()) | set(LIB['cap3']['refs']['normalized_smiles'].to_list())); IDM = W/'idm_cache.pkl'
if IDM.exists(): idm = pickle.loads(IDM.read_bytes())
else:
    with Pool(os.cpu_count()) as pool: idm = dict(zip(usmi, pool.map(_ident, usmi, chunksize=2000)))
    IDM.write_bytes(pickle.dumps(idm))
for sub, L in LIB.items():
    smis = L['refs']['normalized_smiles'].to_list()
    L['mkey'] = np.asarray([idm[s][0] or f'?{i}' for i, s in enumerate(smis)], dtype=object); L['rep'] = [idm[s][1] or s for s in smis]
    L['pol'] = np.asarray([str(x).lower() for x in L['refs']['ionization_mode'].to_list()]); L['rowpos'] = {int(r): j for j, r in enumerate(L['refs']['row_id'].to_list())}
log(stage='libraries', cap3=LIB['cap3']['LT'].shape, all=LIB['all']['LT'].shape, smiles=len(usmi))
A = LIB['all']; mk_rep = {}
for k, s in zip(A['mkey'].tolist(), A['rep']): mk_rep.setdefault(k, s)
mk_ids = [k for k in mk_rep if not k.startswith('?')]
def safe_fp(s):
    m = Chem.MolFromSmiles(s) if s else None
    return NC.GEN.GetFingerprint(m) if m is not None else None
mk_fps = [safe_fp(mk_rep[k]) for k in mk_ids]; ok_mk = [i for i, f in enumerate(mk_fps) if f is not None]; okfps = [mk_fps[i] for i in ok_mk]
plain2m = dict(zip(A['refs']['inchikey14'].to_list(), A['mkey'].tolist()))
coco = pl.read_parquet(D/'coconut_catalog.parquet', columns=['smiles', 'mass']).filter(pl.col('mass').is_finite()).sort('mass')
CM = coco['mass'].to_numpy(); CS = coco['smiles'].to_list()
meta = pl.read_parquet(D/'train.parquet', columns=['inchikey14', 'normalized_smiles', 'ingest_lib', 'instrument_type', 'adduct', 'ionization_mode', 'precursor_mz']).with_row_index('row_id')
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
log(stage='units', n=len(units))
H = np.concatenate([[0.0], np.cumsum(1.0/np.arange(1, 26))]); ARMS = (('cap3', 256), ('all', 256), ('all', 2048))
_ck = {}
def cand(s, tform, tk):
    if s not in _ck:
        m = Chem.MolFromSmiles(s) if s else None
        _ck[s] = (Chem.MolToInchiKey(m)[:14], rdMolDescriptors.CalcMolFormula(m), NC.GEN.GetFingerprint(m)) if m is not None else (None, None, None)
    pk, form, f_ = _ck[s]
    if pk is None: return None, None
    if form == tform and _ident(s)[0] == tk: return tk, f_
    return plain2m.get(pk) or 'p:'+pk, f_
def rr(score, tpos):
    ts = score[tpos]; better = int((score > ts).sum()); ties = int((score == ts).sum())
    return float(np.mean([1/r if r <= 25 else 0 for r in range(better+1, better+ties+1)]))
JL = W/'c10b_records.jsonl'; recs = [json.loads(l) for l in JL.read_text().splitlines()] if JL.exists() else []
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
        tpos = ckeys.index(tk); cpos = {c: j for j, c in enumerate(ckeys)}
        sims = np.asarray(DataStructs.BulkTanimotoSimilarity(NC.GEN.GetFingerprint(tm), okfps))
        near = {mk_ids[ok_mk[i]] for i in np.flatnonzero(sims >= .7)} | {tk}
        Q = NC.spectral_matrix((peaks[r['row_id']][0], peaks[r['row_id']][1], r['precursor_mz']) for r in sp)
        rec.update(status='scored', n=len(ckeys))
        for sub in ('cap3', 'all'):
            L = LIB[sub]; raws = [(Q[i] @ L['LT']).toarray().ravel() for i in range(len(sp))]
            own = np.zeros(len(L['mkey']), bool)
            for r in sp:
                j = L['rowpos'].get(int(r['row_id']))
                if j is not None: own[j] = True
            hides = {'class1': own, 'class2': L['mkey'] == tk, 'class3': np.isin(L['mkey'], list(near))}
            for kk in sorted({kk for s_, kk in ARMS if s_ == sub}):
                for cls, hd in hides.items():
                    lib = np.zeros(len(ckeys)); acc = np.zeros(len(ckeys)); nids = []
                    for raw, r in zip(raws, sp):
                        sc = np.where(~hd & (L['pol'] == str(r['ionization_mode']).lower()), raw, 0.)
                        idx = np.argpartition(sc, -kk)[-kk:]; idx = idx[np.argsort(-sc[idx], kind='stable')]; nb, d = [], {}
                        for j in idx:
                            if sc[j] <= 0: break
                            kk_ = L['mkey'][j]
                            if kk_ in d: continue
                            d[kk_] = float(sc[j])
                            if len(nb) < 8: nb.append((L['rep'][j], float(sc[j])**3))
                        nids.append(len(d))
                        for c, v in d.items():
                            if c in cpos: lib[cpos[c]] += v
                        tot = sum(w for _, w in nb)
                        for s_, w in nb:
                            f_ = safe_fp(s_)
                            if f_ is not None and tot > 0: acc += w/tot*np.asarray(DataStructs.BulkTanimotoSimilarity(f_, cfps))
                    arm = f'{sub}_k{kk}'
                    rec[f'{cls}_{arm}'] = rr(lib/len(sp), tpos) if cls == 'class1' else rr(acc/len(sp), tpos)
                    rec[f'nid_{cls}_{arm}'] = float(np.mean(nids))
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
        base = np.asarray([r[f'{cls}_cap3_k256'] for r in R]); d[f'{cls}_cap3_k256'] = round(float(base.mean()), 4) if len(R) else None
        d[f'nid_{cls}'] = {f'{s}_k{k}': round(float(np.mean([r[f"nid_{cls}_{s}_k{k}"] for r in R])), 1) for s, k in ARMS} if R else None
        for s, k in ARMS[1:]:
            a = np.asarray([r[f'{cls}_{s}_k{k}'] for r in R]); df = a-base
            if len(df):
                bt = df[rng.integers(0, len(df), (2000, len(df)))].mean(1)
                d[f'{cls}_{s}_k{k}'] = {'mrr': round(float(a.mean()), 4), 'delta_vs_cap3': round(float(df.mean()), 4), 'lo90': round(float(np.quantile(bt, .05)), 4), 'hi90': round(float(np.quantile(bt, .95)), 4)}
        a2 = np.asarray([r[f'{cls}_all_k2048'] for r in R]); a1 = np.asarray([r[f'{cls}_all_k256'] for r in R]); df = a2-a1
        if len(df):
            bt = df[rng.integers(0, len(df), (2000, len(df)))].mean(1)
            d[f'{cls}_k2048_minus_k256_all'] = {'delta': round(float(df.mean()), 4), 'lo90': round(float(np.quantile(bt, .05)), 4), 'hi90': round(float(np.quantile(bt, .95)), 4)}
    return d
rep = {'TIMSDEV': summ([r for r in scored if r['panel'] == 'TIMSDEV']), 'NPDEV': summ([r for r in scored if r['panel'] == 'NPDEV']), 'POOL': summ(list(pool_.values()))}
for kx, v in rep.items(): log(stage='summary', part=kx, **v)
(W/'c10b_report.json').write_text(json.dumps(rep, indent=1)); log(stage='done')
