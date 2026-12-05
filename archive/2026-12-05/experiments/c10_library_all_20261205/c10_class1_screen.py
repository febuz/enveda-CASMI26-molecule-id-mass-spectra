#!/usr/bin/env python3
"""C10 class-1 screen: library cap 3 per (identity, polarity) vs ALL train spectra (Claude, 04-12; mission 0.45; issue #15).

Pre-registered in PREREGISTRATION.md (committed before output). Colab CPU, read-only.
Test-like simulation of class 1: queries are the timsTOF spectra of enveda-np-examples identities. ALL enveda-np-examples
rows of those identities are removed from the library (the hidden test brings new spectra of its identities, not these),
so only other-source reference spectra can match. Panel = identities that keep >= 1 non-np-examples row (class 1 after
hiding). Arms on the same remaining rows:
  cap3: the production rule (build_library_asset.py) re-applied to the remaining rows: priority enveda-np-examples >
        enveda-180 > pluskal_ms2 > rest, then |CE-30|, then row_id; <= 3 per (inchikey14, polarity);
  all:  every remaining row.
Production code: numeric_contract (identity, spectral_matrix, neutral_mass, GEN); direct score as query_features
(top-256 rows of the query polarity, best row per metric key), library = mean over the query's spectra, dmax = max.
Candidates: COCONUT ±30 ppm of the median neutral mass plus the truth if absent (class 1: the truth is a library identity).
Keys: same-formula candidates get the full metric key (truth merge); others map via train inchikey14 -> metric key, so
library decoys carry their library scores. Metrics: MRR@25 of the truth by `library` and by `dmax` (expected rank under ties), top-1 hit rate
(truth metric key = best library identity), per arm; paired bootstrap all - cap3.
"""
import os, sys, json, subprocess, time, zipfile
from multiprocessing import Pool
from pathlib import Path
T0 = time.monotonic(); W = Path('/content/c10'); D = W/'data'; D.mkdir(parents=True, exist_ok=True); sys.path.insert(0, str(W))
log = lambda **k: print(json.dumps({**k, 't': round(time.monotonic()-T0, 1)}, default=str), flush=True)
subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'polars', 'pyarrow', 'kaggle==2.2.5', 'rdkit==2026.3.3', 'scipy'], check=True)
os.environ['KAGGLE_API_TOKEN'] = (Path.home()/'.kaggle/access_token').read_text().strip()
import numpy as np, polars as pl, pyarrow.parquet as pq
from scipy import sparse
from rdkit import Chem
from rdkit.Chem import rdMolDescriptors
import numeric_contract as NC
from kaggle.api.kaggle_api_extended import KaggleApi
api = KaggleApi(); api.authenticate()
if not (D/'train.parquet').exists():
    api.competition_download_file('enveda-CASMI26-molecule-id-mass-spectra', 'train.parquet', path=str(D), quiet=True)
    for z in D.glob('*.zip'): zipfile.ZipFile(z).extractall(D); z.unlink()
if not (D/'coconut_catalog.parquet').exists():
    api.dataset_download_file('develuse/casmi26-ensemble-assets', 'coconut_catalog.parquet', path=str(D), quiet=True)
    for z in D.glob('*.zip'): zipfile.ZipFile(z).extractall(D); z.unlink()
TR = D/'train.parquet'; schema = pq.read_schema(TR).names; has_ce = 'collision_energy_ev' in schema
meta = pl.read_parquet(TR, columns=['inchikey14', 'normalized_smiles', 'ingest_lib', 'instrument_type', 'ionization_mode', 'adduct', 'precursor_mz'] + (['collision_energy_ev'] if has_ce else [])).with_row_index('row_id')
meta = meta.with_columns(pl.col('ionization_mode').cast(pl.String).str.to_lowercase(), pl.col('row_id').cast(pl.Int64))
if has_ce and isinstance(meta.schema['collision_energy_ev'], (pl.List, pl.Array)):
    meta = meta.with_columns(pl.col('collision_energy_ev').list.mean())
npx = set(meta.filter(pl.col('ingest_lib') == 'enveda-np-examples')['inchikey14'].unique().to_list())
hidden = meta.filter(pl.col('inchikey14').is_in(sorted(npx)) & (pl.col('ingest_lib') == 'enveda-np-examples'))
rest = meta.filter(~pl.col('row_id').is_in(hidden['row_id']))
has_other = set(rest.filter(pl.col('inchikey14').is_in(sorted(npx)))['inchikey14'].unique().to_list())
pri = (pl.when(pl.col('ingest_lib') == 'enveda-np-examples').then(0).when(pl.col('ingest_lib') == 'enveda-180').then(1)
       .when(pl.col('ingest_lib') == 'pluskal_ms2').then(2).otherwise(3))
