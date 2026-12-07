"""Package one Track B scorer arm as a Kaggle dataset folder (Claude, 7 December 2026).

The Track B "ours" kernel (build_tb_ours.py) loads our own scorer in place of the public v80 scorer. The public cells
pick up model bundles by file name (rglob 'final_model.pt' with a sibling config.json / config_used.json, in bundle.py,
cell 7's fallback and K9 _seed_folders). So this folder uses names that none of them matches:
  tb_scorer.pt         <- ARM/final_model.pt (the deploy refit; never best_validation_model.pt)
  tb_config.json       <- ARM/config.json (the config the model class is built from)
  tb_model.py          <- ARM/model.py (kit model, adduct embedding of n_adduct_ids rows)
  tb_features.py       <- ARM/features.py (kit features, adv adduct vocabulary + competition-spelling aliases)
  tb_scorer_manifest.json: arm, sha256 of the four files, the adduct id of each of the 10 test adducts as computed by
                       tb_features.metadata (all must be > 0), config summary, training_result.json, source paths
  dataset-metadata.json: develuse/casmi26-tb-scorer-<arm> (private)
The kernel asserts every sha and every adduct id before use.
Usage (node2): python3 make_tb_scorer_dataset.py ARM_BUNDLE_DIR ARM_NAME OUTDIR
"""
import hashlib, importlib.util, json, shutil, sys
from pathlib import Path

TEST_ADDUCTS = ['[M+H]+', '[M+NH4]+', '[M-H2O+H]+', '[M-2H2O+H]+', '[M+Na]+', '[M+K]+', '[M-H]-', '[M-H2O-H]-', '[M+CH2O2-H]-', '[M+Cl]-']
FILES = {'tb_scorer.pt': 'final_model.pt', 'tb_config.json': 'config.json', 'tb_model.py': 'model.py', 'tb_features.py': 'features.py'}
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
sys.dont_write_bytecode = True   # importing tb_features.py must not leave __pycache__ in the dataset folder


def main():
    arm, name, out = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])
    assert name.replace('-', '').isalnum() and name == name.lower(), name
    assert (arm / 'training_result.json').exists(), 'arm not finished (no training_result.json)'
    out.mkdir(parents=True, exist_ok=False)
    for dst, src in FILES.items():
        shutil.copy2(arm / src, out / dst)
    spec = importlib.util.spec_from_file_location('_tb_features', out / 'tb_features.py')
    feat = importlib.util.module_from_spec(spec); spec.loader.exec_module(feat)
    ids = {a: int(feat.metadata(300.0, a, '', 20.0)[1]) for a in TEST_ADDUCTS}
    assert all(i > 0 for i in ids.values()), ids
    assert len(set(ids.values())) == len(ids), ids   # no two test adducts share an id
    cfg = json.loads((out / 'tb_config.json').read_text())
    assert max(ids.values()) < cfg.get('n_adduct_ids', 11), (ids, cfg.get('n_adduct_ids'))
    man = {
        'arm': name, 'dataset': f'develuse/casmi26-tb-scorer-{name}', 'builder': 'claude', 'track': 'B',
        'sha256': {f: sha(out / f) for f in FILES}, 'adduct_ids': ids, 'n_adduct_ids': cfg.get('n_adduct_ids'),
        'config': {k: cfg.get(k) for k in ('width', 'layers', 'heads', 'embedding', 'fp_bits', 'max_peaks', 'min_peaks', 'temperature',
                                           'fp_score_weight', 'seed', 'trackb_variant', 'lr', 'epochs')},
        'training_result': json.loads((arm / 'training_result.json').read_text()),
        'source': {'arm_dir': str(arm.resolve()), 'files': {d: s for d, s in FILES.items()}},
        'deploy_checkpoint': 'final_model.pt (refit on all identities for best_epoch epochs); its holdout read is the registered read of best_validation_model.pt',
        'licence_note': 'model.py/features.py derive from sanpier/casmi-spectrum-model-v1 (Apache-2.0); weights trained by us on the competition train data',
    }
    (out / 'tb_scorer_manifest.json').write_text(json.dumps(man, indent=2) + '\n')
    (out / 'dataset-metadata.json').write_text(json.dumps({
        'title': f'casmi26-tb-scorer-{name}', 'id': f'develuse/casmi26-tb-scorer-{name}', 'licenses': [{'name': 'other'}],
        'description': f'Track B scorer arm {name} (Claude, CASMI26): kit-architecture spectrum-structure scorer, files renamed tb_* so '
                       'that public bundle discovery never picks it up. See tb_scorer_manifest.json.'}, indent=2) + '\n')
    print(json.dumps({'out': str(out), 'sha256': man['sha256'], 'adduct_ids': ids}))


if __name__ == '__main__':
    main()
