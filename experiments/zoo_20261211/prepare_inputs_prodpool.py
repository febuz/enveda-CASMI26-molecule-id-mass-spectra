"""Zoo H2 copy (Claude 0440f7, 11-12-2026): prepare_inputs.py of finalist_replay_20261209 with --e5 as argument, so the replay
inputs can be built from the production-pool frame (prepare_e5_prodpool.py). No other change.

Inputs for the finalist replay on the R3DEV development views (Claude, 9 December 2026). node2, CPU, no pandas.

Owner request (9 December 2026, 00:00 CET): run the Safe and the RiskOn finalist on the case PDFs so that the
versions can be compared. The finalist notebooks only run on test.parquet. Labelled identities need the fold-safe R3
harness, so Stage 5 (candidate pool and E5 features) is taken from the frozen fold-safe frame
joint_matrix_20261206/e5full (the source of dataset develuse/casmi26-e5full-foldsafe) and Stages 6-11 are replayed.

Writes to --out, for all 750 R3DEV clean views:
* e5_dump.parquet   one row per candidate with exactly the columns `casmi_final.py --e5-dump` writes: molecule_id
                    (= view id), ci, cand_key, cand_smiles, output_smiles, expansion, the 57 ranker features, _s*/_z*
                    of the five rankers, pop_e1, _e5, baseline, prod. No label and no truth_* column.
* dev_test.parquet  the spectra of each view in the test.parquet schema (molecule_id = view id).
* labels.parquet    molecule_id, cand_key, label. Kept apart; joined only after a ranking exists.
* views.parquet     one row per view: key, class, cv5 fold, spectra, pool size, truth in pool, reference ranks
                    (mass, E5, E0) and their top-1 keys.
* prepare_receipt.json

Differences from a real e5 dump, all recorded in the receipt:
* output_smiles = cand_smiles of the raw R3 panel (the harness stores one SMILES per candidate);
* prod = baseline (the BIO5 M2/M3 deltas of the driver are not in the frozen frame; no replayed stage reads prod);
* the pool is the R3 harness pool (PubChem second stage 300, key-level dedup), not the pool of the patched driver.
Usage: python3 prepare_inputs.py --out DIR
"""
import argparse, hashlib, json, time
from pathlib import Path

import polars as pl

E5 = None   # set from --e5
R3 = Path('/mnt/pmem1/casmi26/runs/r3')
TRAIN = Path('/home/knight2/casmi26/data/train.parquet')
FOLDS = Path('/media/knight2/claude-data/knight1/trackb_20261207/cv5/cv5_folds.parquet')
DATA = Path('/mnt/pmem1/casmi26/runs/s1v7/data')
SALT = 'casmi26-cv5-20261208|'
ROOTS = {'P': ('casmi26-audit-v4-analysis', 'Rplusfp'), 'B': ('casmi26-h2e-rkfix', 'E_bal'), 'S': ('casmi26-h2e-rkfix', 'E_spec'),
         'R4b': ('casmi26-h2g-regularized-ranker', 'R4_extratrees_bal'), 'R4s': ('casmi26-h2g-regularized-ranker', 'R4_extratrees_spec')}
SCORES = [f'_{a}{k}' for k in ROOTS for a in ('s', 'z')]
TEST_COLS = ['molecule_id', 'spectrum_id', 'ms2_mzs', 'ms2_normalized_intensities', 'base_peak_intensity', 'adduct', 'ionization_mode',
             'instrument_type', 'precursor_mz', 'collision_energy_orig', 'collision_energy_ev', 'collision_energy_orig_units']
VIEW = ['mid', 'cls', 'catv', 'cond']


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def ranked(frame, name, value, descending):
    """1-based position inside the view; ties and nulls by cand_key ascending, nulls last."""
    return (frame.with_columns(value.alias('_v')).sort(['_group', '_v', 'cand_key'], descending=[False, descending, False], nulls_last=True)
            .with_columns(pl.int_range(1, pl.len() + 1).over('_group').alias(name)).drop('_v'))