dist = (pl.col('collision_energy_ev').cast(pl.Float64, strict=False).fill_null(30.)-30).abs() if has_ce else pl.lit(0.)
cap_rows = set(rest.with_columns(pri.alias('p'), dist.alias('d')).sort(['p', 'd', 'row_id'])
               .group_by(['inchikey14', 'ionization_mode'], maintain_order=True).head(3)['row_id'].to_list())
lib_rows = rest['row_id'].to_numpy(); in_cap = np.isin(lib_rows, np.fromiter(cap_rows, np.int64))
log(stage='split', np_identities=len(npx), hidden_rows=hidden.height, panel_class1=len(has_other), lib_all=len(lib_rows), lib_cap3=int(in_cap.sum()))

# spectral matrix of every remaining row (blocks, as build_library_asset.py)
blocks, off, pos = [], 0, 0; keep = np.zeros(meta.height, bool); keep[lib_rows] = True
for b in pq.ParquetFile(TR).iter_batches(batch_size=20000, columns=['ms2_mzs', 'ms2_normalized_intensities', 'precursor_mz']):
    ix = np.flatnonzero(keep[off:off+len(b)])
    if len(ix):
        bb = b.take(ix); blocks.append(NC.spectral_matrix(zip(bb.column(0).to_pylist(), bb.column(1).to_pylist(), bb.column(2).to_pylist())))
    off += len(b)
    if off % 500000 < 20000: log(stage='matrix', rows=off)
LT = sparse.vstack(blocks, format='csr').T.tocsr(); del blocks; assert LT.shape[1] == len(lib_rows)
log(stage='matrix_done', shape=LT.shape, nnz=int(LT.nnz))

def _ident(s):
    r = NC.identity(s) if s else None
    return r if r else (None, None)
lib_smi = rest['normalized_smiles'].to_list(); usmi = sorted(set(lib_smi))
with Pool(os.cpu_count()) as pool: idm = dict(zip(usmi, pool.map(_ident, usmi, chunksize=2000)))
lib_mkey = np.asarray([idm[s][0] or f'?{i}' for i, s in enumerate(lib_smi)], dtype=object)
lib_pol = rest['ionization_mode'].to_numpy()
log(stage='metric_keys', smiles=len(usmi))

coco = pl.read_parquet(D/'coconut_catalog.parquet', columns=['smiles', 'mass']).filter(pl.col('mass').is_finite()).sort('mass')
CM = coco['mass'].to_numpy(); CS = coco['smiles'].to_list()
q = hidden.filter(pl.col('inchikey14').is_in(sorted(has_other)) & pl.col('instrument_type').cast(pl.String).str.to_lowercase().str.contains('timstof'))
qrows = np.sort(q['row_id'].to_numpy()); peaks = {}; off = 0
for b in pq.ParquetFile(TR).iter_batches(batch_size=65536, columns=['ms2_mzs', 'ms2_normalized_intensities']):
    lo, hi = int(np.searchsorted(qrows, off)), int(np.searchsorted(qrows, off+len(b)))
    if hi > lo:
        bb = b.take(qrows[lo:hi]-off)
        for t, (m_, v_) in enumerate(zip(bb.column(0).to_pylist(), bb.column(1).to_pylist())): peaks[int(qrows[lo+t])] = (m_ or [], v_ or [])
    off += len(b)
H = np.concatenate([[0.0], np.cumsum(1.0/np.arange(1, 26))])
def rr(score, tpos):
    ts = score[tpos]; better = int((score > ts).sum()); ties = int((score == ts).sum())
    return float(np.mean([1/r if r <= 25 else 0 for r in range(better+1, better+ties+1)]))
def direct(raw, mask):
    sc = np.where(mask, raw, 0.); idx = np.argpartition(sc, -256)[-256:]; idx = idx[np.argsort(-sc[idx], kind='stable')]; d = {}; first = None
    for j in idx:
        if sc[j] <= 0: break
        k = lib_mkey[j]
        if k not in d: d[k] = float(sc[j]); first = first or k
    return d, first

