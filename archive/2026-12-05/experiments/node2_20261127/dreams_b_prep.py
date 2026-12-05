"""DreaMS-B data prep (Claude, 28-11): Polars/PyArrow only, no pandas. Writes memmap-able arrays for DDP training.
Same fold-safe rules as v7/Pad57:
  - drop the 3,110 excluded identities;
  - 3-way identity split by h64(ik14+'fpval') % 100: 0 = dev_sel, {1,2} = blind, >= 3 = train
    (v7 trained on >= 3, so blind is unseen by both models).
Outputs (/mnt/pmem0/casmi26/runs/dreams_b/data):
  - spec.npy (N,61,2) float32: DreaMS input, precursor token first, top-60 peaks, relative intensity, no floor;
    the floor is applied at train time;
  - meta.npy (N,8) int32: iid, split, family (0 tims, 1 orbi, 2 qtof, 3 other), pol, adduct id, CE bin, n_tokens, timsTOF flag;
  - fp_packed.npy (n_id,512) uint8: Morgan r2/4096 per identity; ids.parquet (iid, inchikey14, smiles, formula, ok);
  - v7 inputs for the paired gate: v7_M.npy, v7_V.npy (N,64), v7_P.npy (N,), v7_X.npy (N,meta_dim), with the same
    peaks_of/META as FPNet.
Usage: python3 dreams_b_prep.py --workers 48"""
from __future__ import annotations
import argparse, hashlib, json, sys, time
from multiprocessing import Pool
from pathlib import Path
import numpy as np
import polars as pl
import pyarrow.parquet as pq
assert 'pandas' not in sys.modules
sys.path.insert(0, str(Path(__file__).resolve().parent))
from dreams_b_bench import prep as dreams_prep
TRAIN = Path('/home/knight2/casmi26/data/train.parquet'); V7 = Path('/home/knight2/casmi26/runs/fpnet_v7/out')
OUT = Path('/mnt/pmem0/casmi26/runs/dreams_b/data'); OUT.mkdir(parents=True, exist_ok=True); T0 = time.monotonic()
ADDUCTS = ['[M+H]+', '[M-H]-', '[M+Na]+', '[M+NH4]+', '[M+K]+', '[M+CH2O2-H]-', '[M+Cl]-', '[M+H-H2O]+']


def log(**k):
    print(json.dumps({'t': round(time.monotonic()-T0), **k}), flush=True)


def h64(s):
    return int.from_bytes(hashlib.sha256(s.encode()).digest()[:8], 'big')


def family(s):
    s = (s or '').lower()
    return 0 if 'tims' in s else 1 if any(x in s for x in ('orbitrap', 'qft', 'itft', 'ft')) else 2 if 'tof' in s else 3


def fp_chunk(smiles):
    from rdkit import Chem, RDLogger
    from rdkit.Chem import rdFingerprintGenerator
    RDLogger.DisableLog('rdApp.*'); g = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=4096, includeChirality=False); out = []
    for s in smiles:
        m = Chem.MolFromSmiles(s) if s else None
        if m is None:
            out.append(None); continue
        b = np.zeros(4096, np.uint8); b[list(g.GetFingerprint(m).GetOnBits())] = 1; out.append(np.packbits(b))
    return out


