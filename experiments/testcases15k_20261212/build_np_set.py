#!/usr/bin/env python3
"""Test set V: natural-product-like molecules that no active model of the V39cp/V39cq chain was trained on (Claude 0440f7, 12-12-2026).

Why: 97% of set U is synthetic library chemistry. On U the E5 order scores 0.68, on the hidden test the same line gets about 0.30 on
molecules without a library hit, and R3DEV class 3 (65-81% natural-product-like) gives 0.29. A ranker that learns from U alone learns
the wrong chemistry. V adds the missing domain with the same exclusions as U (build_unseen_set.py):
  1. not measured on timsTOF (those are in U), split_v4 bucket DEV or TRAIN (HOLDOUT is dropped on its key alone);
  2. every train identity with the same metric key is outside FPNet v7's training;
  3. not a truth in any training set of the rankers (check_exposure_U.training_sources: E5 panels, zoo, P/H2E/H2G, candidate_pairs) nor in
     validation_manifest, by InChIKey14 and by metric key;
  4. natural-product likeness (RDKit NP_Score) above 0;
  5. a spectrum with a test adduct, exact mass 157-1159, peaks up to precursor + 2 Da, and a precursor within 10 ppm of the theoretical
     value: the hidden test has accurate masses (median 1.8 ppm), public records often do not.
At most 3 spectra per molecule: all from the instrument type with the most spectra of that molecule, in file order. Case ids follow
sha256(key + salt), so every shard is a random sample.
The test file says instrument_type = timsTOF for every spectrum, as in the hidden test: the notebook branches on that label (mass
calibration prior, mass audit, 16 zoo features) and V has to follow the same branches. The real instrument is in V_labels.
Known differences with the hidden test: the spectra were not measured on a timsTOF, and 61% has no collision energy."""
import argparse
import contextlib
import hashlib
import io
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import build_unseen_set as B
import check_exposure_U as X
import polars as pl

SALT = 'testcases15k-V-20261212'
E = 0.000548579909
H, NA, K, CL, NH4, H2O, FA = 1.00782503207, 22.9897692809, 38.96370668, 34.96885268, 18.0343741, 18.0105647, 46.0054793
SHIFT = {'[M+H]+': H - E, '[M+NH4]+': NH4 - E, '[M-H2O+H]+': H - H2O - E, '[M-2H2O+H]+': H - 2 * H2O - E, '[M+Na]+': NA - E, '[M+K]+': K - E,
         '[M-H]-': -H + E, '[M-H2O-H]-': -H - H2O + E, '[M+CH2O2-H]-': FA - H + E, '[M+Cl]-': CL + E}
PPM, NP_MIN = 10.0, 0.0


