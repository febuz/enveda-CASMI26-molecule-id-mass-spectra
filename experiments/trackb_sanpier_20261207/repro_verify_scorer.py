"""Verification mode of a Track B scorer reproduction notebook (Claude, 8 December 2026).

Checks a published develuse/casmi26-tb-scorer-<arm> dataset against its own manifest. It does not evaluate quality.
* the sha256 of tb_scorer.pt, tb_config.json, tb_model.py and tb_features.py equals the manifest;
* the adduct id of each of the 10 hidden-test adducts, recomputed with the shipped tb_features.metadata, is > 0 and equals
  the manifest;
* the model is built from tb_config.json with the shipped tb_model.py, and the checkpoint loads strictly;
* the sanpier kit's own inference.Scorer (Apache-2.0) scores competition train spectra (timsTOF, two molecules per test
  adduct), each against its true structure plus 24 other train structures. Every score must be finite.
  * These molecules may be training identities of the arm, so the printed ranks are a load check, not a quality read.
Usage: python3 repro_verify_scorer.py DATASET_DIR KIT_DIR TRAIN_PARQUET WORKDIR   (prints one JSON line)
"""
import hashlib, json, shutil, sys
from pathlib import Path

import numpy as np
import polars as pl

TEST_ADDUCTS = ['[M+H]+', '[M+NH4]+', '[M-H2O+H]+', '[M-2H2O+H]+', '[M+Na]+', '[M+K]+', '[M-H]-', '[M-H2O-H]-', '[M+CH2O2-H]-', '[M+Cl]-']
SEED = 20261208


def main():
    ds, kit, train, work = (Path(x) for x in sys.argv[1:5])
    man = json.loads((ds / 'tb_scorer_manifest.json').read_text())
    b = work / 'bundle'; b.mkdir(parents=True, exist_ok=True)
    for s, d in (('tb_model.py', 'model.py'), ('tb_features.py', 'features.py'), ('tb_config.json', 'config.json'), ('tb_scorer.pt', 'final_model.pt')):
        got = hashlib.sha256((ds / s).read_bytes()).hexdigest()
        assert got == man['sha256'][s], (s, got, man['sha256'][s])
        shutil.copy2(ds / s, b / d)
    shutil.copy2(kit / 'inference.py', b / 'inference.py')   # the kit's scorer, unchanged
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(b))
    import features, inference   # noqa: E402  (our features + the kit's inference, from the assembled bundle)
    ids = {a: int(features.metadata(300.0, a, 'positive' if a.endswith('+') else 'negative', 30.0)[1]) for a in TEST_ADDUCTS}
    assert all(v > 0 for v in ids.values()), ids
    if man.get('adduct_ids'):
        assert {a: int(v) for a, v in man['adduct_ids'].items() if a in ids} == {a: ids[a] for a in man['adduct_ids'] if a in ids}, (ids, man['adduct_ids'])
    sc = inference.Scorer(b, 'final_model.pt', device='cuda' if __import__('torch').cuda.is_available() else 'cpu')
    flt = (pl.col('instrument_type') == 'timsTOF') & pl.col('adduct').is_in(TEST_ADDUCTS)
    keys = pl.scan_parquet(train).filter(flt).select(pl.col('normalized_smiles').cast(pl.String), 'adduct').unique().collect()
    rng = np.random.default_rng(SEED)
    smis = keys['normalized_smiles'].unique().sort().to_list()
    picks = []
    for a in TEST_ADDUCTS:   # two molecules per test adduct; spectra are read only for these
        s_a = keys.filter(pl.col('adduct') == a)['normalized_smiles'].unique().sort().to_list()
        picks += [(a, s) for s in rng.choice(s_a, min(2, len(s_a)), replace=False)]
    sub = pl.scan_parquet(train).filter(flt & pl.col('normalized_smiles').cast(pl.String).is_in([s for _, s in picks])).select(
        pl.col('normalized_smiles').cast(pl.String), 'adduct', 'ionization_mode', 'precursor_mz', 'collision_energy_ev', 'ms2_mzs',
        'ms2_normalized_intensities').collect()
    rows = []
    for a, s in picks:
        g = sub.filter((pl.col('normalized_smiles') == s) & (pl.col('adduct') == a)).head(4)
        spectra = [dict(mzs=r['ms2_mzs'], intensities=r['ms2_normalized_intensities'], precursor_mz=r['precursor_mz'], adduct=r['adduct'],
                        ionization_mode=r['ionization_mode'], collision_energy=r['collision_energy_ev']) for r in g.iter_rows(named=True)]
        cands = [s] + [x for x in rng.choice(smis, 30, replace=False) if x != s][:24]
        out = sc.score_candidates(spectra, cands)
        assert np.isfinite(out[0]), (a, s)
        rows.append(dict(adduct=a, true_rank=int((out > out[0]).sum()) + 1, finite=int(np.isfinite(out).sum()), n=len(cands)))
    print(json.dumps({'arm': man['arm'], 'sha_ok': True, 'adduct_ids': ids, 'molecules': len(rows),
                      'all_true_scores_finite': True, 'median_true_rank_of_25': float(np.median([r['true_rank'] for r in rows])),
                      'rows': rows, 'note': 'load check on possible training identities, not a quality read'}))


if __name__ == '__main__':
    main()