def spec_chunk(job):
    import fpnet_train as FT
    rows, ad_v7 = job; S = np.zeros((len(rows), 61, 2), np.float32); M7 = np.zeros((len(rows), 64), np.float32); V7a = np.zeros_like(M7); NT = np.zeros(len(rows), np.int32)
    for i, (mz, it, p) in enumerate(rows):
        S[i] = dreams_prep(mz, it, p); NT[i] = int((S[i, :, 0] > 0).sum())
        pm, pv = FT.peaks_of(mz, it, p); M7[i, :len(pm)] = pm; V7a[i, :len(pv)] = pv
    return S, M7, V7a, NT


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--workers', type=int, default=48); a = ap.parse_args()
    excl = set(json.loads((V7/'fpnet_excluded_identities.json').read_text())); cfg7 = json.loads((V7/'fpnet_config.json').read_text())
    schema = pq.read_schema(TRAIN).names; has_ce = 'collision_energy_ev' in schema
    cols = ['inchikey14', 'normalized_smiles', 'molecular_formula', 'instrument_type', 'ionization_mode', 'adduct', 'precursor_mz'] + (['collision_energy_ev'] if has_ce else [])
    meta = pl.read_parquet(TRAIN, columns=cols).with_row_index('row_id')
    if has_ce and isinstance(meta.schema['collision_energy_ev'], (pl.List, pl.Array)):
        meta = meta.with_columns(pl.col('collision_energy_ev').list.mean())
    meta = meta.filter(~pl.col('inchikey14').is_in(list(excl)) & pl.col('normalized_smiles').is_not_null())
    ids = meta.group_by('inchikey14', maintain_order=True).agg(pl.col('normalized_smiles').first().alias('smiles'), pl.col('molecular_formula').first().alias('formula'))
    ids = ids.with_row_index('iid')
    with Pool(a.workers) as pool:
        fps = [x for part in pool.map(fp_chunk, [ids['smiles'][i:i+8000].to_list() for i in range(0, ids.height, 8000)]) for x in part]
    ok = np.array([f is not None for f in fps]); FP = np.stack([f if f is not None else np.zeros(512, np.uint8) for f in fps])
    ids = ids.with_columns(pl.Series('ok', ok)); ids.write_parquet(OUT/'ids.parquet'); np.save(OUT/'fp_packed.npy', FP); log(stage='fps', identities=ids.height, ok=int(ok.sum()))
    split = np.array([0 if h64(k+'fpval') % 100 == 0 else 1 if h64(k+'fpval') % 100 in (1, 2) else 2 for k in ids['inchikey14'].to_list()], np.int8)   # 0 dev_sel, 1 blind, 2 train
    meta = meta.join(ids.select('inchikey14', 'iid', 'ok'), on='inchikey14').filter(pl.col('ok')).sort('row_id')
    rows = meta['row_id'].to_numpy(); n = len(rows); log(stage='meta', spectra=n)
    spectra = []; off = 0; j = 0; want = np.asarray(rows)
    for b in pq.ParquetFile(TRAIN).iter_batches(batch_size=65536, columns=['ms2_mzs', 'ms2_normalized_intensities', 'precursor_mz']):
        lo, hi = np.searchsorted(want, off), np.searchsorted(want, off+len(b))
        if hi > lo:
            t = b.take(want[lo:hi]-off); spectra += list(zip(t.column(0).to_pylist(), t.column(1).to_pylist(), t.column(2).to_pylist()))
        off += len(b)
    assert len(spectra) == n
    S = np.lib.format.open_memmap(OUT/'spec.npy', mode='w+', dtype=np.float32, shape=(n, 61, 2)); M7 = np.lib.format.open_memmap(OUT/'v7_M.npy', mode='w+', dtype=np.float32, shape=(n, 64))
    V7a = np.lib.format.open_memmap(OUT/'v7_V.npy', mode='w+', dtype=np.float32, shape=(n, 64)); NT = np.zeros(n, np.int32); step = 20000; k = 0
    with Pool(a.workers) as pool:
        for s_, m_, v_, nt_ in pool.imap(spec_chunk, [(spectra[i:i+step], None) for i in range(0, n, step)]):
            S[k:k+len(nt_)] = s_; M7[k:k+len(nt_)] = m_; V7a[k:k+len(nt_)] = v_; NT[k:k+len(nt_)] = nt_; k += len(nt_)
    S.flush(); M7.flush(); V7a.flush(); log(stage='spectra', n=n)
    fam = np.array([family(x) for x in meta['instrument_type'].to_list()], np.int32)
    pol = (meta['ionization_mode'].cast(pl.String).str.to_lowercase() == 'positive').to_numpy().astype(np.int32)
    adm = {x: i for i, x in enumerate(ADDUCTS)}; ad = np.array([adm.get(x, len(ADDUCTS)) for x in meta['adduct'].to_list()], np.int32)
    ce = meta['collision_energy_ev'].cast(pl.Float64, strict=False).to_numpy() if has_ce else np.full(n, np.nan)
    ceb = np.where(np.isnan(ce), 0, np.where(ce <= 25, 1, np.where(ce <= 45, 2, 3))).astype(np.int32)
    iid = meta['iid'].to_numpy().astype(np.int32)
    MT = np.stack([iid, split[iid].astype(np.int32), fam, pol, ad, ceb, NT, (fam == 0).astype(np.int32)], 1); np.save(OUT/'meta.npy', MT)
    P = meta['precursor_mz'].to_numpy().astype(np.float32); np.save(OUT/'v7_P.npy', P)
    ad7 = {x: i for i, x in enumerate(cfg7['adducts'])}; X7 = np.zeros((n, cfg7['meta_dim']), np.float32)
    X7[:, 0] = P/1000.; X7[:, 1] = np.where(pol == 1, 1., -1.); X7[:, 2] = np.nan_to_num(ce/100.); X7[:, 3] = np.isnan(ce)
    X7[np.arange(n), 4+np.array([ad7.get(x, len(cfg7['adducts'])) for x in meta['adduct'].to_list()])] = 1.; np.save(OUT/'v7_X.npy', X7)
    rep = {'spectra': n, 'identities': ids.height, 'split_spectra': {s: int((MT[:, 1] == i).sum()) for i, s in enumerate(['dev_sel', 'blind', 'train'])},
           'family_spectra': {f: int((fam == i).sum()) for i, f in enumerate(['timsTOF', 'Orbitrap', 'QTOF', 'other'])}, 'tokens_median': float(np.median(NT)), 'seconds': round(time.monotonic()-T0)}
    (OUT/'prep_manifest.json').write_text(json.dumps(rep, indent=1)); log(stage='done', **rep)


if __name__ == '__main__':
    main()
