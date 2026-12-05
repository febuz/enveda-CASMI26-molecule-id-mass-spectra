"""Review V39g (Claude, 03-12): are external (extclean) spectra of holdout identities near-copies of competition-train spectra of the same identity?
Uses the driver's own peak prep and matched-peak cosine (tol 0.01, top 128, sqrt weights)."""
import json, numpy as np, polars as pl
E = pl.read_parquet('/mnt/pmem1/casmi26/runs/ideas/rev_v39g/extclean_spectra.parquet', columns=['source', 'inchikey14', 'ion_mode', 'precursor_mz', 'mz', 'intensity', 'in_holdout', 'n_peaks']).filter(pl.col('in_holdout') & (pl.col('n_peaks') >= 4) & pl.col('precursor_mz').is_not_null())
keys = set(E['inchikey14'].to_list())
T = pl.read_parquet('/home/knight2/casmi26/data/train.parquet', columns=['ingest_lib', 'inchikey14', 'ionization_mode', 'precursor_mz', 'ms2_mzs', 'ms2_normalized_intensities']).filter(pl.col('inchikey14').is_in(list(keys)) & pl.col('precursor_mz').is_not_null())
def prep(mz, it, prec, top=128):
    mz = np.asarray(mz if mz is not None else [], np.float64); it = np.asarray(it if it is not None else [], np.float64)
    ok = np.isfinite(mz) & np.isfinite(it) & (it > 0) & (mz > 0) & (mz < float(prec) - 0.5); mz, it = mz[ok], it[ok]
    if mz.size > top:
        k = np.argsort(-it)[:top]; mz, it = mz[k], it[k]
    if not mz.size: return mz, it
    w = np.sqrt(it/it.max()); w = w/(np.linalg.norm(w)+1e-12); o = np.argsort(mz); return mz[o], w[o]
def mcos(qm, qw, em, ew, tol=0.01):
    if not qm.size or not em.size: return 0.0, 0
    ii, jj = np.nonzero(np.abs(qm[:, None]-em[None, :]) <= tol)
    if not ii.size: return 0.0, 0
    p = qw[ii]*ew[jj]; ui, uj, s, n = set(), set(), 0.0, 0
    for k in np.argsort(-p):
        i, j = int(ii[k]), int(jj[k])
        if i in ui or j in uj: continue
        ui.add(i); uj.add(j); s += float(p[k]); n += 1
    return s, n
tr = {}
for r in T.iter_rows(named=True):
    tr.setdefault((r['inchikey14'], str(r['ionization_mode']).lower()[:3]), []).append((r['ingest_lib'], *prep(r['ms2_mzs'], r['ms2_normalized_intensities'], r['precursor_mz'])))
res = []
for r in E.iter_rows(named=True):
    em, ew = prep(r['mz'], r['intensity'], r['precursor_mz']); best = (0.0, None)
    for lib, tm, tw in tr.get((r['inchikey14'], str(r['ion_mode']).lower()[:3]), []):
        c, n = mcos(tm, tw, em, ew)
        if n >= 4 and c > best[0]: best = (c, lib)
    res.append((r['source'], best[0], best[1]))
R = pl.DataFrame(res, schema=['ext_source', 'best_cos', 'train_lib'], orient='row')
out = {'ext_holdout_rows': E.height, 'holdout_keys': len(keys), 'train_rows_same_keys': T.height,
       'train_libs_same_keys': dict(T['ingest_lib'].value_counts().iter_rows()),
       'share_cos_ge_0.99': round(float((R['best_cos'] >= 0.99).mean()), 4), 'share_cos_ge_0.95': round(float((R['best_cos'] >= 0.95).mean()), 4), 'share_cos_ge_0.80': round(float((R['best_cos'] >= 0.80).mean()), 4),
       'by_ext_source_ge_0.99': {s: round(float((R.filter(pl.col('ext_source') == s)['best_cos'] >= 0.99).mean()), 4) for s in R['ext_source'].unique().to_list()},
       'train_lib_of_ge_0.99': dict(R.filter(pl.col('best_cos') >= 0.99)['train_lib'].value_counts().iter_rows())}
print(json.dumps(out, indent=1))
json.dump(out, open('/mnt/pmem1/casmi26/runs/ideas/rev_v39g/selfmatch_report.json', 'w'), indent=1)