plain2m = dict(zip(rest['inchikey14'].to_list(), lib_mkey.tolist()))   # train inchikey14 -> production metric key
_ck = {}
def cand_key(s, tform, tk):
    # library identities are found via their train inchikey14 (fast); same-formula candidates also get the full metric
    # key so the truth (and its tautomer/stereo duplicates) is merged exactly
    if s not in _ck:
        m = Chem.MolFromSmiles(s) if s else None
        _ck[s] = (Chem.MolToInchiKey(m)[:14], rdMolDescriptors.CalcMolFormula(m)) if m is not None else (None, None)
    pk, form = _ck[s]
    if pk is None: return None
    if form == tform and _ident(s)[0] == tk: return tk
    return plain2m.get(pk) or 'p:'+pk

recs = []
for ui, (k, g) in enumerate(q.group_by('inchikey14', maintain_order=True)):
    sp = g.head(8).to_dicts(); smi = sp[0]['normalized_smiles']; tk = _ident(smi)[0]; tm = Chem.MolFromSmiles(smi) if smi else None
    masses = [x for x in (NC.neutral_mass(r['precursor_mz'], r['adduct']) for r in sp) if np.isfinite(x)]
    if tk is None or tm is None or not masses: recs.append({'key': k[0], 'status': 'no_key_or_mass'}); continue
    mass = float(np.median(masses)); tol = max(.003, mass*30e-6); tform = rdMolDescriptors.CalcMolFormula(tm)
    i0, i1 = int(np.searchsorted(CM, mass-tol)), int(np.searchsorted(CM, mass+tol, side='right'))
    ckeys, seen = [], set()
    for s in CS[i0:i1]:
        ck = cand_key(s, tform, tk)
        if ck and ck not in seen: seen.add(ck); ckeys.append(ck)
    if tk not in seen: ckeys.append(tk)
    tpos = ckeys.index(tk); Q = NC.spectral_matrix((peaks[r['row_id']][0], peaks[r['row_id']][1], r['precursor_mz']) for r in sp)
    raws = [(Q[i] @ LT).toarray().ravel() for i in range(len(sp))]
    out = {'key': k[0], 'status': 'scored', 'n': len(ckeys), 'n_spec': len(sp), 'truth_rows_all': int((lib_mkey == tk).sum()), 'truth_rows_cap3': int(((lib_mkey == tk) & in_cap).sum())}
    for arm, base in (('cap3', in_cap), ('all', np.ones(len(lib_rows), bool))):
        lib = np.zeros(len(ckeys)); dmx = np.zeros(len(ckeys)); top1 = 0
        for raw, r in zip(raws, sp):
            d, first = direct(raw, base & (lib_pol == str(r['ionization_mode']).lower()))
            v = np.asarray([d.get(c, 0.) for c in ckeys]); lib += v; dmx = np.maximum(dmx, v); top1 += first == tk
        lib /= len(sp)
        out[f'{arm}_mrr_library'] = rr(lib, tpos); out[f'{arm}_mrr_dmax'] = rr(dmx, tpos); out[f'{arm}_top1'] = top1/len(sp); out[f'{arm}_truth_dmax'] = float(dmx[tpos])
    out['random'] = H[min(len(ckeys), 25)]/len(ckeys); recs.append(out)
    if ui % 25 == 0: log(stage='progress', done=ui+1)
pl.DataFrame(recs, infer_schema_length=None).write_parquet(W/'c10_records.parquet')
R = [r for r in recs if r['status'] == 'scored']; rng = np.random.default_rng(20261205); rep = {'n_scored': len(R), 'n_units': len(recs)}
for m in ('mrr_library', 'mrr_dmax', 'top1', 'truth_dmax'):
    a = np.asarray([r[f'all_{m}'] for r in R]); c = np.asarray([r[f'cap3_{m}'] for r in R]); d = a-c
    bt = d[rng.integers(0, len(d), (2000, len(d)))].mean(1) if len(d) else np.zeros(1)
    rep[m] = {'cap3': round(float(c.mean()), 4), 'all': round(float(a.mean()), 4), 'delta': round(float(d.mean()), 4), 'lo90': round(float(np.quantile(bt, .05)), 4), 'hi90': round(float(np.quantile(bt, .95)), 4)}
rep['random'] = round(float(np.mean([r['random'] for r in R])), 4) if R else None
rep['truth_rows_median'] = {'all': float(np.median([r['truth_rows_all'] for r in R])), 'cap3': float(np.median([r['truth_rows_cap3'] for r in R]))}
(W/'c10_report.json').write_text(json.dumps(rep, indent=1)); log(stage='done', **rep)
