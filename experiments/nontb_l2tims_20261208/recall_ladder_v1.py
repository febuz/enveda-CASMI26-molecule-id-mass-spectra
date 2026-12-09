"""Recall ladder, step 1: recall(C) of Codex's external structure release on held-out identities (Claude, 8 December 2026;
PREREG_NONTB_L2TIMS.md, "recall ladder").

Question: if a query's true structure is not among our training structures, how often would an external source put it in
the candidate pool at all? Proxy panel = train identities, read as if unseen: a source "covers" an identity when the
identity's metric key (InChIKey-14 after RemoveStereochemistry + canonical tautomer; keyjoin_e180x.keys, the CV5 / IK14 rule)
occurs among the source's structures. Same-structure means same mass, so pool presence is recall(C) for any mass window.

Sources: Codex release_v1 (casmi_data_production_20261208, READY, 2,097,598 structures): PubChem CID 1..2,823,951 legacy
selection (1.5M CIDs) and COCONUT 2026-11. Pool keys are computed here from isomeric_smiles with the same function (the
release has no metric_key). Strata (cv5_folds.parquet): all identities, T identities (competition timsTOF spectra in a test
adduct), and the T identities of the kit validation split. No pandas.
Usage: python3 recall_ladder_v1.py RELEASE_DIR CV5_FOLDS_PARQUET WORKERS OUT_JSON
"""
import json, sys, time
from multiprocessing import Pool
from pathlib import Path

import polars as pl

from keyjoin_e180x import keys


def main():
    rel, folds, workers, out = Path(sys.argv[1]), Path(sys.argv[2]), int(sys.argv[3]), Path(sys.argv[4])
    t0 = time.monotonic()
    cs = pl.scan_parquet(rel / 'data/chemical_structure/*.parquet').select('structure_id', 'isomeric_smiles').collect()
    sm = pl.scan_parquet(rel / 'data/source_structure_map/*.parquet').select('source_record_id', 'structure_id').collect()
    sr = pl.scan_parquet(rel / 'data/source_records/*.parquet').select('source_record_id', 'source_id').collect()
    reg = pl.read_parquet(rel / 'data/source_registry/part-control.parquet').select('source_id', 'uri')
    name = {r['source_id']: ('pubchem' if 'pubchem' in r['uri'] else 'coconut' if 'coconut' in r['uri'] else r['source_id'][:8])
            for r in reg.iter_rows(named=True)}
    src = sm.join(sr, on='source_record_id', how='inner').select('structure_id', 'source_id').unique()
    print(json.dumps({'structures': cs.height, 'structure_source_pairs': src.height, 'seconds': round(time.monotonic() - t0, 1)}), flush=True)
    smiles = sorted(set(cs['isomeric_smiles'].drop_nulls().to_list()))
    with Pool(workers) as p:
        km = {s: mk for s, raw, mk in p.imap_unordered(keys, smiles, chunksize=500)}
    print(json.dumps({'unique_smiles': len(smiles), 'unkeyed': sum(1 for v in km.values() if not v),
                      'seconds': round(time.monotonic() - t0, 1)}), flush=True)
    cs = cs.with_columns(pl.col('isomeric_smiles').replace_strict(km, default=None, return_dtype=pl.String).alias('metric14'))
    pool = cs.join(src, on='structure_id', how='left').with_columns(pl.col('source_id').replace_strict(name, default='other').alias('source'))
    sets = {s: set(pool.filter(pl.col('source') == s)['metric14'].drop_nulls().to_list()) for s in sorted(set(name.values()))}
    sets['union'] = set().union(*sets.values())
    fm = pl.read_parquet(folds)
    strata = {'all': fm, 'T': fm.filter(pl.col('t_identity')),
              'kit_validation_T': fm.filter(pl.col('t_identity') & (pl.col('orig_split') == 'validation'))}
    res = dict(release=str(rel), folds=str(folds), key_rule='keyjoin_e180x.keys (InChIKey-14, stereo removed, canonical tautomer)',
               pool_metric_keys={s: len(v) for s, v in sets.items()}, strata={})
    for st, df in strata.items():
        ks = df['metric14'].to_list(); n = len(ks)
        res['strata'][st] = {'identities': n, **{s: {'hits': sum(1 for k in ks if k in v), 'recall': round(sum(1 for k in ks if k in v) / max(n, 1), 4)}
                                                 for s, v in sets.items()}}
    res['seconds'] = round(time.monotonic() - t0, 1)
    out.write_text(json.dumps(res, indent=2)); print('RECALL_LADDER', json.dumps(res['strata']), flush=True)


if __name__ == '__main__':
    main()
