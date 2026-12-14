#!/usr/bin/env python3
"""5mart: package the chosen E6 artefact as Kaggle dataset develuse/casmi26-e6-ranker-5mart (Claude, 10-12-2026).

Files: e6_model.json (native xgboost), e6_features.json (feature order + alpha), feature_factory_500.py (the exact feature code),
wheels/xgboost_cpu-3.0.0-py3-none-manylinux_2_28_x86_64.whl (offline install; no Java/H2O needed on Kaggle), result JSON of the
cross-fit (fold-safe evaluation), README.md with provenance, MANIFEST.json (sha256 of every file).
Usage: package_e6_dataset.py --run DIR (e6_h2o_run1 or e6_run1) --wheel WHL --factory PY --out DIR --engine 'H2O XGBoost GPU' --result FILE
"""
import argparse, hashlib, json, shutil
from pathlib import Path


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--run', type=Path, required=True); ap.add_argument('--wheel', type=Path, required=True)
    ap.add_argument('--factory', type=Path, required=True); ap.add_argument('--out', type=Path, required=True); ap.add_argument('--engine', required=True)
    ap.add_argument('--result', type=Path, required=True); a = ap.parse_args(); a.out.mkdir(parents=True, exist_ok=True); (a.out / 'wheels').mkdir(exist_ok=True)
    for f in ('e6_model.json', 'e6_features.json'):
        shutil.copy(a.run / f, a.out / f)
    shutil.copy(a.factory, a.out / 'feature_factory_500.py'); shutil.copy(a.wheel, a.out / 'wheels' / a.wheel.name); shutil.copy(a.result, a.out / a.result.name)
    res = json.loads(a.result.read_text()); feats = json.loads((a.out / 'e6_features.json').read_text())
    (a.out / 'README.md').write_text(f"""# CASMI26 E6 ranker (5mart)

Own ranker for the 5mart notebooks (Claude, 10-12-2026; plan 00_PLAN_5mart.md, PREREG_5MART.md).

* **Engine:** {a.engine}. Deploy artefact: native xgboost (`e6_model.json`), loaded with the bundled xgboost-cpu 3.0.0 wheel.
* **Features:** {len(feats['features'])}, in this order (`e6_features.json`). They are the E5 columns plus the 500-feature factory
  (`feature_factory_500.py`, the same code the notebook runs), excluding expansion/coconut/nat. Those encode the R3 novel-hide
  simulation, not chemistry.
* **Training data:** fold-safe R3 panels (develuse/casmi26-e5full-foldsafe, built from competition train.parquet with
  fold-safe FPNet v5). Labels are training targets only.
* **Evaluation:** cv5 metric14 cross-fit; every R3 case is scored out-of-fold. R3DEV is reported once; see `{a.result.name}`.
* **Blend in the notebook:** alpha = {feats.get('alpha')}; the e5_unbiased channel becomes alpha·z(E6) + (1−alpha)·z(E5).
* **No test data, no NIST, no third-party weights.** Provenance: competition data → e5full panels → this model.
""")
    man = {p.relative_to(a.out).as_posix(): sha(p) for p in sorted(a.out.rglob('*')) if p.is_file() and p.name != 'MANIFEST.json'}
    (a.out / 'MANIFEST.json').write_text(json.dumps(man, indent=1))
    (a.out / 'dataset-metadata.json').write_text(json.dumps({'title': 'casmi26-e6-ranker-5mart', 'id': 'develuse/casmi26-e6-ranker-5mart', 'licenses': [{'name': 'other'}]}, indent=1))
    print(json.dumps({'files': len(man), 'e6_model_sha256': man['e6_model.json']}))


if __name__ == '__main__':
    main()
