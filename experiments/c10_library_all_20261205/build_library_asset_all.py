"""C10 copy of experiments/final_notebook/build_library_asset.py with --cap (0 = all spectra); otherwise identical.
Block 5/6 production asset: multi library (<=3 spectra per identity x polarity, production priority rule)
from the FULL train set (no harness exclusions: at competition time every train identity is a legitimate
reference). Writes LT.npz (CSR, bins x refs), refs.parquet (normalized_smiles, ionization_mode, inchikey14,
ingest_lib, row_id), entropy.npz (m, v, off) and library_manifest.json with sha256 per file.
Identical construction to harness_v3 (same spectral_matrix / entropy_similarity.prepare).
"""
from pathlib import Path
import argparse, gc, hashlib, json, sys, time, importlib.util
assert importlib.util.find_spec('pandas') is None
import numpy as np
import polars as pl
import pyarrow.parquet as pq
from scipy import sparse
from numeric_contract import spectral_matrix
import entropy_similarity as es


def sha(p):
    with open(p, 'rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--train', type=Path, required=True); ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--cap', type=int, default=3)   # C10 (04-12): 0 = every train spectrum
    a = ap.parse_args(); a.out.mkdir(parents=True, exist_ok=True); t0 = time.monotonic()
    schema = pq.read_schema(a.train).names; has_ce = 'collision_energy_ev' in schema
    meta = pl.read_parquet(a.train, columns=['ingest_lib', 'normalized_smiles', 'inchikey14', 'ionization_mode']+(['collision_energy_ev'] if has_ce else [])).with_row_index('row_id')
    meta = meta.with_columns(pl.col('ionization_mode').cast(pl.String).str.to_lowercase(), pl.col('row_id').cast(pl.Int64))
    if has_ce and isinstance(meta.schema['collision_energy_ev'], (pl.List, pl.Array)):
        meta = meta.with_columns(pl.col('collision_energy_ev').list.mean())
    pri = (pl.when(pl.col('ingest_lib') == 'enveda-np-examples').then(0).when(pl.col('ingest_lib') == 'enveda-180').then(1)
           .when(pl.col('ingest_lib') == 'pluskal_ms2').then(2).otherwise(3))
    dist = (pl.col('collision_energy_ev').cast(pl.Float64, strict=False).fill_null(30.)-30).abs() if has_ce else pl.lit(0.)
    lib = (meta.with_columns(pri.alias('p'), dist.alias('d')).sort(['p', 'd', 'row_id'])
           .group_by(['inchikey14', 'ionization_mode'], maintain_order=True).head(a.cap if a.cap > 0 else 10**9).sort('row_id'))
    del meta; gc.collect(); rows = lib['row_id'].to_numpy()
    blocks, em, ev, eoff, off = [], [], [], [0], 0
    for batch in pq.ParquetFile(a.train).iter_batches(batch_size=8192, columns=['ms2_mzs', 'ms2_normalized_intensities', 'precursor_mz']):
        lo, hi = np.searchsorted(rows, off), np.searchsorted(rows, off+len(batch))
        if hi > lo:
            b = batch.take(rows[lo:hi]-off); M, V, P = b.column(0).to_pylist(), b.column(1).to_pylist(), b.column(2).to_pylist()
            blocks.append(spectral_matrix(zip(M, V, P)))
            for m_, v_, p_ in zip(M, V, P):
                pm, pv = es.prepare(m_ or [], v_ or [], p_); em.append(pm); ev.append(pv); eoff.append(eoff[-1]+len(pm))
        off += len(batch)
    LT = sparse.vstack(blocks, format='csr').T.tocsr(); del blocks; gc.collect()
    assert LT.shape[1] == lib.height
    sparse.save_npz(a.out/'LT.npz', LT, compressed=False)
    np.savez(a.out/'entropy.npz', m=np.concatenate(em), v=np.concatenate(ev), off=np.asarray(eoff, np.int64))
    lib.select('row_id', 'inchikey14', 'normalized_smiles', 'ionization_mode', 'ingest_lib').write_parquet(a.out/'refs.parquet')
    files = {p.name: {'sha256': sha(p), 'bytes': p.stat().st_size} for p in sorted(a.out.glob('*')) if p.suffix in ('.npz', '.parquet')}
    man = {'rows': lib.height, 'nnz': int(LT.nnz), 'bins': LT.shape[0], 'rule': ('production priority, <=%d per (inchikey14, polarity)' % a.cap) if a.cap > 0 else 'C10: every train spectrum (production priority order)',
           'excluded_identities': 0, 'files': files, 'seconds': time.monotonic()-t0, 'pandas_imported': 'pandas' in sys.modules}
    (a.out/'library_manifest.json').write_text(json.dumps(man, indent=2)); print(json.dumps(man), flush=True)


if __name__ == '__main__':
    main()
