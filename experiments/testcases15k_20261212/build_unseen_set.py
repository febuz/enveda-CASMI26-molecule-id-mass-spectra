#!/usr/bin/env python3
"""Test set U: timsTOF molecules that no active model of the V39cp/V39cq chain was trained on (12-12-2026, Claude 0440f7).

Why: FPNet v7 is both a scorer and the pre-selector of the PubChem layer, and it saw about 4,850 of the 5,000 molecules of set H.
FPNet v7 held out h64(ik14 + 'fpval') % 100 < 3 plus a list of 3,110 identities. U takes the timsTOF molecules of that part and
applies H's recipe to them, so the size stays comparable (about 5,000 molecules, 15,000 spectra) and the result is out of sample.

A molecule is in U when all of this holds:
  1. timsTOF, split_v4 bucket DEV or TRAIN (HOLDOUT is dropped on its key alone), not in the earlier dev panel R1;
  2. at least one spectrum passes H's recipe: 10 test adducts, exact mass 157-1159, base peak >= 1000, peaks up to precursor + 2 Da;
  3. every train identity with the same metric key is outside FPNet v7's training, so no tautomer alias was trained on;
  4. it is not a truth in the rankers' panels (R3TRAIN, R3DEV, FRESHDEV) nor in candidate_pairs / validation_manifest.
At most 3 spectra per molecule, the first ones in file order (as in H). Case ids follow the order of sha256(key + salt), so every
prefix of the id range is a random sample. The output already has the competition's test schema. Polars only; nothing is printed
that identifies a molecule.

Known rest: FPNet v7 chose its checkpoint on spectra of this held-out part (epoch 12 of 12 won), and the PubChem layer, COCONUT,
popularity and NP expansion are public sources that also exist for the real test.
"""
import argparse
import hashlib
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import polars as pl

TRAIN = Path('/home/knight2/casmi26/data/train.parquet')
R1_LABELS = Path('/media/knight2/claude-data/knight1/goal040_20261211/replica_v1/labels_replica.parquet')
CV5 = Path('/media/knight2/claude-data/knight1/trackb_20261207/cv5/cv5_folds.parquet')
COMP = Path('/mnt/pmem1/casmi26/runs/rt/input/comp/test.parquet')
STAGE = Path('/media/knight2/claude-data/knight1/kaggle_input_stage_20261211')
TEST_ADDUCTS = ['[M+H]+', '[M+NH4]+', '[M-H2O+H]+', '[M-2H2O+H]+', '[M+Na]+', '[M+K]+', '[M-H]-', '[M-H2O-H]-', '[M+CH2O2-H]-', '[M+Cl]-']
MASS_LO, MASS_HI, BASE_MIN, PER_MOL = 157.0, 1159.0, 1000.0, 3
SALT = 'testcases15k-U-20261212'


def h64(s):
    return int.from_bytes(hashlib.sha256(s.encode()).digest()[:8], 'big')


def bucket(k):
    v = h64(k + 'np-v4') % 100
    return 'DEV' if v < 15 else ('HOLDOUT' if v < 30 else 'TRAIN')


def chem(smiles):
    """(exact mass, metric key) with the competition's rule: RDKit, strip stereo, canonical tautomer, InChIKey14."""
    from rdkit import Chem, RDLogger
    from rdkit.Chem import Descriptors
    from rdkit.Chem.MolStandardize import rdMolStandardize
    RDLogger.DisableLog('rdApp.*')
    m = Chem.MolFromSmiles(smiles) if smiles else None
    if m is None:
        return None, None
    mass = float(Descriptors.ExactMolWt(m))
    Chem.RemoveStereochemistry(m)
    ik = Chem.MolToInchiKey(rdMolStandardize.TautomerEnumerator().Canonicalize(m))
    return mass, (ik[:14] if ik else None)


