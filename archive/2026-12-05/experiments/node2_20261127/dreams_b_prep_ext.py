"""RESEARCH-ONLY (owner 28-11: kept separate until the owner's decision). b1x data = the DreaMS-B base arrays plus two public
external spectral sets (Claude). Writes only to /mnt/pmem0/casmi26/research_ext/dreams_b_data_x (never to the production data dir).
Filters:
  - GNPS-NIST14-MATCHES rows dropped;
  - identities in the 3,110 exclusions dropped;
  - identities in the fpval cohort h64(ik14+'fpval')%100<3 (dev_sel/blind) dropped;
  - unparsable SMILES dropped.
Kept external rows become split 2 (train). Base rows keep their indices, so the blind gate and the v7 arrays stay valid
(v7_* are symlinked). Polars/numpy only."""
from __future__ import annotations
import hashlib, json, os, re, sys, time
from multiprocessing import Pool
from pathlib import Path
import numpy as np
import polars as pl
assert 'pandas' not in sys.modules
sys.path.insert(0, str(Path(__file__).resolve().parent))
from dreams_b_bench import prep as dreams_prep
from dreams_b_prep import fp_chunk, family, ADDUCTS
B = Path('/mnt/pmem0/casmi26/runs/dreams_b/data'); R = Path('/mnt/pmem0/casmi26/research_ext'); OUT = R/'dreams_b_data_x'; OUT.mkdir(parents=True, exist_ok=True)
EXCL = Path('/home/knight2/casmi26/runs/fpnet_v7/out/fpnet_excluded_identities.json'); T0 = time.monotonic()


def h64(s):
    return int.from_bytes(hashlib.sha256(s.encode()).digest()[:8], 'big')


def ce_bin(s):
    s = (s or '').lower(); m = re.search(r'(\d+(?:\.\d+)?)', s)
    if not m or '%' in s or 'nce' in s:
        return 0
    v = float(m.group(1)); return 1 if v <= 25 else 2 if v <= 45 else 3


def spec_rows(job):
    return [dreams_prep(mz, it, p) for mz, it, p in job]