def main():
    global E5
    ap = argparse.ArgumentParser(); ap.add_argument('--out', type=Path, required=True); ap.add_argument('--e5', type=Path, required=True); a = ap.parse_args()
    E5 = a.e5
    a.out.mkdir(parents=True, exist_ok=True); t0 = time.monotonic()
    log = lambda **k: print(json.dumps({'seconds': round(time.monotonic() - t0, 1), **k}), flush=True)
    feats = set()
    for root, name in ROOTS.values():
        f = json.loads(next(p for p in (DATA / root).rglob('features.json') if p.parent.name == name).read_text())
        feats |= set(f['features'] if isinstance(f, dict) else f)
    feats = sorted(feats)
    parts = sorted(E5.glob('r3_p0?.parquet')); assert parts
    e5 = pl.scan_parquet(parts).filter((pl.col('cohort') == 'R3DEV') & (pl.col('cond') == 'clean')).collect()
    assert not set(feats) - set(e5.columns)
    assert e5.select(pl.struct('_group', 'cand_key').n_unique()).item() == e5.height, 'candidate key repeats inside a view'
    assert e5.group_by('_group').agg(pl.col('label').cast(pl.Int32).sum()).select(pl.col('label').max()).item() <= 1
    views = e5.select('_group', 'key', *VIEW).unique(maintain_order=True)
    assert views.height == views['_group'].n_unique() == 750, views.height
    log(stage='e5full', rows=e5.height, views=views.height, features=len(feats))

    # candidate SMILES and expansion flag from the raw R3 panels (only the R3DEV clean views are read)
    raw = (pl.scan_parquet(sorted(R3.glob('panels/p*/panels/*.parquet')))
           .filter(pl.col('mid').is_in(views['mid'].unique().to_list()) & (pl.col('cond') == 'clean'))
           .select(*VIEW, 'cand_key', 'cand_smiles', 'expansion').collect())
    raw_rows = raw.height
    raw = raw.unique(subset=[*VIEW, 'cand_key'], keep='first', maintain_order=True)
    e5 = e5.join(raw, on=[*VIEW, 'cand_key'], how='left', maintain_order='left')
    missing = e5.filter(pl.col('cand_smiles').is_null()).height
    assert missing == 0, f'{missing} candidates without a SMILES in the raw panels'
    log(stage='raw_join', raw_rows=raw_rows, raw_unique=raw.height)

    # E5 identity of the frozen frame against the driver formula (casmi_final.py, E5_specR4 with w_pop 0.15)
    rec = e5.select((0.40 * pl.col('_zP') + 0.20 * pl.col('_zB') + 0.15 * pl.col('_zS') + 0.10 * pl.col('_zR4b') + 0.15 * pl.col('_zR4s')
                     + 0.15 * pl.col('pop_e1') - pl.col('_e5')).abs().max()).item()

    # reference ranks of the frozen frame (mass, E5, E0); the label is only read here and in labels.parquet
    for name, value, desc in (('rank_mass', pl.col('mass_error_ppm').abs(), False), ('rank_e5', pl.col('_e5'), True), ('rank_e0', pl.col('baseline'), True)):
        e5 = ranked(e5, name, value, desc)
    truth = pl.col('label').cast(pl.Boolean)
    ref = e5.group_by('_group').agg(pl.len().alias('pool'), truth.any().alias('truth_in_pool'),
                                    *[pl.col(n).filter(truth).first().alias('truth_' + n) for n in ('rank_mass', 'rank_e5', 'rank_e0')],
                                    *[pl.col('cand_key').filter(pl.col(n) == 1).first().alias('top1_' + n[5:]) for n in ('rank_mass', 'rank_e5', 'rank_e0')])

    folds = pl.read_parquet(FOLDS).group_by('metric14').agg(pl.col('fold').n_unique().alias('n'), pl.col('fold').first(), pl.col('t_identity').any(),
                                                           pl.col('orig_split').first())
    assert folds['n'].max() == 1
    views = views.join(folds.select(pl.col('metric14').alias('key'), 'fold', 't_identity', 'orig_split'), on='key', how='left').join(ref, on='_group')
    by_hash = [int(hashlib.sha256((SALT + k).encode()).hexdigest(), 16) % 5 for k in views['key'].to_list()]
    views = views.with_columns(pl.Series('fold_by_hash', by_hash, dtype=pl.Int8))
    unmatched = views.filter(pl.col('fold').is_null()).height
    assert views.filter(pl.col('fold').is_not_null() & (pl.col('fold') != pl.col('fold_by_hash'))).height == 0

    # spectra of each view in the test schema
    groups = (pl.scan_parquet(sorted(R3.glob('panels/p*/groups_train*.parquet'))).filter(pl.col('mid').is_in(views['mid'].unique().to_list()))
              .collect().unique(subset=['mid'], keep='first'))
    assert groups.height == views['mid'].n_unique()
    rows = groups.explode('rows').rename({'rows': 'source_row'}).select('mid', pl.col('source_row').cast(pl.UInt32))
    train = (pl.scan_parquet(TRAIN).with_row_index('source_row').filter(pl.col('source_row').is_in(rows['source_row'].unique().to_list()))
             .select('source_row', 'normalized_smiles', 'inchikey14', 'ingest_lib', 'num_peaks', *[c for c in TEST_COLS if c not in ('molecule_id', 'spectrum_id')]).collect())
    spec = (views.select('_group', 'mid').join(rows, on='mid').join(train, on='source_row')
            .with_columns(pl.col('_group').alias('molecule_id'), (pl.col('_group') + '#' + pl.col('source_row').cast(pl.String)).alias('spectrum_id'))
            .sort(['molecule_id', 'source_row']))
    assert spec['molecule_id'].n_unique() == 750
    views = views.join(spec.group_by('_group').agg(pl.len().alias('n_spectra'), pl.col('normalized_smiles').unique().sort().first().alias('truth_smiles_train'),
                                                   pl.col('instrument_type').unique().sort().alias('instruments')), on='_group')

    dump = (e5.sort(['_group', 'rank_e0']).with_columns(pl.int_range(0, pl.len(), dtype=pl.Int32).over('_group').alias('ci'))
            .select(pl.col('_group').alias('molecule_id'), 'ci', 'cand_key', 'cand_smiles', pl.col('cand_smiles').alias('output_smiles'), 'expansion',
                    *feats, *SCORES, 'pop_e1', '_e5', 'baseline', pl.col('baseline').alias('prod')))
    assert not [c for c in dump.columns if c == 'label' or c.startswith('truth')]
    dump.write_parquet(a.out / 'e5_dump.parquet')
    spec.select(TEST_COLS).write_parquet(a.out / 'dev_test.parquet')
    spec.select('molecule_id', 'spectrum_id', 'source_row', 'normalized_smiles', 'inchikey14', 'ingest_lib', 'num_peaks', 'adduct', 'instrument_type',
                'ionization_mode', 'precursor_mz', 'collision_energy_ev').write_parquet(a.out / 'acquisitions.parquet')
    e5.select(pl.col('_group').alias('molecule_id'), 'cand_key', pl.col('label').cast(pl.Int8), 'rank_mass', 'rank_e5', 'rank_e0').write_parquet(a.out / 'labels.parquet')
    views.write_parquet(a.out / 'views.parquet')
    receipt = {'views': views.height, 'candidates': dump.height, 'spectra': spec.height, 'features': feats, 'dump_columns': dump.columns,
               'by_class': dict(sorted(views.group_by('cls').len().iter_rows())), 'by_fold': {str(k): v for k, v in sorted(views.group_by('fold').len().iter_rows(), key=lambda x: (x[0] is None, x[0]))},
               'views_without_fold': unmatched, 'truth_in_pool': int(views['truth_in_pool'].sum()),
               'e5_formula_max_abs_difference': rec, 'pc_rank2_max': int(e5['pc_rank2'].max()), 'raw_duplicate_rows_dropped': raw_rows - raw.height,
               'e5full_sha256': {p.name: sha(p) for p in parts}, 'cv5_folds_sha256': sha(FOLDS),
               'outputs_sha256': {n: sha(a.out / n) for n in ('e5_dump.parquet', 'dev_test.parquet', 'labels.parquet', 'views.parquet', 'acquisitions.parquet')},
               'polars': pl.__version__, 'pandas_imported': 'pandas' in __import__('sys').modules, 'seconds': round(time.monotonic() - t0, 1)}
    (a.out / 'prepare_receipt.json').write_text(json.dumps(receipt, indent=1) + '\n')
    log(stage='done', **{k: receipt[k] for k in ('views', 'candidates', 'spectra', 'by_class', 'by_fold', 'views_without_fold', 'truth_in_pool', 'e5_formula_max_abs_difference')})


if __name__ == '__main__':
    main()
