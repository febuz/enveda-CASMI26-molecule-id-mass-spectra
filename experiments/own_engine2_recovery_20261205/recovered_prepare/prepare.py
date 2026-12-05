"""CPU-only preparation directly from the official SHA-pinned train.parquet."""
import json
import os
import sys
import time
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import polars as pl
import pyarrow.parquet as pq
import rdkit
from common import (ADDUCTS, own_sha, own_write, own_structure, own_role,
                    own_peaks, own_instrument, own_energy)


def own_prepare(raw, destination, config):
    import importlib.util
    assert importlib.util.find_spec('pandas') is None
    assert rdkit.__version__ == '2026.03.3'
    assert own_sha(raw) == config['train_sha256'], 'Raw competition input changed'
    started = time.monotonic(); out = Path(destination); out.mkdir(parents=True, exist_ok=True)
    schema = pq.read_schema(raw).names
    required = ['normalized_smiles','ingest_lib','precursor_mz','adduct','ionization_mode',
                'ms2_mzs','ms2_normalized_intensities']
    assert set(required) <= set(schema), schema
    metadata_cols = [x for x in ['normalized_smiles','ingest_lib','precursor_mz','adduct',
                                'ionization_mode','instrument_type','instrument','collision_energy_ev'] if x in schema]
    meta = pl.read_parquet(raw, columns=metadata_cols).with_row_index('raw_row')
    smiles = sorted(s for s in meta['normalized_smiles'].unique().to_list() if isinstance(s, str) and s)
    print(json.dumps({'stage':'canonicalize','raw_rows':meta.height,'unique_smiles':len(smiles)}), flush=True)
    by_smiles = {}; structures = {}; invalid = 0
    with ProcessPoolExecutor(max_workers=min(4, os.cpu_count() or 1)) as workers:
        for s, result in zip(smiles, workers.map(own_structure, smiles, chunksize=128)):
            if result is None:
                invalid += 1; continue
            key, canonical, mass, bits = result
            by_smiles[s] = key
            structures.setdefault(key, (canonical, mass, bits))
            if len(by_smiles) % 20000 == 0:
                print(json.dumps({'stage':'canonicalize','processed':len(by_smiles),'seconds':time.monotonic()-started}),flush=True)
    mapped = meta.with_columns(pl.col('normalized_smiles').replace_strict(by_smiles, default=None).alias('metric_key'))
    excluded = set(mapped.filter(pl.col('ingest_lib').is_in(config['excluded_libraries']))['metric_key'].drop_nulls().to_list())
    keys = sorted(set(structures)-excluded)
    key_to_id = {key:i for i,key in enumerate(keys)}
    roles = [own_role(key, config['split_salt']) for key in keys]
    role_ids = np.asarray([['train','ranker','dev','holdout'].index(r) for r in roles], np.uint8)
    assert all(roles.count(role) >= 100 for role in ['train','ranker','dev','holdout'])
    packed = np.stack([structures[key][2] for key in keys])
    counts = np.zeros(config['nbits_full'], dtype=np.int64); n_train = 0
    for offset in range(0,len(keys),4096):
        selected = packed[offset:offset+4096][role_ids[offset:offset+4096] == 0]
        counts += np.unpackbits(selected,axis=1)[:,:config['nbits_full']].sum(axis=0).astype(np.int64)
        n_train += len(selected)
    frequency = counts/n_train
    mask = np.flatnonzero((frequency >= config['bit_frequency_low']) & (frequency <= config['bit_frequency_high']))
    assert len(mask) > 1000
    fp = np.lib.format.open_memmap(out/'fingerprints.npy', mode='w+', dtype=np.uint8, shape=(len(keys),(len(mask)+7)//8))
    for offset in range(0,len(keys),4096):
        fp[offset:offset+4096] = np.packbits(np.unpackbits(packed[offset:offset+4096],axis=1)[:,mask],axis=1)
    fp.flush(); del fp, packed
    np.save(out/'fp_bits.npy',mask,allow_pickle=False)
    np.save(out/'structure_roles.npy',role_ids,allow_pickle=False)
    masses = np.asarray([structures[k][1] for k in keys],np.float64)
    np.save(out/'masses.npy',masses,allow_pickle=False)
    pl.DataFrame({'iid':list(range(len(keys))),'metric_key':keys,'smiles':[structures[k][0] for k in keys],
                  'mass':masses,'role':roles}).write_parquet(out/'structures.parquet')
    del structures, by_smiles
    meta = mapped.filter(pl.col('metric_key').is_in(keys)).with_columns(
        pl.col('metric_key').replace_strict(key_to_id).cast(pl.Int32).alias('iid')).sort('raw_row')
    rows = meta['raw_row'].to_numpy(); n = len(rows)
    mz = np.lib.format.open_memmap(out/'mz.npy',mode='w+',dtype=np.float32,shape=(n,128))
    intensity = np.lib.format.open_memmap(out/'intensity.npy',mode='w+',dtype=np.float32,shape=(n,128))
    valid = np.zeros(n, bool); offset = 0; written = 0
    for batch in pq.ParquetFile(raw).iter_batches(batch_size=8192,columns=['ms2_mzs','ms2_normalized_intensities','precursor_mz']):
        lo, hi = np.searchsorted(rows,offset), np.searchsorted(rows,offset+len(batch))
        if hi > lo:
            selected = batch.take(rows[lo:hi]-offset)
            for j,(m,v,p) in enumerate(zip(*(selected.column(k).to_pylist() for k in range(3))),start=int(lo)):
                pm,pv = own_peaks(m,v,p)
                mz[j] = 0; intensity[j] = 0
                mz[j,:len(pm)] = pm; intensity[j,:len(pv)] = pv; valid[j] = bool(len(pm)); written += 1
        offset += len(batch)
        if offset % (8192*20) == 0:
            print(json.dumps({'stage':'peak_tokens','raw_rows_seen':offset,'written':written}),flush=True)
    assert written == n
    mz.flush(); intensity.flush(); del mz,intensity
    instrument = 'instrument_type' if 'instrument_type' in meta.columns else 'instrument' if 'instrument' in meta.columns else None
    inst = [own_instrument(v) for v in meta[instrument].to_list()] if instrument else [4]*n
    energies = [own_energy(v) for v in meta['collision_energy_ev'].to_list()] if 'collision_energy_ev' in meta.columns else [25.0]*n
    ad = {name:i for i,name in enumerate(ADDUCTS)}
    np.savez(out/'spectrum_meta.npz',iid=meta['iid'].to_numpy(),raw_row=rows,
             precursor=meta['precursor_mz'].cast(pl.Float32).to_numpy(),
             adduct=np.asarray([ad.get(v,25) for v in meta['adduct'].to_list()],np.int16),
             instrument=np.asarray(inst,np.int8),energy=np.asarray(energies,np.float32),
             mode=np.asarray([1 if str(v).lower()=='positive' else -1 for v in meta['ionization_mode'].to_list()],np.float32),valid=valid)
    own_write(out/'excluded_keys.json',sorted(excluded))
    receipt={'status':'PREPARED','raw_train_sha256':config['train_sha256'],'rdkit':rdkit.__version__,
             'pandas_available':False,'raw_rows':offset,'spectra':n,'usable_spectra':int(valid.sum()),
             'invalid_smiles':invalid,'excluded_metric_identities':len(excluded),'identities':len(keys),
             'selected_bits':len(mask),'bit_mask_fit_role':'train only','roles':{r:roles.count(r) for r in sorted(set(roles))},
             'split_salt':config['split_salt'],'role_identity_overlap':0,
             'all_canonical_aliases_share_role':True,'upstream_checkpoints_loaded':False,
             'upstream_prepared_arrays_loaded':False,'seconds':time.monotonic()-started,
             'files':{p.name:own_sha(p) for p in sorted(out.iterdir()) if p.is_file()}}
    own_write(out/'preparation_receipt.json',receipt); print(json.dumps(receipt),flush=True)


if __name__ == '__main__':
    own_prepare(sys.argv[1],sys.argv[2],json.loads(Path(sys.argv[3]).read_text()))