def panel_truths():
    out = set()
    d = next(STAGE.rglob('r3_p00.parquet')).parent
    for p in [*sorted(d.glob('r3_p0*.parquet')), *sorted(d.glob('FRESHDEV*.parquet'))]:
        out |= set(pl.scan_parquet(p).filter(pl.col('label').cast(pl.Int32) > 0).select('cand_key').unique().collect()['cand_key'].to_list())
    ea = next(STAGE.rglob('candidate_pairs.parquet')).parent
    for name, cols in (('candidate_pairs.parquet', ['truth_key']), ('validation_manifest.parquet', ['truth_key', 'inchikey14'])):
        for c in cols:
            out |= {x[:14] for x in pl.read_parquet(ea / name, columns=[c])[c].drop_nulls().unique().to_list()}
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--out', required=True)
    ap.add_argument('--procs', type=int, default=24)
    a = ap.parse_args()
    t0 = time.time()
    out = Path(a.out)
    assert not (out / 'U_test.parquet').exists(), f'{out} already holds a set'
    out.mkdir(parents=True, exist_ok=True)
    n = {}
    keys = pl.scan_parquet(TRAIN).filter(pl.col('instrument_type') == 'timsTOF').select('inchikey14').drop_nulls().unique().collect()['inchikey14'].to_list()
    excluded = set(json.loads(next(STAGE.rglob('casmi26-fpnet-v7-node2-a5000-20261128/fpnet_excluded_identities.json')).read_text()))
    unseen = lambda k: k in excluded or h64(k + 'fpval') % 100 < 3
    n['timstof_identities'] = len(keys)
    pool = [k for k in keys if unseen(k)]
    n['unseen_by_fpnet_v7'] = len(pool)
    pool = [k for k in pool if bucket(k) != 'HOLDOUT']
    n['not_holdout'] = len(pool)
    r1 = set(pl.read_parquet(R1_LABELS, columns=['inchikey14_raw'])['inchikey14_raw'].to_list())
    pool = [k for k in pool if k not in r1]
    n['not_r1'] = len(pool)
    cv = pl.read_parquet(CV5, columns=['key', 'metric14'])
    mk_of = dict(zip(cv['key'].to_list(), cv['metric14'].to_list()))
    seen_mk = {m for k, m in mk_of.items() if m and not unseen(k)}   # metric keys with at least one identity FPNet trained on
    pool = [k for k in pool if mk_of.get(k) and mk_of[k] not in seen_mk and (mk_of[k] == k or mk_of[k] not in mk_of or unseen(mk_of[k]))]
    n['no_trained_alias'] = len(pool)
    tr = panel_truths()
    pool = [k for k in pool if k not in tr and mk_of[k] not in tr]
    n['no_panel_truth'] = len(pool)

    comp = pl.read_parquet_schema(COMP)
    have = pl.read_parquet_schema(TRAIN)
    cols = [c for c in comp if c in have]
    need = sorted({*cols, 'inchikey14', 'normalized_smiles', 'adduct', 'precursor_mz', 'base_peak_intensity', 'ms2_mzs', 'ms2_normalized_intensities'})
    t = (pl.scan_parquet(TRAIN, row_index_name='row').filter((pl.col('instrument_type') == 'timsTOF') & pl.col('inchikey14').is_in(pool)
                                                             & pl.col('adduct').is_in(TEST_ADDUCTS) & (pl.col('base_peak_intensity') >= BASE_MIN)
                                                             & pl.col('precursor_mz').is_not_null())
         .select('row', *need).collect().sort('row'))
    smi = t['normalized_smiles'].unique().drop_nulls().to_list()
    with ProcessPoolExecutor(a.procs) as ex:
        ch = dict(zip(smi, ex.map(chem, smi, chunksize=16)))
    keep, mzs, its = [], [], []
    for s, p, mz, it in t.select('normalized_smiles', 'precursor_mz', 'ms2_mzs', 'ms2_normalized_intensities').iter_rows():
        m = ch.get(s, (None, None))[0]
        pk = [(float(x), float(y)) for x, y in zip(mz or [], it or []) if x is not None and y is not None and float(x) <= float(p) + 2.0]
        keep.append(m is not None and MASS_LO <= m <= MASS_HI and bool(pk))
        mzs.append([x for x, _ in pk])
        its.append([y for _, y in pk])
    t = t.with_columns(pl.Series('ms2_mzs', mzs, dtype=pl.List(pl.Float64)), pl.Series('ms2_normalized_intensities', its, dtype=pl.List(pl.Float64)),
                       pl.Series('_keep', keep)).filter(pl.col('_keep')).drop('_keep')
    t = t.filter(pl.int_range(pl.len()).over('inchikey14') < PER_MOL)
    order = sorted(t['inchikey14'].unique().to_list(), key=lambda k: hashlib.sha256((k + SALT).encode()).hexdigest())
    mid = {k: f'U5K_{i:04d}' for i, k in enumerate(order)}
    t = t.with_columns(pl.col('inchikey14').replace_strict(mid).alias('molecule_id'), ('S' + pl.col('row').cast(pl.Utf8)).alias('spectrum_id')).sort(['molecule_id', 'row'])
    lab = t.group_by('molecule_id', maintain_order=True).agg(pl.col('inchikey14').first().alias('inchikey14_raw'), pl.col('normalized_smiles').first().alias('smiles_truth'), pl.len().alias('n_spectra'))
    lab = lab.with_columns(pl.Series('metric_key', [ch[s][1] for s in lab['smiles_truth'].to_list()], dtype=pl.Utf8),
                           pl.Series('bucket', [bucket(k) for k in lab['inchikey14_raw'].to_list()]),
                           pl.Series('fpnet_v7', ['excluded' if k in excluded else 'fpval' for k in lab['inchikey14_raw'].to_list()]))
    lab = lab.select('molecule_id', 'metric_key', 'inchikey14_raw', 'smiles_truth', 'n_spectra', 'bucket', 'fpnet_v7')
    for c, dt in comp.items():
        if c not in t.columns:
            t = t.with_columns(pl.lit(None, dtype=dt).alias(c))
    test = t.select([pl.col(c).cast(dt) for c, dt in comp.items()])
    assert dict(test.schema) == dict(comp)
    assert all(unseen(k) and bucket(k) != 'HOLDOUT' for k in lab['inchikey14_raw'].to_list())
    assert lab['metric_key'].null_count() == 0 and not set(lab['metric_key'].to_list()) & seen_mk, 'metric key seen in FPNet training'
    leak = [c for c in test.columns if any(x in c.lower() for x in ('smiles', 'inchi', 'formula'))]
    assert all(test[c].null_count() == test.height for c in leak), f'answer columns in the test file: {leak}'
    test.write_parquet(out / 'U_test.parquet')
    lab.write_parquet(out / 'U_labels.parquet')
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    rec = {'set': 'U', 'rule': __doc__.strip().splitlines()[0], 'salt': SALT, 'funnel': n, 'molecules': lab.height, 'spectra': test.height,
           'metric_keys': lab['metric_key'].n_unique(), 'per_bucket': dict(lab.group_by('bucket').len().iter_rows()),
           'per_fpnet_status': dict(lab.group_by('fpnet_v7').len().iter_rows()), 'spectra_per_molecule': dict(lab.group_by('n_spectra').len().sort('n_spectra').iter_rows()),
           'adducts': dict(test.group_by('adduct').len().sort('len', descending=True).iter_rows()), 'schema': {c: str(d) for c, d in comp.items()},
           'sha256': {p: sha(out / p) for p in ('U_test.parquet', 'U_labels.parquet')}, 'train_rows_read': 'timsTOF rows of the selected identities only',
           'holdout_read': False, 'seconds': round(time.time() - t0, 1)}
    (out / 'receipt.json').write_text(json.dumps(rec, indent=1) + '\n')
    print(json.dumps({k: v for k, v in rec.items() if k not in ('schema', 'rule')}, indent=1))


if __name__ == '__main__':
    sys.exit(main())
