"""Search channel S on the test candidates, for the E1S arm on Kaggle (Claude, 6 December 2026).

Same scoring as s_knn.py (PREREG_P1_P3.md, addendum "Search channel S"), with the test library (make_search_library.py):
* query: UltraMS-Search embedding of every usable test spectrum (the package's preprocessing, as ums_load.embed; stored
  as fp16 like the library, then fp32);
* the k = 256 nearest library rows by cosine, weights softmax(s / 0.02);
  S_row(c) = sum_j w_j * Tanimoto(fp(c), fp(mol_j)), fp = RDKit Morgan r2, 2,048 bits, chirality off;
* per molecule: rows averaged with weights log1p(n_peaks) (n_peaks capped at 150), as U. No usable spectrum: no row
  (the arm step leaves the block null, never 0).
Replication checks (they fail loudly):
1. the library row selection is recomputed from the competition train.parquet and must equal lib_rows.npy;
2. a seeded sample of 1,024 library rows is re-embedded here; median cosine to the uploaded vectors must be >= 0.999.
Usage: python3 s_test.py --test T --train TRAIN --dump D --library L --ckpt C --ultrams UNSUP_FETCH_DIR --ums-channel U --out OUT.parquet
"""
import argparse, hashlib, importlib.util, json, os, sys, time
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import polars as pl

NCPU = len(os.sched_getaffinity(0)) if hasattr(os, 'sched_getaffinity') else max(1, os.cpu_count() or 1)   # usable CPUs (Kaggle: 4)

K, TEMP, NBITS = 256, 0.02, 2048
CKPT_SHA = 'b5975a2431a0a29e01930de8cf9250aa50876ee1bc877ae9806c112cb91d0c5c'