def main():
    excl = set(json.loads(EXCL.read_text())); ids = pl.read_parquet(B/'ids.parquet'); ik2iid = dict(zip(ids['inchikey14'].to_list(), ids['iid'].to_list()))
    mb = pl.read_parquet(R/'samartalwar__casmi-2026-spectral-library-massbankharmonized/spectra.parquet',
                         columns=['inchikey', 'smiles', 'precursor_mz', 'adduct', 'ion_mode', 'instrument_type', 'collision_energy', 'mzs', 'intensities'])
    mb = mb.with_columns(pl.col('inchikey').str.slice(0, 14).alias('ik14')).drop_nulls(['ik14', 'smiles', 'precursor_mz'])
    g = pl.read_parquet(R/'taeyangg4__casmi26-extlib-gnps-full/ext_meta.parquet').with_row_index('r')
    gmz = np.load(R/'taeyangg4__casmi26-extlib-gnps-full/ext_mz.npy', mmap_mode='r'); gin = np.load(R/'taeyangg4__casmi26-extlib-gnps-full/ext_in.npy', mmap_mode='r')
    g = g.filter(~pl.col('source_library').str.to_lowercase().str.contains('nist')).drop_nulls(['inchikey14', 'normalized_smiles', 'precursor_mz'])
    keep = lambda k: k not in excl and h64(k+'fpval') % 100 >= 3
    mb = mb.filter(pl.col('ik14').map_elements(keep, return_dtype=pl.Boolean)); g = g.filter(pl.col('inchikey14').map_elements(keep, return_dtype=pl.Boolean))
    recs = []   # (ik14, smiles, mz list, intensity list, prec, adduct, pol, fam, ceb, src)
    for row in mb.iter_rows(named=True):
        recs.append((row['ik14'], row['smiles'], row['mzs'], row['intensities'], row['precursor_mz'], row['adduct'], 1 if str(row['ion_mode']).lower().startswith('pos') else 0, family(row['instrument_type']), ce_bin(row['collision_energy']), 'massbank'))
    for row in g.iter_rows(named=True):
        r_ = row['r']; m_ = np.asarray(gmz[r_]); i_ = np.asarray(gin[r_])**2; ok = m_ > 0
        recs.append((row['inchikey14'], row['normalized_smiles'], m_[ok].tolist(), i_[ok].tolist(), row['precursor_mz'], row['adduct'], 1 if str(row['ionization_mode']).lower().startswith('pos') else 0, family(row['instrument_type']), 0, 'gnps'))
    new_ik = sorted({r[0] for r in recs if r[0] not in ik2iid}); smi_of = {}
    for r in recs:
        smi_of.setdefault(r[0], r[1])
    with Pool(48) as pool:
        fps = [x for part in pool.map(fp_chunk, [[smi_of[k] for k in new_ik[i:i+8000]] for i in range(0, len(new_ik), 8000)]) for x in part]
    good = {k: f for k, f in zip(new_ik, fps) if f is not None}; base_n = ids.height
    new_ids = pl.DataFrame({'iid': np.arange(base_n, base_n+len(good)), 'inchikey14': list(good), 'smiles': [smi_of[k] for k in good], 'formula': [None]*len(good), 'ok': [True]*len(good)},
                           schema={'iid': pl.UInt32, 'inchikey14': pl.String, 'smiles': pl.String, 'formula': pl.String, 'ok': pl.Boolean})
    for k, i in zip(good, range(base_n, base_n+len(good))):
        ik2iid[k] = i
    recs = [r for r in recs if r[0] in ik2iid]
    with Pool(48) as pool:
        S_ext = np.concatenate(pool.map(spec_rows, [[(r[2], r[3], r[4]) for r in recs[i:i+20000]] for i in range(0, len(recs), 20000)]))
    adm = {x: i for i, x in enumerate(ADDUCTS)}
    MT_ext = np.array([[ik2iid[r[0]], 2, r[7], r[6], adm.get(r[5], len(ADDUCTS)), r[8], int((s[:, 0] > 0).sum()), int(r[7] == 0)] for r, s in zip(recs, S_ext)], np.int32)
    S0 = np.load(B/'spec.npy', mmap_mode='r'); MT0 = np.load(B/'meta.npy'); FP0 = np.load(B/'fp_packed.npy')
    S = np.lib.format.open_memmap(OUT/'spec.npy', mode='w+', dtype=np.float32, shape=(len(S0)+len(S_ext), 61, 2)); S[:len(S0)] = S0; S[len(S0):] = S_ext; S.flush()
    np.save(OUT/'meta.npy', np.concatenate([MT0, MT_ext])); np.save(OUT/'fp_packed.npy', np.concatenate([FP0, np.stack(list(good.values())) if good else np.zeros((0, 512), np.uint8)]))
    pl.concat([ids.with_columns(pl.col('iid').cast(pl.UInt32)), new_ids], how='vertical_relaxed').write_parquet(OUT/'ids.parquet')
    for f in ('v7_M.npy', 'v7_V.npy', 'v7_P.npy', 'v7_X.npy'):
        if not (OUT/f).exists():
            os.symlink(B/f, OUT/f)
    src = [r[9] for r in recs]
    man = {'base_spectra': len(S0), 'ext_spectra': len(recs), 'ext_massbank': src.count('massbank'), 'ext_gnps': src.count('gnps'), 'new_identities': len(good),
           'filters': 'NIST14-MATCHES dropped; 3,110 exclusions dropped; fpval cohort (h64%100<3) dropped', 'research_only': True, 'seconds': round(time.monotonic()-T0)}
    (OUT/'prep_manifest.json').write_text(json.dumps(man, indent=1)); print(json.dumps(man))


if __name__ == '__main__':
    main()
