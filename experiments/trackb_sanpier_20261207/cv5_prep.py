"""CV5 folds and fold work dirs for the Track B L2_tims training (Claude, 8 December 2026; PREREG_TRACKB.md addendum 11:35 UTC).

* Metric key per molecule: keyjoin_e180x.keys (InChIKey-14 after RemoveStereochemistry + canonical tautomer, RDKit
  2026.03.3); an unparsed SMILES falls back to the kit key.
* fold = int(sha256(SALT + metric14), 16) % 5, so one metric key never spans two folds (asserted).
* Per fold k, OUT/fold{k}/work holds symlinks to the large, split-independent files of SRC_WORK and rewritten
  molecules.parquet / spectra.parquet in which ONLY `split` differs (validation = fold k), asserted column by column.
* OUT/fold{k}/validation_candidates.npz by the kit's own candidate_sets (truth + hard pool, first 1,000 validation ids),
  computed through the kit's Data loader on the fold dir, which also checks that the kit sees exactly fold k as validation.
* OUT/cv5_folds.parquet (mol_idx, key, metric14, fold, orig_split, t_identity) and OUT/cv5_summary.json.
Usage: python3 cv5_prep.py SRC_WORK OUT_DIR WORKERS CONFIG_JSON KIT_STAGED
"""
import hashlib, json, os, sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import polars as pl

from keyjoin_e180x import keys   # the exact metric-key function of the K13/E180X and IK14 checks
from tb_finetune import TEST_ADDUCTS

K = 5
SALT = 'casmi26-cv5-20261208|'
LINKS = ('peaks.bin', 'metadata.bin', 'fingerprints.npy', 'data_audit.json', 'trackb_spectrum_meta.parquet')


def fold_of(m):
    return int(hashlib.sha256((SALT + m).encode()).hexdigest(), 16) % K


def main():
    src, out, workers, cfg_path, staged = Path(sys.argv[1]), Path(sys.argv[2]), int(sys.argv[3]), Path(sys.argv[4]), Path(sys.argv[5])
    mol = pl.read_parquet(src / 'molecules.parquet'); spec = pl.read_parquet(src / 'spectra.parquet')
    assert not [c for c in mol.columns + spec.columns if c.startswith('__index')], 'stored pandas index column'
    assert mol['key'].n_unique() == mol.height
    smiles = mol['smiles'].to_list()
    with Pool(workers) as p:
        km = {s: mk for s, raw, mk in p.imap_unordered(keys, sorted(set(smiles)), chunksize=200)}
    m14 = [km[s] or k for s, k in zip(smiles, mol['key'].to_list())]
    fold = np.array([fold_of(m) for m in m14], np.int8)
    man = mol.select('key').with_columns(pl.Series('metric14', m14), pl.Series('fold', fold), mol['split'].alias('orig_split')).with_row_index('mol_idx')
    span = man.group_by('metric14').agg(pl.col('fold').n_unique().alias('nf'), pl.len().alias('n'))
    assert span['nf'].max() == 1, 'a metric key spans two folds'
    sm = pl.read_parquet(src / 'trackb_spectrum_meta.parquet', columns=['adduct', 'instrument']); assert sm.height == spec.height
    tq = ((sm['instrument'] == 'timsTOF') & sm['adduct'].is_in(TEST_ADDUCTS)).fill_null(False).to_numpy() & (spec['source'].to_numpy() == 0)
    t_id = np.zeros(mol.height, bool); t_id[spec['mol_idx'].to_numpy()[tq]] = True
    man = man.with_columns(pl.Series('t_identity', t_id))
    out.mkdir(parents=True, exist_ok=True); man.write_parquet(out / 'cv5_folds.parquet')
    sp_fold = fold[spec['mol_idx'].to_numpy()]

    sys.path.insert(0, str(staged)); import train as KIT   # noqa: E402 - the kit's own loader and candidate rule
    cfg = json.loads(cfg_path.read_text())
    summary = dict(salt=SALT, k=K, molecules=mol.height, spectra=spec.height, unparsed=sum(1 for s in smiles if not km[s]),
                   metric_keys=span.height, metric_keys_with_several_kit_keys=int((span['n'] > 1).sum()), folds={})
    for k in range(K):
        d = out / f'fold{k}' / 'work'; d.mkdir(parents=True, exist_ok=True)
        for f in LINKS:
            (d / f).unlink(missing_ok=True); os.symlink(src / f, d / f)
        mk = mol.with_columns(pl.Series('split', np.where(fold == k, 'validation', 'train')).cast(mol['split'].dtype))
        sk = spec.with_columns(pl.Series('split', np.where(sp_fold == k, 'validation', 'train')).cast(spec['split'].dtype))
        assert mk.columns == mol.columns and sk.columns == spec.columns
        assert mk.drop('split').equals(mol.drop('split')) and sk.drop('split').equals(spec.drop('split'))
        mk.write_parquet(d / 'molecules.parquet'); sk.write_parquet(d / 'spectra.parquet')
        c = dict(cfg, work=str(d)); data = KIT.Data(c)   # the kit must see exactly fold k as validation
        assert np.array_equal(np.sort(data.val), np.flatnonzero(fold == k)) and len(data.train) + len(data.val) == mol.height
        assert len(data.spec) == spec.height and np.array_equal(data.spec.index.to_numpy(), np.arange(spec.height))
        cand = KIT.candidate_sets(data, c)
        np.savez_compressed(out / f'fold{k}' / 'validation_candidates.npz', **{str(i): v for i, v in cand.items()})
        v = fold == k
        summary['folds'][k] = dict(identities=int(v.sum()), t_identities=int((v & t_id).sum()), spectra=int((sp_fold == k).sum()),
                                   competition_spectra=int(((sp_fold == k) & (spec['source'].to_numpy() == 0)).sum()),
                                   orig_validation_in_fold=int((v & (man['orig_split'] == 'validation').to_numpy()).sum()),
                                   kit_candidate_identities=len(cand),
                                   sha256={f: hashlib.sha256((d / f).read_bytes()).hexdigest() for f in ('molecules.parquet', 'spectra.parquet')})
        print('FOLD', k, json.dumps(summary['folds'][k]), flush=True)
    summary['t_identities'] = int(t_id.sum())
    (out / 'cv5_summary.json').write_text(json.dumps(summary, indent=2)); print('CV5_PREP_DONE', json.dumps({k: v for k, v in summary.items() if k != 'folds'}))


if __name__ == '__main__':
    main()
