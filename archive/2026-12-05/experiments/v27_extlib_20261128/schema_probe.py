"""V27 pre-step (Claude, 28-11): schemas and composition of the two external libraries trusted under the owner rule of 28-11
(samartalwar MassBank-harmonized, taeyangg4 GNPS-extlib). Prints column schemas, row counts, source-library, instrument and
polarity mixes, GNPS-NIST14-MATCHES rows, and identity overlap with the competition train (ik14). Kaggle CPU; no pandas."""
import json, sys
from pathlib import Path
import polars as pl
assert 'pandas' not in sys.modules
I = Path('/kaggle/input')
def find(name):
    return sorted(p for p in I.rglob(name))
out = {}
for f in find('*.parquet'):
    if 'competitions' in str(f) and f.name not in ('train.parquet',):
        continue
    try:
        sch = pl.read_parquet_schema(f)
    except Exception as e:
        sch = {'error': str(e)[:200]}
    out[str(f.relative_to(I))] = {k: str(v) for k, v in sch.items()}
print(json.dumps(out, indent=1))
for f in find('*.npy') + find('*.json') + find('*SUMS*'):
    print('file', f.relative_to(I), f.stat().st_size)
gm = next(iter(find('ext_meta.parquet')), None)
if gm:
    g = pl.read_parquet(gm); print('gnps rows', g.height)
    for c in ('source_library', 'instrument_type', 'ionization_mode', 'adduct', 'licence'):
        if c in g.columns:
            print(c, g[c].value_counts(sort=True).head(15).to_dicts())
mb = [f for f in find('*.parquet') if 'massbank' in str(f).lower()]
for f in mb:
    d = pl.read_parquet(f, n_rows=3); print('massbank', f.name, d.columns); print(d.head(2).to_dicts())
    full = pl.scan_parquet(f)
    for c in ('instrument_type', 'instrument', 'ion_mode', 'ionization_mode', 'license', 'adduct', 'precursor_type'):
        if c in d.columns:
            print(f.name, c, full.select(pl.col(c).value_counts(sort=True)).collect().head(15).to_dicts())
tr = next(iter(find('train.parquet')), None)
if tr:
    tk = set(pl.scan_parquet(tr).select('inchikey14').unique().collect()['inchikey14'].to_list()); print('train ik14', len(tk))
    if gm:
        gk = set(g['inchikey14'].to_list()); print('gnps ik14', len(gk), 'not in train', len(gk - tk))
    for f in mb:
        d = pl.read_parquet(f, n_rows=1)
        col = next((c for c in d.columns if c.lower() in ('inchikey', 'inchikey14', 'inchi_key')), None)
        if col:
            ks = set(x[:14] for x in pl.read_parquet(f, columns=[col])[col].drop_nulls().to_list()); print('massbank', f.name, 'ik14', len(ks), 'not in train', len(ks - tk))
