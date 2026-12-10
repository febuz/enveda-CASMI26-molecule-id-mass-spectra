#!/bin/bash
# 5mart: after the E6 GPU run, package E6, create the Kaggle dataset, build Safe-5mart + RiskOn-5mart, kernel folders (CPU),
# source-policy check. Does NOT claim or push (that follows an explicit check of the E6 result). Claude, 10-12-2026.
set -euo pipefail
REPO=/Users/develuse/Kaggle/CASMI/worktrees/claude-verbeteringen-20261209
F=$REPO/experiments/five_mart_20261210
S=/private/tmp/claude-501/-Users-develuse/1ea748ad-32b0-4b20-811e-fbe9a7d250b1/scratchpad/fivemart_push
K=/media/knight2/claude-data/knight1/five_mart_20261210
RUN=${RUN:-e6_gpu_run2}
rm -rf $S; mkdir -p $S/run $S/e6ds $S/nb
scp -o ConnectTimeout=40 -q node2:$K/$RUN/e6_model.json node2:$K/$RUN/e6_features.json node2:$K/$RUN/e6_gpu_result.json $S/run/
scp -o ConnectTimeout=40 -q node2:$K/e6_dataset/wheels/xgboost_cpu-3.0.0-py3-none-manylinux_2_28_x86_64.whl $S/
python3 $F/package_e6_dataset.py --run $S/run --wheel $S/xgboost_cpu-3.0.0-py3-none-manylinux_2_28_x86_64.whl \
  --factory $REPO/experiments/features500_20261210/feature_factory_500.py --out $S/e6ds --engine 'native xgboost rank:ndcg on GPU (Optuna on R3TRAIN, cross-fit cv5)' \
  --result $S/run/e6_gpu_result.json | tee $S/package.json
E6SHA=$(python3 -c "import json; print(json.load(open('$S/package.json'))['e6_model_sha256'])")
ALPHA=$(python3 -c "import json; print(json.load(open('$S/run/e6_features.json'))['alpha'])")
echo "E6SHA=$E6SHA ALPHA=$ALPHA"
/usr/local/bin/python3 - <<EOF
from kaggle.api.kaggle_api_extended import KaggleApi
api = KaggleApi(); api.authenticate()
try:
    r = api.dataset_create_new('$S/e6ds', public=False, quiet=True, dir_mode='zip'); print('dataset create:', getattr(r, 'status', r), getattr(r, 'error', ''))
except Exception as e:
    print('dataset create failed:', type(e).__name__, str(e)[:200]); raise
EOF
RC=/Users/develuse/Kaggle/CASMI/CASMI2026_wt_claude/experiments/finalists_20261208/kaggle/finalist-2-riskon-rc9-10/notebook.ipynb
MAX=$REPO/experiments/finalists_20261208/kaggle/finalist-1-safe-max/finalist-1-safe-max.ipynb
CAT=69a57d511825ccca39edbe285f7899393894d0f4d8051f2d23d33e34ca35bfb6
EVID="Own E6 ranker (5mart): native xgboost rank:ndcg trained on fold-safe R3 panels (develuse/casmi26-e5full-foldsafe from competition train.parquet; FPNet foldsafe-v5); cv5 metric14 cross-fit; e6_gpu_result.json in the dataset; no test data, no NIST, no third-party weights"
for P in safe riskon; do
  python3 $F/build_5mart.py --profile $P --max $MAX --rc $RC --catalog-sha $CAT --e6-sha $E6SHA --e6-alpha $ALPHA --out $S/nb/$P.ipynb > $S/build_$P.json
  python3 $F/make_5mart_kernel.py --notebook $S/nb/$P.ipynb --profile $P --e6-dataset develuse/casmi26-e6-ranker-5mart --e6-evidence "$EVID" --out $F/kaggle_$P
done
python3 - <<EOF
import sys, json
sys.path.insert(0, '$REPO/experiments/final_notebook')
from source_policy import validate_sources
for P in ('safe', 'riskon'):
    md = json.load(open(f'$F/kaggle_{P}/kernel-metadata.json')); reg = json.load(open(f'$F/kaggle_{P}/source_registry.json'))
    rep = validate_sources(md['dataset_sources'] + md['kernel_sources'] + ['competition:' + c for c in md['competition_sources']], reg)
    print(P, rep['source_policy'], rep.get('track'), 'gpu', md.get('enable_gpu'))
EOF
echo prepared
