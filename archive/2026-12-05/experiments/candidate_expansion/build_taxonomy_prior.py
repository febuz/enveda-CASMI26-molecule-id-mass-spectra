"""Natural-product taxonomy prior dataset (backlog 5 data; owner 21-11: build datasets on Kaggle as far as allowed).

Sources (public Kaggle dataset dmitriigluzdov/casmi26-natural-product-knowledge-table; LOTUS CC0, NPAtlas CC BY 4.0, see its
ATTRIBUTION): natural_products.parquet (153,964 NPs) and lotus_structure_genus.parquet (293,503 structure-genus pairs).
Outputs:
  np_taxonomy_prior.parquet  one row per InChIKey14 (+ scorer key): n_genera, n_families, n_kingdoms, kingdoms, NPClassifier
                             pathway/superclass/class, n_organisms, n_references, log1p versions, in_lotus/in_npatlas
  np_structure_genus.parquet long table ik14 -> genus/family/kingdom with n_species, n_references (taxonomic-context prior)
  np_genus_index.parquet     genus -> number of structures (IDF weights for a context prior)
  np_taxonomy_manifest.json  coverage and checks
"""
from pathlib import Path
import argparse, json, time, importlib.util
assert importlib.util.find_spec('pandas') is None
import polars as pl


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--np', type=Path, required=True); ap.add_argument('--genus', type=Path, required=True)
    ap.add_argument('--out', type=Path, required=True); a = ap.parse_args(); a.out.mkdir(parents=True, exist_ok=True); t0 = time.monotonic()
    npt = pl.read_parquet(a.np); sg = pl.read_parquet(a.genus).drop_nulls('ik14')
    agg = sg.group_by('ik14').agg(pl.col('genus').n_unique().alias('n_genera'), pl.col('family').n_unique().alias('n_families'),
                                  pl.col('kingdom').n_unique().alias('n_kingdoms'), pl.col('kingdom').unique().sort().str.join('|').alias('kingdoms_lotus'),
                                  pl.col('n_species').sum().alias('n_species_total'), pl.col('n_references').sum().alias('n_references_lotus'))
    keep = ['ik14', 'scorer_key', 'formula', 'mono_mass', 'in_lotus', 'in_npatlas', 'np_pathway', 'np_superclass', 'np_class',
            'n_organisms', 'n_references', 'kingdoms', 'top_families', 'top_genera', 'npatlas_origin']
    prior = (npt.select([c for c in keep if c in npt.columns]).unique(subset=['ik14'], keep='first')
             .join(agg, on='ik14', how='full', coalesce=True)
             .with_columns([pl.col(c).fill_null(0) for c in ('n_genera', 'n_families', 'n_kingdoms', 'n_species_total', 'n_references_lotus')])
             .with_columns(pl.col('n_organisms').fill_null(0), pl.col('n_references').fill_null(0))
             .with_columns(lg_genera=(pl.col('n_genera')+1).log(), lg_organisms=(pl.col('n_organisms')+1).log(), lg_np_references=(pl.col('n_references')+1).log()))
    prior.write_parquet(a.out/'np_taxonomy_prior.parquet', compression='zstd')
    sg.write_parquet(a.out/'np_structure_genus.parquet', compression='zstd')
    gi = sg.group_by('genus').agg(pl.col('ik14').n_unique().alias('n_structures'), pl.col('family').first(), pl.col('kingdom').first()).sort('n_structures', descending=True)
    gi.write_parquet(a.out/'np_genus_index.parquet', compression='zstd')
    man = {'structures_prior': prior.height, 'with_genus': int((prior['n_genera'] > 0).sum()), 'pairs': sg.height, 'genera': gi.height,
           'median_genera_per_structure': float(prior.filter(pl.col('n_genera') > 0)['n_genera'].median()),
           'pathways': {str(k): int(v) for k, v in prior.group_by('np_pathway').len().sort('len', descending=True).head(10).iter_rows()},
           'sources': 'dmitriigluzdov/casmi26-natural-product-knowledge-table (LOTUS CC0; NPAtlas CC BY 4.0)', 'seconds': round(time.monotonic()-t0, 1)}
    (a.out/'np_taxonomy_manifest.json').write_text(json.dumps(man, indent=1)); print(json.dumps(man), flush=True)


if __name__ == '__main__':
    main()