def np_score(smiles):
    from rdkit import Chem, RDConfig, RDLogger
    RDLogger.DisableLog('rdApp.*')
    sys.path.append(str(Path(RDConfig.RDContribDir) / 'NP_Score'))
    with contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
        import npscorer
        fs = npscorer.readNPModel()
    m = [Chem.MolFromSmiles(s) if s else None for s in smiles]
    return [float(npscorer.scoreMol(x, fs)) if x is not None else None for x in m]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--out', required=True)
    ap.add_argument('--procs', type=int, default=12)
    a = ap.parse_args()
    t0, n, out = time.time(), {}, Path(a.out)
    assert set(SHIFT) == set(B.TEST_ADDUCTS)
    assert not (out / 'V_test.parquet').exists(), f'{out} already holds a set'
    out.mkdir(parents=True, exist_ok=True)
    s = pl.scan_parquet(B.TRAIN, row_index_name='row')
    tims = set(s.filter(pl.col('instrument_type') == 'timsTOF').select('inchikey14').drop_nulls().unique().collect()['inchikey14'].to_list())
    other = s.filter((pl.col('instrument_type') != 'timsTOF') | pl.col('instrument_type').is_null())
    keys = other.select('inchikey14').drop_nulls().unique().collect()['inchikey14'].to_list()
    excluded = set(json.loads(next(B.STAGE.rglob('casmi26-fpnet-v7-node2-a5000-20261128/fpnet_excluded_identities.json')).read_text()))
    unseen = lambda k: k in excluded or B.h64(k + 'fpval') % 100 < 3
    n['identities_other_instruments'] = len(keys)
    pool = [k for k in keys if k not in tims and unseen(k)]
    n['unseen_by_fpnet_v7'] = len(pool)
    pool = [k for k in pool if B.bucket(k) != 'HOLDOUT']
    n['not_holdout'] = len(pool)
    r1 = set(pl.read_parquet(B.R1_LABELS, columns=['inchikey14_raw'])['inchikey14_raw'].to_list())
    mk_of = dict(pl.read_parquet(B.CV5, columns=['key', 'metric14']).iter_rows())
    seen_mk = {m for k, m in mk_of.items() if m and not unseen(k)}
    pool = [k for k in pool if k not in r1 and mk_of.get(k) and mk_of[k] not in seen_mk and (mk_of[k] == k or mk_of[k] not in mk_of or unseen(mk_of[k]))]
    n['no_trained_alias'] = len(pool)
    tr = B.panel_truths()
    pool = [k for k in pool if k not in tr and mk_of[k] not in tr]
    n['no_panel_truth'] = len(pool)
    ranker = set().union(*[ids for _, _, ids in X.training_sources()])
    pool = [k for k in pool if k not in ranker and mk_of[k] not in ranker]
    n['not_in_any_ranker_training'] = len(pool)
    comp, have = pl.read_parquet_schema(B.COMP), pl.read_parquet_schema(B.TRAIN)
    need = sorted({*[c for c in comp if c in have], 'inchikey14', 'normalized_smiles', 'adduct', 'precursor_mz', 'instrument_type', 'ms2_mzs', 'ms2_normalized_intensities'})
    t = other.filter(pl.col('inchikey14').is_in(pool) & pl.col('adduct').is_in(B.TEST_ADDUCTS) & pl.col('precursor_mz').is_not_null()).select('row', *need).collect().sort('row')
    n['with_test_adduct'] = t['inchikey14'].n_unique()
    smi = t['normalized_smiles'].unique().drop_nulls().to_list()
    parts = [smi[i:i + 300] for i in range(0, len(smi), 300)]
    with ProcessPoolExecutor(a.procs) as ex:
        ch = dict(zip(smi, ex.map(B.chem, smi, chunksize=16)))
        score = dict(zip(smi, [x for p in ex.map(np_score, parts) for x in p]))
    t = t.filter(pl.col('normalized_smiles').is_in([x for x in smi if score[x] is not None and score[x] > NP_MIN]))
    n['natural_product_like'] = t['inchikey14'].n_unique()
    keep, mzs, its, ppm = [], [], [], []
    for x, p, ad, mz, it in t.select('normalized_smiles', 'precursor_mz', 'adduct', 'ms2_mzs', 'ms2_normalized_intensities').iter_rows():
        m = ch[x][0]
        pk = [(float(q), float(w)) for q, w in zip(mz or [], it or []) if q is not None and w is not None and float(q) <= float(p) + 2.0]
        d = (float(p) - (m + SHIFT[ad])) / (m + SHIFT[ad]) * 1e6 if m else 1e9
        ppm.append(d)
        keep.append(m is not None and B.MASS_LO <= m <= B.MASS_HI and bool(pk) and abs(d) <= PPM)
        mzs.append([q for q, _ in pk])
        its.append([w for _, w in pk])
    t = t.with_columns(pl.Series('ms2_mzs', mzs, dtype=pl.List(pl.Float64)), pl.Series('ms2_normalized_intensities', its, dtype=pl.List(pl.Float64)), pl.Series('_keep', keep), pl.Series('_ppm', ppm))
    n['with_mass_and_peaks_any_ppm'] = t.filter((pl.col('ms2_mzs').list.len() > 0))['inchikey14'].n_unique()
    t = t.filter(pl.col('_keep')).with_columns(pl.col('instrument_type').fill_null('?').alias('_inst'))
    t = t.with_columns(pl.len().over('inchikey14', '_inst').alias('_n')).with_columns(pl.col('_inst').sort_by(['_n', '_inst'], descending=[True, False]).first().over('inchikey14').alias('_best')).filter(pl.col('_inst') == pl.col('_best')).sort('row')
    t = t.filter(pl.int_range(pl.len()).over('inchikey14') < B.PER_MOL)
    order = sorted(t['inchikey14'].unique().to_list(), key=lambda k: hashlib.sha256((k + SALT).encode()).hexdigest())
    mid = {k: f'V1K_{i:04d}' for i, k in enumerate(order)}
    t = t.with_columns(pl.col('inchikey14').replace_strict(mid).alias('molecule_id'), ('S' + pl.col('row').cast(pl.Utf8)).alias('spectrum_id')).sort(['molecule_id', 'row'])
    lab = t.group_by('molecule_id', maintain_order=True).agg(pl.col('inchikey14').first().alias('inchikey14_raw'), pl.col('normalized_smiles').first().alias('smiles_truth'), pl.len().alias('n_spectra'), pl.col('_inst').first().alias('instrument_orig'))
    lab = lab.with_columns(pl.Series('metric_key', [ch[x][1] for x in lab['smiles_truth'].to_list()], dtype=pl.Utf8), pl.Series('bucket', [B.bucket(k) for k in lab['inchikey14_raw'].to_list()]),
                           pl.Series('fpnet_v7', ['excluded' if k in excluded else 'fpval' for k in lab['inchikey14_raw'].to_list()]), pl.Series('np_score', [score[x] for x in lab['smiles_truth'].to_list()], dtype=pl.Float64))
    dup = lab.filter(pl.col('metric_key').is_duplicated() & (pl.int_range(pl.len()).over('metric_key') > 0))['molecule_id'].to_list()
    lab, t = lab.filter(~pl.col('molecule_id').is_in(dup)), t.filter(~pl.col('molecule_id').is_in(dup))
    n['dropped_second_spelling_of_a_metric_key'] = len(dup)
    for c, dt in comp.items():
        if c not in t.columns:
            t = t.with_columns(pl.lit(None, dtype=dt).alias(c))
    inst = dict(t.group_by('_inst').len().sort('len', descending=True).head(12).iter_rows())
    t = t.with_columns(pl.lit('timsTOF').alias('instrument_type'))
    test = t.select([pl.col(c).cast(dt) for c, dt in comp.items()])
    assert test['ionization_mode'].null_count() == 0 and test['precursor_mz'].null_count() == 0
    ul = pl.read_parquet(Path(__file__).resolve().parent / 'U/U_labels.parquet')
    assert dict(test.schema) == dict(comp) and lab['metric_key'].null_count() == 0
    assert all(unseen(k) and B.bucket(k) != 'HOLDOUT' for k in lab['inchikey14_raw'].to_list())
    assert not set(lab['metric_key'].to_list()) & seen_mk and not set(lab['metric_key'].to_list()) & set(ul['metric_key'].to_list())
    leak = [c for c in test.columns if any(x in c.lower() for x in ('smiles', 'inchi', 'formula'))]
    assert all(test[c].null_count() == test.height for c in leak), leak
    test.write_parquet(out / 'V_test.parquet')
    lab.write_parquet(out / 'V_labels.parquet')
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    rec = {'set': 'V', 'rule': __doc__.strip().splitlines()[0], 'salt': SALT, 'funnel': n, 'molecules': lab.height, 'spectra': test.height, 'metric_keys': lab['metric_key'].n_unique(),
           'per_fpnet_status': dict(lab.group_by('fpnet_v7').len().iter_rows()), 'spectra_per_molecule': dict(lab.group_by('n_spectra').len().sort('n_spectra').iter_rows()),
           'adducts': dict(test.group_by('adduct').len().sort('len', descending=True).iter_rows()), 'instruments_orig': inst, 'instrument_type_in_test_file': sorted(test['instrument_type'].unique().to_list()),
           'abs_ppm_median': round(float(t['_ppm'].abs().median()), 2), 'np_score_median': round(float(lab['np_score'].median()), 2),
           'sha256': {p: sha(out / p) for p in ('V_test.parquet', 'V_labels.parquet')}, 'holdout_read': False, 'seconds': round(time.time() - t0, 1)}
    (out / 'receipt.json').write_text(json.dumps(rec, indent=1) + '\n')
    print(json.dumps(rec, indent=1))


if __name__ == '__main__':
    sys.exit(main())
