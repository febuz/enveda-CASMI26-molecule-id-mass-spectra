"""Leakage check of the Track B s2_adv split on the metric key (Claude, 8 December 2026; council review point 4).

The kit splits identities by `key` (14-character InChIKey block of its own molecules table). The metric key is the
InChIKey-14 after RemoveStereochemistry and the canonical tautomer (RDKit 2026.03.3, as keyjoin_e180x.py). Two kit keys
that are tautomers of each other would put one metric identity on both sides of the split, which would inflate every
registered validation read. Counts:
* metric-key overlap between train and validation molecules (identities, and validation spectra affected);
* kit key == raw IK14 of its own SMILES (consistency of the stored key);
* validation truths whose metric key appears among the train molecules, per test-adduct stratum is not needed here:
  any overlap at all is reported with examples.
The candidate pool (validation_candidates.npz) holds mol indices into molecules.parquet; train molecules appearing there
as decoys are not leakage. The answer must not be a train identity under an alias, which the first count covers.
Usage: python3 ik14_overlap_check.py WORK_DIR WORKERS > overlap.json   (prints JSON only)
"""
import json, sys
from multiprocessing import Pool

import polars as pl

from keyjoin_e180x import keys   # the exact metric-key function of the K13/E180X checks


def main():
    work, workers = sys.argv[1], int(sys.argv[2])
    mol = pl.read_parquet(f'{work}/molecules.parquet', columns=['key', 'smiles', 'split'])
    with Pool(workers) as p:
        K = {s: (raw, mk) for s, raw, mk in p.imap_unordered(keys, mol['smiles'].to_list(), chunksize=200)}
    mol = mol.with_columns(pl.col('smiles').map_elements(lambda s: K[s][0], return_dtype=pl.String).alias('raw14'),
                           pl.col('smiles').map_elements(lambda s: K[s][1], return_dtype=pl.String).alias('metric14'))
    tr, va = mol.filter(pl.col('split') == 'train'), mol.filter(pl.col('split') == 'validation')
    tr_m = set(tr['metric14'].to_list()) - {''}
    va_hit = va.filter(pl.col('metric14').is_in(list(tr_m)) & (pl.col('metric14') != ''))
    kit_overlap = set(tr['key'].to_list()) & set(va['key'].to_list())
    spec = pl.read_parquet(f'{work}/spectra.parquet', columns=['key', 'split']).filter(pl.col('split') == 'validation')
    rep = {
        'rdkit': __import__('rdkit').__version__, 'work': work,
        'molecules': mol.height, 'train_molecules': tr.height, 'validation_molecules': va.height,
        'unparsed': int((mol['metric14'] == '').sum()),
        'kit_key_overlap_train_validation': len(kit_overlap),
        'kit_key_eq_raw14': round(float((mol['key'] == mol['raw14']).mean()), 4),
        'raw14_ne_metric14': round(float((mol['raw14'] != mol['metric14']).mean()), 4),
        'metric14_overlap_validation_molecules': va_hit.height,
        'metric14_overlap_validation_spectra': spec.filter(pl.col('key').is_in(va_hit['key'].to_list())).height,
        'validation_spectra': spec.height,
        'examples': va_hit.select('key', 'metric14', 'smiles').head(10).to_dicts(),
        'rule': 'leakage-free if metric14_overlap_validation_molecules == 0; otherwise the registered reads are re-read '
                'without the overlapping identities (council review point 4)',
    }
    print(json.dumps(rep))


if __name__ == '__main__':
    main()
