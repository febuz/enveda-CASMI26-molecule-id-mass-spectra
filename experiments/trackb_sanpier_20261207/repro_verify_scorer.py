"""Verification mode of a Track B scorer reproduction notebook (Claude, 8 December 2026).

Checks a published develuse/casmi26-tb-scorer-<arm> dataset against its own manifest. It does not evaluate quality.
* the sha256 of tb_scorer.pt, tb_config.json, tb_model.py and tb_features.py equals the manifest;
* the adduct id of each of the 10 hidden-test adducts, recomputed with the shipped tb_features.metadata, is > 0 and equals
  the manifest;
* the model is built from tb_config.json with the shipped tb_model.py, and the checkpoint loads strictly;
* the sanpier kit's own inference.Scorer (Apache-2.0) scores competition train spectra (timsTOF, two molecules per test
  adduct), each against its true structure plus 24 other train structures. Every score must be finite.
  * These molecules may be training identities of the arm, so the printed ranks are a load check, not a quality read.
Synthetic mode (TRAIN_PARQUET = '-'): Kaggle does not allow public notebooks with the competition as a source before the
competition ends. This mode needs no competition data. It scores fixed, seeded synthetic spectra (one per test adduct)
against 25 well-known public structures. With GOLDEN_JSON it asserts that the scores reproduce the golden scores written
on node2 (np.allclose, atol 1e-2): an exact-output reproduction check of the published checkpoint.
Usage: python3 repro_verify_scorer.py DATASET_DIR KIT_DIR TRAIN_PARQUET|- WORKDIR [GOLDEN_JSON]   (prints one JSON line)
"""
import hashlib, json, shutil, sys
from pathlib import Path

import numpy as np
import polars as pl

TEST_ADDUCTS = ['[M+H]+', '[M+NH4]+', '[M-H2O+H]+', '[M-2H2O+H]+', '[M+Na]+', '[M+K]+', '[M-H]-', '[M-H2O-H]-', '[M+CH2O2-H]-', '[M+Cl]-']
SEED = 20261208
PUBLIC_SMILES = ['CN1C=NC2=C1C(=O)N(C(=O)N2C)C', 'C1=CC(=C(C=C1C2=C(C(=O)C3=C(C=C(C=C3O2)O)O)O)O)O', 'O=C(O)C=CC1=CC=C(O)C(O)=C1',
                 'CC(=O)OC1=CC=CC=C1C(=O)O', 'C1=CC=C2C(=C1)C(=CN2)CC(C(=O)O)N', 'OC1C(O)C(OC(C1O)CO)OC1=CC=CC=C1', 'CC(C)CC1=CC=C(C=C1)C(C)C(=O)O',
                 'C1=CC(=CC=C1C=CC(=O)O)O', 'COC1=C(C=CC(=C1)C=O)O', 'C1=CC(=C(C=C1CCN)O)O', 'CC12CCC3C(C1CCC2O)CCC4=CC(=O)CCC34C',
                 'C(C1C(C(C(C(O1)O)O)O)O)O', 'C1=CC(=CC=C1O)C2=CC(=O)C3=C(C=C(C=C3O2)O)O', 'CN1CCC23C4C1CC5=C2C(=C(C=C5)O)OC3C(C=C4)O',
                 'CC(=CCC/C(=C/CO)/C)C', 'C1CCC(CC1)NC2=CC=CC=C2', 'OC(=O)CCC(=O)O', 'NC(CCC(=O)O)C(=O)O', 'CC1=C(C(=O)C2=CC=CC=C2C1=O)C/C=C(\\C)/CCCC(C)CCCC(C)CCCC(C)C',
                 'C1=CC=C(C=C1)C=CC(=O)O', 'COC1=CC(=CC(=C1O)OC)C=CC(=O)O', 'CC(C)(C)C1=CC(=C(C(=C1)C(C)(C)C)O)C', 'C1=NC2=C(N1)C(=O)NC(=N2)N',
                 'CCCCCCCCCCCCCCCC(=O)O', 'C1=CC=C(C=C1)CC(C(=O)O)N']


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
    rows, golden_out = [], {}
    if str(train) == '-':   # synthetic mode: no competition data
        rng = np.random.default_rng(SEED)
        for a in TEST_ADDUCTS:
            mz = np.sort(rng.uniform(50, 450, 40)).round(4).tolist(); it = rng.uniform(0.01, 1, 40).round(4).tolist()
            sp = [dict(mzs=mz, intensities=it, precursor_mz=460.1234, adduct=a, ionization_mode='positive' if a.endswith('+') else 'negative', collision_energy=30.0)]
            out = sc.score_candidates(sp, PUBLIC_SMILES)
            assert np.isfinite(out).all(), a
            golden_out[a] = [round(float(x), 4) for x in out]
            rows.append(dict(adduct=a, finite=int(np.isfinite(out).sum()), n=len(PUBLIC_SMILES)))
        if len(sys.argv) > 5:
            gold = json.loads(Path(sys.argv[5]).read_text())
            for a in TEST_ADDUCTS:
                assert np.allclose(golden_out[a], gold[a], atol=1e-2), (a, golden_out[a][:5], gold[a][:5])
        (work / 'golden_scores.json').write_text(json.dumps(golden_out))
        print(json.dumps({'arm': man['arm'], 'sha_ok': True, 'adduct_ids': ids, 'mode': 'synthetic', 'molecules': len(rows),
                          'all_true_scores_finite': True, 'golden_checked': len(sys.argv) > 5, 'median_true_rank_of_25': None, 'rows': rows}))
        return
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
