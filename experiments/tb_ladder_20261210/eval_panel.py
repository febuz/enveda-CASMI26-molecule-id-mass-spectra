"""Labelled timsTOF panel for the TB-ladder score estimate (owner 10-12-2026: "zorg dat de notebooks als output een schatting
geven van de behaalde score die ze op de casmi test.parquet zouden behalen").

Builds a stand-in competition folder from the frozen official train snapshot and the issue-11 manifest
(reports/issue11_timstof_20261205/: 156 timsTOF identities, 85 DEV + 71 HOLDOUT, 164 metric+raw exclusion keys):

  OUT/competition/test.parquet           the DEV timsTOF spectra in the exact test schema, under fresh molecule_id/spectrum_id
                                         values (random, seeded; they carry no identity information)
  OUT/competition/train.parquet          train without every row whose inchikey14 is one of the 164 keys (DEV and HOLDOUT)
  OUT/competition/sample_submission.csv  the panel ids with the official placeholder answer
  OUT/eval/casmi26_panel_labels.json     the answers (metric key, cohort); mount it OUTSIDE /kaggle/input, the stages glob it
  OUT/eval/panel_build.json              input/output hashes, counts and the seed

HOLDOUT identities are only removed from train: none of their spectra enter the panel and no HOLDOUT label is written.
The panel's molecule ids differ from the visible test, so the notebooks take the full (scoring-rerun) pipeline on it.
polars only (no pandas).

Usage: python3 -I eval_panel.py COMP_DIR MANIFEST_DIR OUT_DIR [--seed 20261210]
  COMP_DIR      the official competition folder (train.parquet, test.parquet, sample_submission.csv)
  MANIFEST_DIR  folder with group_manifest.csv and exclusion_keys.json (reports/issue11_timstof_20261205)
"""
import argparse
import csv
import hashlib
import json
import random
import sys
import time
from pathlib import Path

import polars as pl

TRAIN_SHA256 = '9423f90ec08b941a9646b535bf0606183e86ff0c5a297978f5a70693d41bcd98'   # official train, issue-11 verification
TRAIN_ROWS = 2_539_608
EXCLUSION_SHA256 = '2c497af479d02b7ec075d9d27f56b71b5043cf59c2d2c0135920ce5d61f9f570'  # 164-key union, v3 freeze
N_IDENTITIES, N_DEV, N_KEYS = 156, 85, 164


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as fh:
        for block in iter(lambda: fh.read(1 << 24), b''):
            h.update(block)
    return h.hexdigest()