def sha(p):
    with open(p, 'rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def select(train, exclude=None):
    """make_search_library.select: the s_knn.py library rule; exclude=(manifest, cohort) only for the node2 parity run."""
    cols = ['ingest_lib', 'normalized_smiles', 'inchikey14', 'ionization_mode', 'collision_energy_ev']
    meta = pl.read_parquet(train, columns=cols).with_row_index('row_id').with_columns(
        pl.col('ionization_mode').cast(pl.String).str.to_lowercase(), pl.col('row_id').cast(pl.Int64))
    if isinstance(meta.schema['collision_energy_ev'], (pl.List, pl.Array)):
        meta = meta.with_columns(pl.col('collision_energy_ev').list.mean())
    pri = (pl.when(pl.col('ingest_lib') == 'enveda-np-examples').then(0).when(pl.col('ingest_lib') == 'enveda-180').then(1)
           .when(pl.col('ingest_lib') == 'pluskal_ms2').then(2).otherwise(3))
    dist = (pl.col('collision_energy_ev').cast(pl.Float64, strict=False).fill_null(30.) - 30).abs()
    if exclude:   # s_knn.library(): drop every spectrum of (identity, query library) of the manifest identities
        m = pl.read_parquet(exclude[0]); m = m.filter(pl.col('cohort') == exclude[1]) if exclude[1] else m
        ex = m.select(pl.col('key').alias('inchikey14'), pl.col('query_lib').alias('ingest_lib')).with_columns(pl.lit(True).alias('_ex'))
        meta = meta.join(ex, on=['inchikey14', 'ingest_lib'], how='left').filter(pl.col('_ex').is_null()).drop('_ex')
    base = meta.with_columns(pri.alias('priority'), dist.alias('distance')).sort(['priority', 'distance', 'row_id'])
    return base.group_by(['inchikey14', 'ionization_mode'], maintain_order=True).head(3).sort('row_id')


def fps(smiles):
    from rdkit import Chem, RDLogger
    from rdkit.Chem import rdFingerprintGenerator as G
    RDLogger.DisableLog('rdApp.*'); gen = G.GetMorganGenerator(radius=2, fpSize=NBITS, includeChirality=False)
    out = np.zeros((len(smiles), NBITS // 8), np.uint8)
    for i, s in enumerate(smiles):
        m = Chem.MolFromSmiles(s) if s else None
        if m is not None:
            out[i] = np.packbits(gen.GetFingerprintAsNumPy(m).astype(bool))
    return out


def fps_parallel(smiles):
    with Pool(NCPU) as p:
        res = p.map(fps, [smiles[i:i + 5000] for i in range(0, len(smiles), 5000)])
    return np.concatenate(res) if res else np.zeros((0, NBITS // 8), np.uint8)


def main(argv=None):
    ap = argparse.ArgumentParser()
    for k in ('test', 'train', 'dump', 'library', 'ckpt', 'ultrams', 'ums-channel', 'out'):
        ap.add_argument('--' + k, required=True)
    ap.add_argument('--parity-exclude', help='node2 parity only: MANIFEST:COHORT, library with the s_knn exclusions, full ES from --parity-es')
    ap.add_argument('--parity-es')
    a = ap.parse_args(argv); t0 = time.monotonic(); log = lambda **k: print(json.dumps({'t': round(time.monotonic() - t0), **k}), flush=True)
    lib_dir = Path(a.library); rec = json.loads((lib_dir / 'receipt.json').read_text())
    for f in ('lib_rows.npy', 'lib_es.npy'):
        assert sha(lib_dir / f) == rec['files_sha256'][f], f'library hash mismatch: {f}'
    spec = importlib.util.spec_from_file_location('ums_channel', a.ums_channel); UC = importlib.util.module_from_spec(spec); spec.loader.exec_module(UC)
    import torch
    torch.backends.cuda.matmul.allow_tf32 = False
    dev = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    # model: the UltraMS package from the unsup-fetch wheel (hash-checked in UC.load_ultrams' way), Search weights
    ck = Path(a.ckpt) / 'model.pt'; assert sha(ck) == CKPT_SHA, 'Search checkpoint hash mismatch'
    wheel = next(Path(a.ultrams).glob('ultrams-*.whl')); assert sha(wheel) == UC.WHEEL_SHA, 'UltraMS wheel hash mismatch'
    sys.path.insert(0, str(wheel))   # pure-Python wheel via zipimport, as ums_channel.load_ultrams
    sys.modules.setdefault('pandas', None)   # as ums_channel: block sklearn's optional pandas import
    payload = torch.load(ck, map_location='cpu', weights_only=True); orig = torch.load
    from ultrams.inference import UltraMS
    try:
        torch.load = lambda *x, **k: payload
        m = UltraMS.from_checkpoint(str(ck), device=str(dev))
    finally:
        torch.load = orig
    m = m.eval(); col = m.batch_converter()

    def embed(spectra):
        E = np.zeros((len(spectra), m.embedding_dim), np.float32)
        with torch.inference_mode():
            for s in range(0, len(spectra), 256):
                b = col([{'mz': x[0], 'intensity': x[1], 'precursor_mz': float(x[2])} for x in spectra[s:s + 256]])
                E[s:s + 256] = m(b['peaks'].to(dev), b['attention_mask'].to(dev), b['precursor_mz'].to(dev)).float().cpu().numpy()
        return np.nan_to_num(E).astype(np.float16).astype(np.float32)   # stored precision, as the library

    if a.parity_exclude:   # node2 parity run: the FRESHDEV-exclusion library of s_knn.py, vectors from the full node2 table
        man, coh = a.parity_exclude.split(':'); E_dir = Path(a.parity_es)
        spans = [(0, 1270000), (1270000, 2539608)]
        ESf = np.concatenate([np.load(E_dir / f'ES_{x}_{y}.npy', mmap_mode='r') for x, y in spans]); OKf = np.concatenate([np.load(E_dir / f'OKS_{x}_{y}.npy') for x, y in spans])
        multi = select(a.train, (man, coh or None)); lib = multi.filter(pl.Series(OKf[multi['row_id'].to_numpy()]))
        lib_rows = lib['row_id'].to_numpy(); LES = ESf[lib_rows]; repl = None
        log(stage='parity_library', rows=len(lib_rows))
    else:
        # 1. library selection replication
        lib_rows = np.load(lib_dir / 'lib_rows.npy'); multi = select(a.train)
        sub = pl.scan_parquet(a.train).select('ms2_mzs', 'ms2_normalized_intensities', 'precursor_mz').with_row_index('row_id').filter(
            pl.col('row_id').is_in(multi['row_id'].cast(pl.UInt32).to_list())).collect().with_columns(pl.col('row_id').cast(pl.Int64)).sort('row_id')
        okm = np.array([int((UC.clean(mz, it)[0] > 0).sum()) >= 3 and p is not None and np.isfinite(p) and p > 0
                        for mz, it, p in zip(sub['ms2_mzs'].to_list(), sub['ms2_normalized_intensities'].to_list(), sub['precursor_mz'].to_list())])
        rows_here = sub['row_id'].to_numpy()[okm].astype(np.int64)
        assert np.array_equal(rows_here, lib_rows), f'library selection differs: {len(rows_here)} vs {len(lib_rows)}'
        lib = multi.filter(pl.col('row_id').is_in(lib_rows.tolist())).sort('row_id')
        assert np.array_equal(lib['row_id'].to_numpy(), lib_rows)
        log(stage='library_selection_replicated', rows=len(lib_rows))
        # 2. vector replication on a seeded sample
        LES = np.load(lib_dir / 'lib_es.npy', mmap_mode='r')
        samp = np.sort(np.random.default_rng(20261206).choice(len(lib_rows), 1024, replace=False))
        srows = sub.filter(pl.col('row_id').is_in(lib_rows[samp].tolist())).sort('row_id')
        Es = embed([(*UC.clean(mz, it), p) for mz, it, p in zip(srows['ms2_mzs'].to_list(), srows['ms2_normalized_intensities'].to_list(), srows['precursor_mz'].to_list())])
        Lu = np.asarray(LES[samp], np.float32)
        cos = (Es * Lu).sum(1) / (np.linalg.norm(Es, axis=1) * np.linalg.norm(Lu, axis=1) + 1e-12)
        repl = {'n': len(samp), 'median_cos': float(np.median(cos)), 'min_cos': float(cos.min()), 'p01_cos': float(np.quantile(cos, .01))}
        log(stage='vector_replication', **repl)
        assert repl['median_cos'] >= 0.999, f'library vectors not replicated: {repl}'
        del sub, srows
    # library identities and fingerprints (s_knn.py: the last SMILES per key in row order)
    lib_key = lib['inchikey14'].to_numpy(); ukey, inv = np.unique(lib_key, return_inverse=True)
    first = {k: s for k, s in zip(lib_key.tolist(), lib['normalized_smiles'].to_list())}
    lfp = fps_parallel([first[k] for k in ukey.tolist()])
    fdt = torch.float16 if dev.type == 'cuda' else torch.float32   # 0/1 bits and counts <= 2,048 are exact in both; fp16 matmul is slow on CPU
    unpack = lambda x: ((torch.from_numpy(x).to(dev).unsqueeze(-1) >> torch.arange(7, -1, -1, device=dev, dtype=torch.uint8)) & 1).reshape(len(x), NBITS).to(fdt)
    L = torch.from_numpy(np.asarray(LES, np.float32)).to(dev); LFP = unpack(lfp); LCNT = LFP.float().sum(1)
    log(stage='library', identities=len(ukey))
    # queries
    mids, spectra, _, npk, ok = UC.read_test(a.test, [])
    by_mol = {}
    for j, mid in enumerate(mids):
        if ok[j]:
            by_mol.setdefault(mid, []).append(j)
    idx = np.flatnonzero(ok); Q = np.zeros((len(spectra), m.embedding_dim), np.float32)
    if len(idx):
        Q[idx] = embed([spectra[i] for i in idx])
    d = pl.read_parquet(a.dump, columns=['molecule_id', 'cand_smiles']).unique(maintain_order=True)
    smis = sorted(set(d['cand_smiles'].to_list())); cfp = fps_parallel(smis); sidx = {s: i for i, s in enumerate(smis)}
    log(stage='candidates', rows=d.height, unique_smiles=len(smis), molecules=d['molecule_id'].n_unique())
    om, os_, ov = [], [], []
    with torch.inference_mode():
        for (mid,), g in d.group_by(['molecule_id'], maintain_order=True):
            js = by_mol.get(mid)
            if not js:
                continue
            cs = g['cand_smiles'].to_list(); C = unpack(cfp[[sidx[s] for s in cs]]); CC = C.float().sum(1)
            sim, ii = (torch.from_numpy(Q[js]).to(dev) @ L.T).topk(K, dim=1)
            w = torch.softmax(sim / TEMP, dim=1)
            mol = torch.from_numpy(inv[ii.cpu().numpy()]).to(dev); um, uinv = torch.unique(mol, return_inverse=True)
            inter = C @ LFP[um].T
            tan = inter.float() / (CC[:, None] + LCNT[um][None, :] - inter.float()).clamp_min(1.0)
            srow = torch.stack([tan[:, uinv[r]] @ w[r] for r in range(len(js))], 1)
            rw = np.log1p(np.maximum(npk[js], 1.)); rw = torch.tensor(rw / rw.sum(), device=dev, dtype=torch.float32)
            sc = (srow @ rw).double().cpu().numpy()
            om += [mid] * len(cs); os_ += cs; ov += sc.tolist()
    out = pl.DataFrame({'molecule_id': om, 'cand_smiles': os_, 'score': ov}, schema={'molecule_id': pl.String, 'cand_smiles': pl.String, 'score': pl.Float64})
    out.write_parquet(a.out)
    # stage is not 'done': the guard parses the last "stage": "done" log line as the driver's (V39aa v1 dry run, 06-12)
    rep = {'stage': 's_test_done', 'rows': out.height, 'molecules_scored': len(set(om)), 'molecules': d['molecule_id'].n_unique(),
           'spectra': len(spectra), 'spectra_usable': int(ok.sum()), 'replication': repl, 'library_rows': int(len(lib_rows)),
           'script_sha256': sha(__file__), 'out_sha256': sha(a.out), 'pandas_imported': bool(sys.modules.get('pandas'))}
    log(**rep)
    (Path(a.out).with_suffix('.json')).write_text(json.dumps(rep, indent=1))


if __name__ == '__main__':
    main()
