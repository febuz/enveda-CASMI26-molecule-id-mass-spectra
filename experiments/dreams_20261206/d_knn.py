"""DreaMS channel D on the r3 panels and the FRESHDEV T9 panels (Claude, 6 December 2026).

Pre-registration: PREREG_P1_P3.md, addendum "channel D (DreaMS kNN)" (16:36 UTC): the s_knn.py computation unchanged
except for the embeddings (DreaMS rev c81a6276, 1024-d unit vectors, dreams_embed.py; domain [M+H]+, precursor <= 1000;
rows outside it are missing). This file is s_knn.py with only the embedding source and the output names changed.
The s_knn.py docstring follows.

* UltraMS-Search row embeddings (ums_search_embed.py; 512-d unit vectors, fp16, row-aligned with train.parquet 9423f90e).
* Per usable query spectrum: the k = 256 nearest library spectra by cosine s, weights softmax(s / 0.02), and
  S_row(c) = sum_j w_j * Tanimoto(fp(c), fp(mol_j)), with fp = RDKit Morgan r2, 2,048 bits, chirality off.
* Per query: rows averaged with weights log1p(n_peaks), as U.
* Library = the panel harness's own rule (harness_t9 + harness_t9_r3 / harness_t9_fresh, novel-hide truth):
  * train.parquet minus every spectrum of (identity, query library) for all manifest identities of the set;
  * then up to 3 rows per (inchikey14, ionization mode) ordered by priority, |CE - 30|, row id.
  * view_lib 'class1': that library as is. view_lib 'class2_3': every row with inchikey14 = the query's key also hidden.
* Label-free except the view construction, which uses the query's identity exactly as the harness does.
Output follows the scores_long contract plus a view_lib column. The matrix builder takes 'class1' for class1 views and
'class2_3' for class2/class3 views. score is null when the query has no usable Search vector.
Usage: CUDA_VISIBLE_DEVICES=g python3 d_knn.py OUTDIR [EMB_DIR]
"""
import glob, hashlib, json, os, sys, time
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import polars as pl
import pyarrow.parquet as pq
import torch

T0 = time.monotonic()
OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
EMB = Path(sys.argv[2] if len(sys.argv) > 2 else '/media/knight2/claude-data/knight1/dreams_20261206/emb')
TRAIN = '/home/knight2/casmi26/data/train.parquet'
K, TEMP, NBITS, SPARE = 256, 0.02, 2048, 8
CKPT_SHA = None   # DreaMS TorchScript sha256, read from DONED_0_2539608.json below
R3P, S1V7 = '/mnt/pmem1/casmi26/runs/r3/panels', '/mnt/pmem1/casmi26/runs/s1v7/panels'
SETS = {'r3': ('/mnt/pmem1/casmi26/runs/r3/r3_manifest.parquet', None, f'{R3P}/p*/groups_train*.parquet', f'{R3P}/p*/panels/*.parquet'),
        'FRESHDEV': ('/mnt/pmem1/casmi26/submit_repo/reports/fresh_np_manifest/fresh_np_manifest.parquet', 'DEV',
                     f'{S1V7}/panels_FRESHDEV_p*/groups_eval*.parquet', f'{S1V7}/panels_FRESHDEV_p*/panels/*.parquet')}
DEV = torch.device('cuda' if torch.cuda.is_available() else 'cpu')   # CPU only for the functional smoke (AGENTS.md)
torch.backends.cuda.matmul.allow_tf32 = False


