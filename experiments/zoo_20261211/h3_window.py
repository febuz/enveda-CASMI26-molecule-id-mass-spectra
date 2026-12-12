"""H3: share of catalogue-VT, PubChem and expansion rows in the E5 top-25/top-100 of the production dump. Shows whether a
windowed reranker (Z1 design) would also meet row types it never saw in training. Claude 0440f7, 11-12-2026."""
import sys
import polars as pl
sys.path.append('/media/knight2/claude-data/knight1/zoo_20261211/lineage')
import e5_contract as C
dump = sys.argv[1]
r, _ = C.restore(pl.read_parquet(dump))
w = r.with_columns(pl.col('_e5').rank('ordinal', descending=True).over('molecule_id').alias('r_e5'),
                   pl.col('baseline').rank('ordinal', descending=True).over('molecule_id').alias('r_base'))
for col in ('r_e5', 'r_base'):
    for n in (25, 100):
        t = (w.filter(pl.col(col) <= n).group_by('molecule_id')
             .agg(pl.len().alias('n'), pl.col('src_catalog_vt').sum().alias('vt'), pl.col('src_pubchem').sum().alias('pc'), pl.col('expansion').sum().alias('exp'))
             .with_columns((pl.col('vt') / pl.col('n')).alias('vt_s'), (pl.col('pc') / pl.col('n')).alias('pc_s'), (pl.col('exp') / pl.col('n')).alias('exp_s')))
        print(f"{col} top-{n}: VT p50 {t['vt_s'].median():.3f} max {t['vt_s'].max():.3f} | PubChem p50 {t['pc_s'].median():.3f} max {t['pc_s'].max():.3f} | expansion p50 {t['exp_s'].median():.3f}")
tot = r.group_by('molecule_id').agg(pl.len().alias('n'), pl.col('src_catalog_vt').mean().alias('vt'), pl.col('src_pubchem').mean().alias('pc'))
print(f"whole pool: VT p50 {tot['vt'].median():.3f} | PubChem p50 {tot['pc'].median():.3f}")