def fresh_id(rng, prefix, width, taken):
    while True:
        value = f'{prefix}{rng.getrandbits(4 * width):0{width}x}'
        if value not in taken:
            taken.add(value)
            return value


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('comp')
    ap.add_argument('manifest_dir')
    ap.add_argument('out')
    ap.add_argument('--seed', type=int, default=20261210)
    a = ap.parse_args()
    t0 = time.time()
    comp, man, out = Path(a.comp), Path(a.manifest_dir), Path(a.out)
    train_p, test_p, sample_p = comp / 'train.parquet', comp / 'test.parquet', comp / 'sample_submission.csv'
    man_p, excl_p = man / 'group_manifest.csv', man / 'exclusion_keys.json'
    for p in (train_p, test_p, sample_p, man_p, excl_p):
        if not p.is_file():
            sys.exit(f'missing input: {p}')
    if out.exists() and any(out.iterdir()):
        sys.exit(f'output folder is not empty: {out}')

    # 1. inputs: frozen train snapshot (the manifest row_ids are positions in it) and the frozen key union
    train_sha = sha256(train_p)
    if train_sha != TRAIN_SHA256:
        sys.exit(f'train.parquet is not the frozen snapshot (sha256 {train_sha[:16]}), so the manifest row_ids do not apply')
    excl_sha = sha256(excl_p)
    if excl_sha != EXCLUSION_SHA256:
        sys.exit(f'exclusion_keys.json is not the frozen v3 union (sha256 {excl_sha[:16]})')
    keys = json.loads(excl_p.read_text(encoding='utf-8'))['keys']
    assert len(keys) == N_KEYS == len(set(keys)), len(keys)
    with man_p.open(newline='', encoding='utf-8') as fh:
        manifest = list(csv.DictReader(fh))
    assert len(manifest) == N_IDENTITIES, len(manifest)
    dev = [r for r in manifest if r['split'] == 'dev']
    assert len(dev) == N_DEV, len(dev)
    assert all(r['truth_key'] in keys and r['inchikey14_raw'] in keys for r in dev), 'a DEV key is missing from the union'
    rng = random.Random(a.seed)
    rng.shuffle(dev)                      # id order independent of the (alphabetical) manifest order
    row_to_ident = {}
    for r in dev:
        for x in r['row_ids'].split(';'):
            assert int(x) not in row_to_ident, ('row in two identities', x)
            row_to_ident[int(x)] = r

    # 2. panel test: the DEV rows, checked against the manifest, re-keyed into the test schema
    lf = pl.scan_parquet(train_p)
    n_train = lf.select(pl.len()).collect().item()
    assert n_train == TRAIN_ROWS, n_train
    rows = (lf.with_row_index('row_idx').filter(pl.col('row_idx').is_in(list(row_to_ident))).collect())
    assert rows.height == len(row_to_ident), (rows.height, len(row_to_ident))
    for rec in rows.select('row_idx', 'inchikey14', 'instrument_type', 'adduct').iter_rows(named=True):
        ident = row_to_ident[rec['row_idx']]
        assert rec['inchikey14'] == ident['inchikey14_raw'], ('row/identity mismatch', rec['row_idx'])
        assert rec['instrument_type'] == 'timsTOF', ('not timsTOF', rec['row_idx'])
        assert rec['adduct'] in ident['adducts'].split(';'), ('adduct not in manifest', rec['row_idx'])
    visible = pl.read_parquet(test_p, columns=['molecule_id', 'spectrum_id'])
    taken_m, taken_s = set(visible['molecule_id'].to_list()), set(visible['spectrum_id'].to_list())
    mol_of = {r['truth_key']: fresh_id(rng, 'm_', 6, taken_m) for r in dev}
    ids = pl.DataFrame({'row_idx': sorted(row_to_ident)}, schema={'row_idx': rows.schema['row_idx']}).with_columns(
        pl.Series('molecule_id', [mol_of[row_to_ident[i]['truth_key']] for i in sorted(row_to_ident)], dtype=pl.String),
        pl.Series('spectrum_id', [fresh_id(rng, 's_', 8, taken_s) for _ in sorted(row_to_ident)], dtype=pl.String))
    test_schema = pl.read_parquet_schema(test_p)
    test = (rows.drop('molecule_id', 'spectrum_id', strict=False).join(ids, on='row_idx', how='inner')
            .select([pl.col(c).cast(t) for c, t in test_schema.items()]).sort('molecule_id', 'spectrum_id'))
    assert list(test.schema.items()) == list(test_schema.items()), 'panel test schema differs from the official test'
    assert test.height == len(row_to_ident) and test['molecule_id'].n_unique() == N_DEV

    # 3. answers (kept apart from the competition folder)
    first_smiles = {}
    for rec in rows.select('row_idx', 'normalized_smiles').sort('row_idx').iter_rows(named=True):
        first_smiles.setdefault(row_to_ident[rec['row_idx']]['truth_key'], rec['normalized_smiles'])
    n_spec = test.group_by('molecule_id').len()
    n_spec = dict(zip(n_spec['molecule_id'].to_list(), n_spec['len'].to_list()))
    molecules = sorted(({'molecule_id': mol_of[r['truth_key']], 'truth_key': r['truth_key'], 'inchikey14_raw': r['inchikey14_raw'],
                         'keys_differ': r['keys_differ'] == '1', 'cohort': r['cohort'], 'ingest_lib': r['ingest_lib'],
                         'n_spectra': n_spec[mol_of[r['truth_key']]], 'adducts': r['adducts'],
                         'truth_smiles': first_smiles[r['truth_key']]} for r in dev), key=lambda m: m['molecule_id'])
    signature = hashlib.md5(','.join(sorted(mol_of.values())).encode()).hexdigest()   # = the notebooks' TEST_SIGNATURE

    # 4. write: competition folder, then the filtered train (streamed), then labels and the build record
    (out / 'competition').mkdir(parents=True)
    (out / 'eval').mkdir()
    test.write_parquet(out / 'competition' / 'test.parquet')
    with sample_p.open(newline='', encoding='utf-8') as fh:
        rd = csv.DictReader(fh)
        assert rd.fieldnames == ['molecule_id', 'smiles'], rd.fieldnames
        placeholder = next(rd)['smiles']
    with (out / 'competition' / 'sample_submission.csv').open('w', newline='', encoding='utf-8') as fh:
        w = csv.writer(fh, lineterminator='\n')
        w.writerow(['molecule_id', 'smiles'])
        for mid in sorted(mol_of.values()):
            w.writerow([mid, placeholder])
    keep = pl.col('inchikey14').is_null() | ~pl.col('inchikey14').is_in(keys)
    lf.filter(keep).sink_parquet(out / 'competition' / 'train.parquet')
    kept = pl.scan_parquet(out / 'competition' / 'train.parquet')
    n_kept = kept.select(pl.len()).collect().item()
    assert kept.filter(pl.col('inchikey14').is_in(keys)).select(pl.len()).collect().item() == 0
    removed = lf.filter(~keep).group_by('inchikey14').len().collect()
    labels = {'what': 'CASMI26 TB-ladder score-estimate panel: answers. Keep outside /kaggle/input.',
              'panel_id': f'dev{N_DEV}-{signature[:8]}', 'panel_signature': signature, 'split': 'dev',
              'n_molecules': len(molecules), 'n_spectra': test.height,
              'cohorts': {c: sum(m['cohort'] == c for m in molecules) for c in sorted({m['cohort'] for m in molecules})},
              'metric': 'MRR@25 per molecule on the metric key: RDKit RemoveStereochemistry, TautomerEnumerator.Canonicalize, '
                        'MolToInchiKey[:14]', 'molecules': molecules}
    (out / 'eval' / 'casmi26_panel_labels.json').write_text(json.dumps(labels, indent=1), encoding='utf-8')
    record = {'what': 'eval_panel.py build record', 'seed': a.seed, 'polars': pl.__version__,
              'inputs': {'train_sha256': train_sha, 'test_sha256': sha256(test_p), 'sample_sha256': sha256(sample_p),
                         'group_manifest_sha256': sha256(man_p), 'exclusion_keys_sha256': excl_sha},
              'outputs': {p.relative_to(out).as_posix(): sha256(p) for p in sorted(out.rglob('*')) if p.is_file()},
              'counts': {'train_rows_in': n_train, 'train_rows_out': n_kept, 'train_rows_removed': n_train - n_kept,
                         'keys_present_in_train': removed.height, 'panel_molecules': len(molecules), 'panel_spectra': test.height,
                         'panel_adducts': dict(sorted(test.group_by('adduct').len().iter_rows())),
                         'cohorts': labels['cohorts']},
              'panel_id': labels['panel_id'], 'panel_signature': signature, 'elapsed_s': round(time.time() - t0, 1)}
    (out / 'eval' / 'panel_build.json').write_text(json.dumps(record, indent=1), encoding='utf-8')
    print(json.dumps({k: record[k] for k in ('panel_id', 'counts', 'elapsed_s')}, indent=1))


if __name__ == '__main__':
    main()