def sha(p):
    with open(p, 'rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def log(**k):
    print(json.dumps({'t': round(time.monotonic() - T0), **k}), flush=True)


def fps(smiles):
    """Packed Morgan r2 2,048-bit fingerprints; an unparsable SMILES gets an all-zero row and ok False."""
    from rdkit import Chem, RDLogger
    from rdkit.Chem import rdFingerprintGenerator as G
    RDLogger.DisableLog('rdApp.*'); gen = G.GetMorganGenerator(radius=2, fpSize=NBITS, includeChirality=False)
    out = np.zeros((len(smiles), NBITS // 8), np.uint8); ok = np.zeros(len(smiles), bool)
    for i, s in enumerate(smiles):
        m = Chem.MolFromSmiles(s) if s else None
        if m is not None:
            out[i] = np.packbits(gen.GetFingerprintAsNumPy(m).astype(bool)); ok[i] = True
    return out, ok


def fps_parallel(smiles):
    with Pool(48) as p:
        res = p.map(fps, [smiles[i:i + 5000] for i in range(0, len(smiles), 5000)])
    return np.concatenate([r[0] for r in res]), np.concatenate([r[1] for r in res])


def unpack(a):   # packed uint8 [n, 256] (numpy) -> float16 0/1 [n, 2048] on the GPU
    t = torch.from_numpy(a).to(DEV)
    bits = (t.unsqueeze(-1) >> torch.arange(7, -1, -1, device=DEV, dtype=torch.uint8)) & 1
    return bits.reshape(len(a), NBITS).half()


# ---------- Search embeddings (both halves complete) ----------
SMOKE = int(os.environ.get('SKNN_SMOKE', '0'))   # smoke only: frozen UltraMS v1 table as a stand-in, first SMOKE queries per set
if SMOKE:
    EMB = Path('/media/knight2/claude-data/knight1/casmi26_ultrams/emb'); spans = [(0, 1480000), (1480000, 2539608)]; PE, PO = 'E', 'OK'
else:
    parts = sorted(glob.glob(str(EMB / 'DONED_*.json')))
    spans = sorted(tuple(map(int, Path(p).stem.split('_')[1:])) for p in parts); PE, PO = 'ED', 'OKD'
    assert spans == [(0, 2539608)], spans
    CKPT_SHA = json.loads(Path(parts[0]).read_text())['ckpt_sha256']
ES = np.concatenate([np.load(EMB / f'{PE}_{a}_{b}.npy', mmap_mode='r') for a, b in spans])
OKS = np.concatenate([np.load(EMB / f'{PO}_{a}_{b}.npy') for a, b in spans])
assert len(ES) == len(OKS) == pq.ParquetFile(TRAIN).metadata.num_rows == 2539608
log(stage='embeddings', rows=len(ES), ok=int(OKS.sum()))

# ---------- train metadata (harness columns) ----------
cols = ['ingest_lib', 'normalized_smiles', 'inchikey14', 'ionization_mode', 'collision_energy_ev']
meta = pl.read_parquet(TRAIN, columns=cols).with_row_index('row_id').with_columns(
    pl.col('ionization_mode').cast(pl.String).str.to_lowercase(), pl.col('row_id').cast(pl.Int64))
if isinstance(meta.schema['collision_energy_ev'], (pl.List, pl.Array)):
    meta = meta.with_columns(pl.col('collision_energy_ev').list.mean())
pri = (pl.when(pl.col('ingest_lib') == 'enveda-np-examples').then(0).when(pl.col('ingest_lib') == 'enveda-180').then(1)
       .when(pl.col('ingest_lib') == 'pluskal_ms2').then(2).otherwise(3))
dist = (pl.col('collision_energy_ev').cast(pl.Float64, strict=False).fill_null(30.) - 30).abs()


def library(manifest, cohort):
    m = pl.read_parquet(manifest)
    if cohort:
        m = m.filter(pl.col('cohort') == cohort)
    ex = m.select(pl.col('key').alias('inchikey14'), pl.col('query_lib').alias('ingest_lib')).with_columns(pl.lit(True).alias('_ex'))
    base = meta.join(ex, on=['inchikey14', 'ingest_lib'], how='left').filter(pl.col('_ex').is_null()).drop('_ex')
    base = base.with_columns(pri.alias('priority'), dist.alias('distance')).sort(['priority', 'distance', 'row_id'])
    multi = base.group_by(['inchikey14', 'ionization_mode'], maintain_order=True).head(3).sort('row_id')
    return multi.filter(pl.Series(OKS[multi['row_id'].to_numpy()])), multi.height


res_meta = {'what': 'DreaMS channel D (kNN + Tanimoto transfer) on r3 + FRESHDEV T9 panels', 'k': K, 'temperature': TEMP, 'fp': 'morgan_r2_2048_nochiral',
            'dreams_ckpt_sha256': CKPT_SHA, 'dreams_revision': 'c81a62766b10dd1d39fcda3edec5ef88623e5f6b', 'script_sha256': sha(__file__), 'sets': {}}
for name, (manifest, cohort, gglob, pglob) in SETS.items():
    lib, lib_all = library(manifest, cohort)
    lib_rows = lib['row_id'].to_numpy(); lib_key = lib['inchikey14'].to_numpy()
    ukey, inv = np.unique(lib_key, return_inverse=True)
    first = {k: s for k, s in zip(lib_key.tolist(), lib['normalized_smiles'].to_list())}
    lfp, lok = fps_parallel([first[k] for k in ukey.tolist()])
    log(stage='library', set=name, rows_all=lib_all, rows_usable=len(lib_rows), identities=len(ukey), fp_ok=int(lok.sum()))
    # queries: mid -> (key, rows); weights log1p(n_peaks) over usable rows
    groups = {}
    for f in sorted(glob.glob(gglob)):
        for r in pl.read_parquet(f).to_dicts():
            groups[str(r['mid'])] = (r['key'], [int(x) for x in r['rows']])
    qrows_all = np.array(sorted({x for _, rs in groups.values() for x in rs}))
    assert not np.isin(qrows_all, lib_rows).any(), 'a query row is in the library'
    pk = pl.from_arrow(pq.read_table(TRAIN, columns=['ms2_mzs', 'ms2_normalized_intensities']).take(qrows_all))
    npk = {int(r): min(150, int(np.sum((np.asarray(m if m is not None else [], float) > 0) & np.isfinite(np.asarray(i if i is not None else [], float)))))
           for r, m, i in zip(qrows_all, pk['ms2_mzs'].to_list(), pk['ms2_normalized_intensities'].to_list())}
    del pk
    L = torch.from_numpy(np.asarray(ES[lib_rows], np.float32)).to(DEV)   # fp32 once (about 1.8 GB per million rows)
    LFP = unpack(lfp); LCNT = LFP.float().sum(1)
    cand = pl.scan_parquet(sorted(glob.glob(pglob))).select('mid', 'cand_key', 'cand_smiles').unique().sort('mid', 'cand_key', 'cand_smiles').collect()
    assert cand.select(pl.struct('mid', 'cand_key').n_unique()).item() == cand.height
    smis = sorted(set(cand['cand_smiles'].to_list())); cfp, cok = fps_parallel(smis); sidx = {s: i for i, s in enumerate(smis)}
    log(stage='candidates', set=name, rows=cand.height, unique_smiles=len(smis), fp_ok=int(cok.sum()))
    mids = cand['mid'].to_numpy(); ci = np.array([sidx[s] for s in cand['cand_smiles'].to_list()])
    S = {v: np.full(cand.height, np.nan) for v in ('class1', 'class2_3')}
    bounds = np.flatnonzero(np.r_[True, mids[1:] != mids[:-1], True]); nq = 0; nskip = 0
    with torch.inference_mode():
        for a, b in zip(bounds[:-1], bounds[1:]):
            q = mids[a]
            if q not in groups or (SMOKE and nq >= SMOKE):
                continue
            key, rs = groups[q]; rs = [r for r in rs if OKS[r]]
            if not rs:
                nskip += 1; continue
            Q = torch.from_numpy(np.asarray(ES[rs], np.float32)).to(DEV)
            sim, idx = (Q.float() @ L.T).topk(K + SPARE, dim=1)
            C = unpack(cfp[ci[a:b]]); CC = C.float().sum(1)
            rw = np.log1p(np.maximum([npk[r] for r in rs], 1)); rw = torch.tensor(rw / rw.sum(), device=DEV, dtype=torch.float32)
            hidden = torch.from_numpy(lib_key[idx.cpu().numpy()] == key).to(DEV)
            assert int(hidden.sum(1).max()) <= SPARE, 'more truth rows than the spare margin'
            for v in ('class1', 'class2_3'):
                if v == 'class1':
                    s_, i_ = sim[:, :K], idx[:, :K]
                else:   # drop truth rows, keep the next K in order
                    order = torch.argsort(hidden.int(), dim=1, stable=True)[:, :K]
                    s_, i_ = torch.gather(sim, 1, order), torch.gather(idx, 1, order)
                    assert not (lib_key[i_.cpu().numpy()] == key).any()
                w = torch.softmax(s_ / TEMP, dim=1)                                  # [rows, K]
                mol = torch.from_numpy(inv[i_.cpu().numpy()]).to(DEV)                # [rows, K] library identity index
                um, uinv = torch.unique(mol, return_inverse=True)
                inter = C @ LFP[um].T                                                # [cands, U]
                tan = inter.float() / (CC[:, None] + LCNT[um][None, :] - inter.float()).clamp_min(1.0)
                srow = torch.stack([tan[:, uinv[r]] @ w[r] for r in range(len(rs))], 1)   # [cands, rows]
                S[v][a:b] = (srow @ rw).double().cpu().numpy()
            nq += 1
    for v in S:
        np.save(OUT / f'd_score_rows_{name}_{v}.npy', S[v])   # raw scores first
    frames = []
    for v in S:
        sc = S[v]; av = np.isfinite(sc)
        frames.append(cand.with_columns(pl.lit(v).alias('view_lib'), pl.lit('dreams_knn_k256_t002').alias('model_id'), pl.lit(CKPT_SHA).alias('checkpoint_sha256'),
                                        pl.lit(sha(__file__)).alias('source_sha256'), pl.lit('d_knn').alias('score_name'),
                                        pl.Series('score', sc, dtype=pl.Float64).fill_nan(None), pl.Series('available', av)).with_columns(
            pl.when(pl.col('available')).then(pl.lit(None, dtype=pl.String)).otherwise(pl.lit('no usable DreaMS query vector ([M+H]+, precursor <= 1000)')).alias('missing_reason')))
    outp = OUT / f'scores_long_d_{name}.parquet'; pl.concat(frames).write_parquet(outp)
    res_meta['sets'][name] = {'library_rows_all': lib_all, 'library_rows_usable': int(len(lib_rows)), 'library_identities': int(len(ukey)),
                              'queries': len(groups), 'queries_scored': nq, 'queries_without_vector': nskip, 'candidate_rows': cand.height,
                              'available_rows': int(np.isfinite(S['class1']).sum()), 'output_sha256': sha(outp), 'manifest_sha256': sha(manifest)}
    log(stage='set_done', set=name, **{k: v for k, v in res_meta['sets'][name].items() if k != 'output_sha256'})
    del L, LFP
    torch.cuda.empty_cache()
res_meta['seconds'] = round(time.monotonic() - T0, 1); res_meta['pandas_imported'] = 'pandas' in sys.modules
(OUT / 'scores_long_d.json').write_text(json.dumps(res_meta, indent=1)); print(json.dumps(res_meta), flush=True)
