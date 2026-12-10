#!/usr/bin/env python3
"""Processing signature of the two timsTOF training sources against the hidden-test specification (Kaggle data page).
Hash-HOLDOUT identities are filtered on the key column before any other column is read. No pandas.
Output: out/provenance_signature.json"""
import hashlib, json
from pathlib import Path
import numpy as np
import polars as pl

TRAIN = '/home/knight2/casmi26/data/train.parquet'
OUT = Path('/media/knight2/claude-data/knight1/cat27_v2_20261210/out/provenance_signature.json')
TEST_ADDUCTS = ['[M+H]+', '[M+NH4]+', '[M-H2O+H]+', '[M-2H2O+H]+', '[M+Na]+', '[M+K]+', '[M-H]-', '[M-H2O-H]-', '[M+CH2O2-H]-', '[M+Cl]-']


def holdout(k):
    return 15 <= int.from_bytes(hashlib.sha256((k + 'np-v4').encode()).digest()[:8], 'big') % 100 < 30


keys = pl.scan_parquet(TRAIN).filter(pl.col('ingest_lib').is_in(['enveda-180', 'enveda-np-examples'])).select('inchikey14').unique().collect()
keep = keys.filter(~pl.col('inchikey14').map_elements(holdout, return_dtype=pl.Boolean))
cols = ['ingest_lib', 'inchikey14', 'adduct', 'collision_energy_orig', 'precursor_mz', 'ms2_mzs', 'base_peak_intensity']
tr = (pl.scan_parquet(TRAIN).filter(pl.col('ingest_lib').is_in(['enveda-180', 'enveda-np-examples'])).select('ingest_lib', 'inchikey14')
      .with_row_index('rid').join(keep.lazy(), on='inchikey14', how='semi').select('rid').collect())
full = pl.scan_parquet(TRAIN).filter(pl.col('ingest_lib').is_in(['enveda-180', 'enveda-np-examples'])).select(cols).with_row_index('rid')
d = full.join(tr.lazy(), on='rid', how='semi').collect()
res = {'holdout_identities_dropped_unread': keys.height - keep.height}
for lib in ('enveda-np-examples', 'enveda-180'):
    x = d.filter(pl.col('ingest_lib') == lib)
    spi = x.filter(pl.col('adduct').is_in(TEST_ADDUCTS)).group_by('inchikey14').len()['len'].to_numpy()
    res[lib] = {'identities': x['inchikey14'].n_unique(), 'spectra': x.height,
                'test_adducts_present': sorted(set(x['adduct'].unique().to_list()) & set(TEST_ADDUCTS)),
                'share_spectra_with_test_adduct': round(float(x['adduct'].is_in(TEST_ADDUCTS).mean()), 4),
                'share_dimer_adducts': round(float(x['adduct'].str.starts_with('[2M').mean()), 4),
                'share_peaks_above_precursor_plus_2': round(float((x['ms2_mzs'].list.max() > x['precursor_mz'] + 2).mean()), 4),
                'share_base_peak_below_1000': round(float((x['base_peak_intensity'] < 1000).mean()), 4),
                'spectra_per_identity_test_adducts_q25_50_75_max': [float(v) for v in np.quantile(spi, [.25, .5, .75, 1])],
                'ce_orig_top6': x['collision_energy_orig'].value_counts().sort('count', descending=True).head(6).rows()}
OUT.write_text(json.dumps(res, indent=1))
print(json.dumps(res, indent=1))
