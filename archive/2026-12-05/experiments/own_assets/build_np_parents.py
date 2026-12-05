"""Own natural-product parent set from primary sources (X8, 22-11): LOTUS frozen 2026-04-13 metadata file (Zenodo 19360665, CC-BY-4.0; the structure columns are only in 260413_frozen_metadata.csv.gz) and
NPAtlas (npatlas.org, CC-BY-4.0). Writes natural_products_own.parquet (smiles, raw_key = RDKit standard InChIKey14, source).
Attribution: Claude (Opus 5.5). No pandas."""
from pathlib import Path
import argparse, gzip, io, json, sys, time, urllib.request, hashlib
import polars as pl
from rdkit import Chem, RDLogger

LOTUS = 'https://zenodo.org/api/records/19360665/files/260413_frozen_metadata.csv.gz/content'
NPA = 'https://www.npatlas.org/static/downloads/NPAtlas_download.tsv'


def fetch(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'dataset-build'}), timeout=600) as r:
        return r.read()


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--out', type=Path, required=True); a = ap.parse_args(); a.out.mkdir(parents=True, exist_ok=True)
    RDLogger.DisableLog('rdApp.*'); t0 = time.monotonic(); man = {}
    raw = fetch(LOTUS); man['lotus_sha256'] = hashlib.sha256(raw).hexdigest()
    raw = gzip.decompress(raw); header = raw[:raw.index(b'\n')].decode().replace('"', '').split(',')
    scol = next(c for c in ('structure_smiles_2D', 'structure_smiles', 'smiles') if c in header); man['lotus_columns'] = header
    lot = pl.read_csv(io.BytesIO(raw), columns=[scol], infer_schema_length=0, ignore_errors=True); del raw
    lot = lot.select(pl.col(scol).alias('smiles')).drop_nulls().unique().with_columns(pl.lit('lotus').alias('source'))
    raw = fetch(NPA); man['npatlas_sha256'] = hashlib.sha256(raw).hexdigest()
    npa = pl.read_csv(io.BytesIO(raw), separator='\t', infer_schema_length=0, ignore_errors=True, quote_char=None)
    npa = npa.select(pl.col('compound_smiles').alias('smiles')).drop_nulls().unique().with_columns(pl.lit('npatlas').alias('source'))
    allp = pl.concat([lot, npa]).unique('smiles')
    keys = []
    for s in allp['smiles'].to_list():
        m = Chem.MolFromSmiles(s); keys.append(Chem.MolToInchiKey(m)[:14] if m is not None else None)
    allp = allp.with_columns(pl.Series('raw_key', keys, pl.String)).drop_nulls('raw_key')
    allp.write_parquet(a.out/'natural_products_own.parquet', compression='zstd')
    man.update({'rows': allp.height, 'lotus': int((allp['source'] == 'lotus').sum()), 'npatlas': int((allp['source'] == 'npatlas').sum()),
                'licence': 'LOTUS CC-BY-4.0 (Zenodo 19360665); NPAtlas CC-BY-4.0', 'seconds': round(time.monotonic()-t0)})
    (a.out/'np_parents_manifest.json').write_text(json.dumps(man, indent=1)); print(json.dumps(man))


if __name__ == '__main__':
    sys.exit(main())
