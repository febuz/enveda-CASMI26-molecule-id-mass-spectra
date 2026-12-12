#!/usr/bin/env python3
"""Z4 features (PREREG_ZOO_Z4_U_20261212.md): the zoo's A2 features and the JEV features for every pool candidate.

  shard mode:  z4_features.py --shard-in shardsU/shard_00 --work runs/.../shard_00/work --labels U/U_labels.parquet --name shard_00
  r3dev mode:  z4_features.py --r3dev zoo_20261211/inputs_prodpool --name r3dev
Both write <out>/<name>_meta.parquet, <name>_X.npy (float32, rows x 524), <name>_J.npy (float32, rows x 10) and <name>.json.

The A2 features come from the inference code of the notebook (zoo_stage10c.prepare, feature_factory_500), not from a copy. Parity
check in shard mode: the three Z3 boosters must reproduce the notebook run's zoo_scores.parquet. Polars only."""
import argparse
import json
import os
import sys
import time
from pathlib import Path

import numpy as np

JEV_TOP = 200


def spectra_of(test):
    out = {}
    for r in test.iter_rows(named=True):
        ce = r.get('collision_energy_ev')
        ce = float(ce[0]) if isinstance(ce, list) and ce and ce[0] is not None else (float(ce) if isinstance(ce, (int, float)) else None)
        out.setdefault(str(r['molecule_id']), []).append({
            'spectrum_id': str(r['spectrum_id']), 'precursor_mz': float(r['precursor_mz']), 'adduct': r['adduct'], 'ionization_mode': r['ionization_mode'] or '',
            'mzs': list(r['ms2_mzs'] or []), 'ints': list(r['ms2_normalized_intensities'] or []), 'base_peak_intensity': r.get('base_peak_intensity'), 'ce': ce})
    return out


def _jev_one(job):
    """One molecule: (row numbers, values, failures). Module level, so a worker pool can run it."""
    from jev.ruleset import FEATURES, ranker_features
    rows, smiles, spectra = job
    out, cache, bad = np.full((len(rows), len(FEATURES) + 1), np.nan, np.float32), {}, 0
    for q, smi in enumerate(smiles):
        try:
            f, dem = ranker_features(smi, spectra, cache)
        except Exception:
            bad += 1
            continue
        out[q, :-1] = [f[c] for c in FEATURES]
        out[q, -1] = float(bool(dem))
    return rows, out, bad


