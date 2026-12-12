#!/bin/bash
# V39cp release on node2 (claude 0440f7, 11-12-2026): package the zoo dataset, create it on Kaggle (private), build the kernel dirs.
# Usage: release_v39cp.sh package | create | build <variant...> | push <slug>
set -euo pipefail
Z=/media/knight2/claude-data/knight1/zoo_20261211; V=$Z/v39cp; DS=develuse/casmi26-zoo-z3a2-20261211
EVID="Own zoo reranker Z3 arm A2 (xgboost 3.0.0 rank:ndcg, final refit, 3 seeds), trained on node2 only on the R3DEV replay frame inputs_prodpool (679 views with identity folds cv5, 665,504 candidate rows; arm A2 uses no R3TRAIN rows; R3 harness over the official CASMI26 train parquet with the develuse assets listed as dependencies). Features: 69 e5_dump columns + 455 feature_factory_500 columns computed at runtime; name screen pop/pc_/rep_/coconut/expansion/nat and the class-3 percentile leak screen. Preregistration PREREG_ZOO_20261211.md + PREREG_ZOO_Z3_ADDENDUM.md (sha16 cf6117e4). Code (zoo_stage10c.py, feature_factory_500.py, e5_contract.py) and booster hashes in zoo_spec.json; offline parity with the training path max abs 0. xgboost 3.0.0 CUDA wheel from PyPI (sha256 61c7e391e373b8a5)."
case "$1" in
  package)
    test -f $Z/z3_prodpool/models/A2/final_seed20261212.json || { echo "final A2 boosters not there yet"; exit 2; }
    python3 $V/code/package_zoo.py --out $V/dataset --stage-code $V/code/zoo_stage10c.py ;;
  create)
    cd $V/dataset && kaggle datasets create -p $V/dataset 2>&1 | tail -3
    for i in $(seq 1 40); do s=$(kaggle datasets status $DS 2>&1 | tail -1); echo "$(date -u +%H:%M:%SZ) status: $s"; [ "$s" = "ready" ] && break; sleep 30; done ;;
  build)
    shift; for v in "$@"; do
      case $v in locked) slug=v39cp-zoo-z3a2;; unlocked) slug=v39cq-zoo-z3a2-unlocked;; mixfilter) slug=v39cq-zoo-z3a2-mixfilter;; esac
      rm -rf $V/kernels/$slug; python3 $V/code/make_v39cp.py --base $Z/base_v39co --out $V/kernels/$slug --zoo-evidence "$EVID" \
        --registry-path experiments/zoo_20261211/kaggle/$slug/source_registry.json --variant $v
    done ;;
  push)
    kaggle kernels push -p $V/kernels/$2 --accelerator NvidiaTeslaT4 2>&1 | tail -3 ;;
esac
