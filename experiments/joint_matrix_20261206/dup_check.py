"""Label-free: are visible test spectra byte-identical (rounded m/z+intensity) to train spectra?"""
import polars as pl
key = lambda _c: (pl.col('ms2_mzs').list.eval(pl.element().round(3)).cast(pl.List(pl.Float64)).hash(1) ^ pl.col('precursor_mz').round(3).hash(2)).alias('h')
t = pl.read_parquet('/home/knight2/casmi26/data/test.parquet').select('molecule_id', 'spectrum_id', key(None))
tr = pl.scan_parquet('/home/knight2/casmi26/data/train.parquet').select(key(None)).collect()
hs = set(tr['h'].to_list())
t = t.with_columns(pl.col('h').is_in(list(hs)).alias('dup'))
print('test spectra', t.height, 'identical m/z list in train', int(t['dup'].sum()), 'molecules with >=1 dup', t.group_by('molecule_id').agg(pl.col('dup').any()).filter(pl.col('dup')).height, '/', t['molecule_id'].n_unique())