def jev_matrix(meta, spectra, jev_dir, workers=1):
    """9 ranker features plus the demote flag for the first JEV_TOP candidates by E5; NaN elsewhere. Columns: ruleset.FEATURES + demote."""
    sys.path.insert(0, str(jev_dir))
    import multiprocessing as mp
    from jev.ruleset import FEATURES
    J = np.full((meta.height, len(FEATURES) + 1), np.nan, np.float32)
    per = {}
    for i, (mid, rk, smi, osmi) in enumerate(meta.select('molecule_id', 'rank_e5', 'cand_smiles', 'output_smiles').iter_rows()):
        if rk <= JEV_TOP:
            per.setdefault(str(mid), ([], []))
            per[str(mid)][0].append(i)
            per[str(mid)][1].append(osmi or smi)
    jobs = [(rows, smiles, spectra[mid]) for mid, (rows, smiles) in per.items()]
    n = 0
    with mp.get_context('spawn').Pool(max(1, workers), initializer=sys.path.insert, initargs=(0, str(jev_dir))) as pool:
        for rows, vals, bad in pool.imap_unordered(_jev_one, jobs, chunksize=1):
            J[rows] = vals
            n += bad
    return J, [*FEATURES, 'demote'], n


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--shard-in')
    ap.add_argument('--work')
    ap.add_argument('--labels')
    ap.add_argument('--r3dev')
    ap.add_argument('--name', required=True)
    ap.add_argument('--code', default='/media/knight2/claude-data/knight1/zoo_20261211/v39cp/dataset_v3')
    ap.add_argument('--jev-dir', default='/media/knight2/claude-data/knight1/testcases15k_20261212')
    ap.add_argument('--out', default='/dev/shm/testcases15k/z4')
    ap.add_argument('--workers', type=int, default=4)
    ap.add_argument('--chunk', type=int, default=40)
    a = ap.parse_args()
    os.environ.setdefault('POLARS_MAX_THREADS', str(max(2, a.workers)))
    import polars as pl
    t0 = time.time()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    sys.path.insert(0, a.code)
    import e5_contract as EC
    import feature_factory_500 as FF
    import zoo_stage10c as Z
    feats = json.loads((Path(a.code) / 'features_a2.json').read_text())['A2']
    assert len(feats) == 524
    rec = {'name': a.name, 'mode': 'r3dev' if a.r3dev else 'shard'}
    if a.r3dev:
        d = Path(a.r3dev)
        views = pl.read_parquet(d / 'views.parquet', columns=['_group', 'key', 'cls', 'fold']).rename({'_group': 'molecule_id'}).filter(pl.col('fold').is_not_null())
        lab = pl.read_parquet(d / 'labels.parquet', columns=['molecule_id', 'cand_key', 'label', 'rank_e5']).with_columns(pl.col('rank_e5').cast(pl.Int64))
        D = pl.read_parquet(d / 'e5_dump.parquet').join(views.select('molecule_id'), on='molecule_id', how='semi').join(lab, on=['molecule_id', 'cand_key'])
        truth = D.select('molecule_id', 'cand_key', 'label')
        D = D.drop('label')
        test = pl.read_parquet(d / 'dev_test.parquet').join(views.select('molecule_id'), on='molecule_id', how='semi')
        groups = views.select('molecule_id', pl.col('key').alias('metric_key'), 'cls', pl.col('fold').cast(pl.Int64))
    else:
        dump = pl.read_parquet(Path(a.work) / 'e5_dump.parquet').with_columns(pl.col('molecule_id').cast(pl.Utf8), pl.col('cand_key').cast(pl.Utf8))
        test = pl.read_parquet(Path(a.shard_in) / 'test.parquet').with_columns(pl.col('molecule_id').cast(pl.Utf8))
        D, rec['restore'] = Z.prepare(dump, EC)
        del dump
        sys.path.insert(0, a.jev_dir)
        from jev.ranker import fold_of
        L = pl.read_parquet(a.labels).join(test.select('molecule_id').unique(), on='molecule_id', how='semi')
        truth = (D.select('molecule_id', 'cand_key').join(L.select('molecule_id', 'metric_key', 'inchikey14_raw'), on='molecule_id', how='left')
                 .with_columns(((pl.col('cand_key') == pl.col('metric_key')) | (pl.col('cand_key') == pl.col('inchikey14_raw'))).cast(pl.Int8).alias('label'))
                 .select('molecule_id', 'cand_key', 'label'))
        groups = L.select('molecule_id', 'metric_key').with_columns(pl.lit('U').alias('cls'), pl.Series('fold', [fold_of(k) for k in L['metric_key'].to_list()], dtype=pl.Int64))
    metas, Xs = [], []
    for meta, X in Z.feature_chunks(D, test, FF, feats, a.workers, a.chunk):
        metas.append(meta)
        Xs.append(X)
    meta, X = pl.concat(metas), np.vstack(Xs)
    del metas, Xs, D
    assert X.shape == (meta.height, 524)
    meta = meta.with_row_index('_i').join(truth, on=['molecule_id', 'cand_key'], how='left').join(groups, on='molecule_id', how='left').sort('_i').drop('_i')
    assert meta.height == X.shape[0] and meta['label'].null_count() == 0 and meta['fold'].null_count() == 0
    rec.update(rows=meta.height, molecules=meta['molecule_id'].n_unique(), truth_in_pool=int(meta.group_by('molecule_id').agg(pl.col('label').max())['label'].sum()))
    if not a.r3dev:                                       # parity with the notebook run
        import xgboost as xgb
        bs = Z.load_boosters(sorted(Path(a.code).glob('A2_final_seed*.json')), 'cpu')
        s = np.mean([b.predict(xgb.DMatrix(X, missing=np.nan)) for b in bs], axis=0).astype(np.float64)
        z = pl.read_parquet(Path(a.work) / 'zoo/zoo_scores.parquet').select(pl.col('molecule_id').cast(pl.Utf8), pl.col('cand_key').cast(pl.Utf8), 'zoo_score')
        j = meta.select('molecule_id', 'cand_key').with_columns(pl.Series('mine', s)).join(z, on=['molecule_id', 'cand_key'], how='inner')
        dif = float((j['mine'] - j['zoo_score']).abs().max())
        rec['parity'] = {'rows_matched': j.height, 'rows_notebook': z.height, 'max_abs_diff': dif}
        assert j.height == z.height == meta.height and dif < 1e-4, rec['parity']
        meta = meta.with_columns(pl.Series('z3', s.astype(np.float32)))
    t1 = time.time()
    J, names, bad = jev_matrix(meta, spectra_of(test), a.jev_dir, a.workers)
    rec.update(jev_columns=names, jev_failed=bad, jev_seconds=round(time.time() - t1, 1), jev_rows=int(np.isfinite(J[:, 0]).sum()))
    np.save(out / f'{a.name}_X.npy', X)
    np.save(out / f'{a.name}_J.npy', J)
    meta.write_parquet(out / f'{a.name}_meta.parquet')
    rec['seconds'] = round(time.time() - t0, 1)
    (out / f'{a.name}.json').write_text(json.dumps(rec, indent=1) + '\n')
    print(json.dumps(rec), flush=True)


if __name__ == '__main__':
    main()
