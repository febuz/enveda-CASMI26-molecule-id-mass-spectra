"""D1 PubChem index + molecular feature cache (Claude, 28-11; docs/KAGGLE_OPSLAG_PLAN_2026-11-28.md).
Source: runs/L350F/pubchem_q/*.parquet (102.8M own-built PubChem rows: smiles_rd, mono_mass, pop prior), 39 shards of 50 Da.
Per row, one RDKit pass:
  D1 (pmem1, to be uploaded as a private Kaggle dataset): smiles_rd, mono_mass, pop, formula, r2_on (Morgan r2/4096 on-bits,
     uint16 list = Q350 lossless sparse), sorted by mass, zstd, row groups of 16,384 so a +-10 ppm window reads few row groups;
  molfeat cache (/dev/shm, RAM): r2 packed 4096, r3 packed 2048, MACCS packed 168, 12 descriptors (float16), row-aligned with D1.
     This is the exact mol vector of the Pad57/CAS9 workers (same generators, same descriptor scaling), input for D2/D3.
Usage: python3 build_pc_index.py --workers 56"""
from __future__ import annotations
import argparse, glob, hashlib, json, sys, time
from multiprocessing import Pool
from pathlib import Path
import numpy as np
import polars as pl
assert 'pandas' not in sys.modules
T0 = time.monotonic()


def log(**k):
    print(json.dumps({'t': round(time.monotonic() - T0), **k}), flush=True)


def feats(smis):
    from rdkit import Chem, RDLogger
    from rdkit.Chem import Descriptors, MACCSkeys, rdFingerprintGenerator, rdMolDescriptors
    RDLogger.DisableLog('rdApp.*')
    g2 = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=4096, includeChirality=False)
    g3 = rdFingerprintGenerator.GetMorganGenerator(radius=3, fpSize=2048, includeChirality=False)
    n = len(smis); on, form = [], []
    r2 = np.zeros((n, 512), np.uint8); r3 = np.zeros((n, 256), np.uint8); mc = np.zeros((n, 21), np.uint8)
    de = np.zeros((n, 12), np.float32); ok = np.zeros(n, bool)
    for i, s in enumerate(smis):
        m = Chem.MolFromSmiles(s) if s else None
        if m is None:
            on.append([]); form.append(None); continue
        b2 = np.zeros(4096, np.uint8); ob = list(g2.GetFingerprint(m).GetOnBits()); b2[ob] = 1; on.append(ob)
        b3 = np.zeros(2048, np.uint8); b3[list(g3.GetFingerprint(m).GetOnBits())] = 1
        bm = np.zeros(168, np.uint8)
        for bit in MACCSkeys.GenMACCSKeys(m).GetOnBits():
            if 0 <= bit < 167:
                bm[bit] = 1
        r2[i] = np.packbits(b2); r3[i] = np.packbits(b3); mc[i] = np.packbits(bm)
        try:
            form.append(rdMolDescriptors.CalcMolFormula(m))
            de[i] = [Descriptors.ExactMolWt(m) / 500.0, rdMolDescriptors.CalcTPSA(m) / 150.0, Descriptors.MolLogP(m) / 5.0,
                     rdMolDescriptors.CalcNumHBD(m) / 5.0, rdMolDescriptors.CalcNumHBA(m) / 10.0, rdMolDescriptors.CalcNumRotatableBonds(m) / 10.0,
                     rdMolDescriptors.CalcNumAromaticRings(m) / 4.0, rdMolDescriptors.CalcNumRings(m) / 5.0, rdMolDescriptors.CalcFractionCSP3(m),
                     m.GetNumHeavyAtoms() / 40.0, rdMolDescriptors.CalcLabuteASA(m) / 200.0, float(Chem.GetFormalCharge(m))]
            ok[i] = True
        except Exception:
            form.append(form[-1] if len(form) > i else None)
    de = np.clip(np.nan_to_num(de, nan=0., posinf=0., neginf=0.), -10., 10.).astype(np.float16)
    return on, form, r2, r3, mc, de, ok


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--src', default='/mnt/pmem1/casmi26/runs/L350F/pubchem_q')
    ap.add_argument('--out', type=Path, default=Path('/mnt/pmem1/casmi26/kaggle_ds/casmi26-pc-index'))
    ap.add_argument('--cache', type=Path, default=Path('/dev/shm/casmi26_molfeat')); ap.add_argument('--workers', type=int, default=56)
    ap.add_argument('--chunk', type=int, default=4000); a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True); a.cache.mkdir(parents=True, exist_ok=True); man = {'shards': {}, 'source': a.src}
    files = sorted(glob.glob(f'{a.src}/*.parquet'))
    with Pool(a.workers) as pool:
        for f in files:
            name = Path(f).stem.replace('pubchem_q', 'pc'); outp = a.out / f'{name}.parquet'
            if outp.exists() and (a.cache / f'{name}.done').exists():
                continue
            d = pl.read_parquet(f, columns=['smiles_rd', 'mono_mass', 'pop']).drop_nulls('smiles_rd').unique('smiles_rd', keep='first').sort('mono_mass')
            smi = d['smiles_rd'].to_list(); res = pool.map(feats, [smi[i:i + a.chunk] for i in range(0, len(smi), a.chunk)])
            on = [x for r in res for x in r[0]]; form = [x for r in res for x in r[1]]
            ok = np.concatenate([r[6] for r in res])
            d = d.with_columns(pl.Series('formula', form, dtype=pl.Utf8), pl.Series('r2_on', on, dtype=pl.List(pl.UInt16)), pl.Series('ok', ok))
            for k, idx in (('r2', 2), ('r3', 3), ('maccs', 4), ('desc', 5)):
                np.save(a.cache / f'{name}_{k}.npy', np.concatenate([r[idx] for r in res]))
            d.write_parquet(outp, compression='zstd', row_group_size=16384, statistics=True)
            (a.cache / f'{name}.done').write_text(str(d.height))
            man['shards'][name] = {'rows': d.height, 'ok': int(ok.sum()), 'mass_min': float(d['mono_mass'][0]), 'mass_max': float(d['mono_mass'][-1]),
                                   'sha256': hashlib.sha256(outp.read_bytes()).hexdigest(), 'bytes': outp.stat().st_size}
            log(stage='shard', shard=name, rows=d.height, ok=int(ok.sum()), mb=round(outp.stat().st_size / 1e6, 1))
    man.update(total_rows=sum(v['rows'] for v in man['shards'].values()), total_bytes=sum(v['bytes'] for v in man['shards'].values()),
               built_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
               columns={'smiles_rd': 'RDKit canonical SMILES', 'mono_mass': 'monoisotopic mass', 'pop': 'own PubChem popularity/documentation prior',
                        'formula': 'RDKit formula', 'r2_on': 'Morgan r2 4096 on-bits (includeChirality False)', 'ok': 'RDKit parse ok'},
               licence='PubChem (public domain); built by Claude from the own PubChem layer (NCBI FTP), NIST-free')
    (a.out / 'MANIFEST.json').write_text(json.dumps(man, indent=1)); log(stage='done', rows=man['total_rows'], gb=round(man['total_bytes'] / 1e9, 2))


if __name__ == '__main__':
    main()
