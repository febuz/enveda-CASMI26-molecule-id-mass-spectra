"""Smoke test of the Track B "ours" load path outside Kaggle (Claude, 7 December 2026). Not an evaluation.

Runs the public kernel's own neural_scores.py (decoded module, passed as NEURAL_SCORES_PY) on a dataset folder built by
make_tb_scorer_dataset.py, assembled exactly as the kernel's _tb_own_bundle does (tb_* -> model.py, features.py,
config.json, final_model.pt). Input: a few competition train molecules with timsTOF spectra in the four remapped test
adducts, each with its true structure plus 9 other train structures as candidates. Checks: the module loads our
model/features/config, every molecule is scored (neural_ok), scores are finite, and it prints the true structure's rank
(the molecules may be training identities of the arm, so the ranks say nothing about quality).
Usage: python3 smoke_tb_own_scorer.py NEURAL_SCORES_PY DATASET_DIR WORKDIR
"""
import hashlib, json, shutil, subprocess, sys
from pathlib import Path

import numpy as np
import polars as pl

TRAIN = '/home/knight2/casmi26/data/train.parquet'
A = ['[M+CH2O2-H]-', '[M-H2O+H]+', '[M-2H2O+H]+', '[M-H2O-H]-']


def main():
    ns, ds, work = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    man = json.loads((ds / 'tb_scorer_manifest.json').read_text())
    b = work / 'tb_own_bundle'; b.mkdir(parents=True, exist_ok=True)
    for s, d in (('tb_model.py', 'model.py'), ('tb_features.py', 'features.py'), ('tb_config.json', 'config.json'), ('tb_scorer.pt', 'final_model.pt')):
        assert hashlib.sha256((ds / s).read_bytes()).hexdigest() == man['sha256'][s], s
        shutil.copy2(ds / s, b / d)
    tr = pl.scan_parquet(TRAIN).filter((pl.col('instrument_type') == 'timsTOF') & pl.col('adduct').is_in(A)).select(
        'normalized_smiles', 'adduct', 'ionization_mode', 'precursor_mz', 'collision_energy_ev', 'ms2_mzs', 'ms2_normalized_intensities').collect()
    rng = np.random.default_rng(20261207)
    smis = tr['normalized_smiles'].cast(pl.String).unique().sort().to_list()
    pick = []
    for a in A:   # 3 molecules per remapped adduct
        s_a = tr.filter(pl.col('adduct') == a)['normalized_smiles'].cast(pl.String).unique().sort().to_list()
        pick += list(rng.choice(s_a, min(3, len(s_a)), replace=False))
    ev, q = [], []
    for k, s in enumerate(dict.fromkeys(pick)):
        mid = f'm{k}'; others = [x for x in rng.choice(smis, 12, replace=False) if x != s][:9]
        ev += [dict(molecule_id=mid, smiles=c, baseline_rank=r + 1, processed=True) for r, c in enumerate([s] + others)]
        g = tr.filter(pl.col('normalized_smiles').cast(pl.String) == s).head(4)
        q.append(g.drop('normalized_smiles').with_columns(pl.lit(mid).alias('molecule_id')))
    q = pl.concat(q)
    pl.DataFrame(ev).write_parquet(work / 'evidence.parquet'); q.write_parquet(work / 'queries.parquet')
    out = work / 'neural_out.parquet'
    subprocess.run([sys.executable, str(ns), str(b), 'final_model.pt', str(work / 'evidence.parquet'), str(work / 'queries.parquet'),
                    str(out), 'cpu'], check=True)
    r = pl.read_parquet(out)
    assert r['neural_ok'].all(), r.filter(~pl.col('neural_ok'))
    assert np.isfinite(r['neural_score'].to_numpy()).all()
    ranks = r.group_by('molecule_id', maintain_order=True).agg(
        (pl.col('neural_score') > pl.col('neural_score').filter(pl.col('baseline_rank') == 1).first()).sum().alias('above'))
    qa = q.group_by('molecule_id', maintain_order=True).agg(pl.col('adduct').first())
    print(json.dumps({'arm': man['arm'], 'molecules': r['molecule_id'].n_unique(), 'rows': r.height, 'neural_ok': True,
                      'true_rank': dict(zip(ranks['molecule_id'], (ranks['above'] + 1).to_list())),
                      'adducts': dict(zip(qa['molecule_id'], qa['adduct']))}))


if __name__ == '__main__':
    main()
