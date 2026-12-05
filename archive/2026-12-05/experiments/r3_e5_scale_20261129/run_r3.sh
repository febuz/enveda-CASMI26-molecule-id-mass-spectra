#!/usr/bin/env bash
# R3 runner on node2 (Claude, 29-11). Stages: parity | panels | retrain. Each stage is explicit; the panels stage refuses without a parity pass.
set -euo pipefail
R=/mnt/pmem1/casmi26/runs/r3; C=$R/code; D=/mnt/pmem1/casmi26/runs/s1v7/data
export PYTHONPATH=$R/src:$C PYTHONUNBUFFERED=1 CUDA_VISIBLE_DEVICES= OMP_NUM_THREADS=8 MKL_NUM_THREADS=8 POLARS_MAX_THREADS=16
case "${1:-}" in
  parity)
    cd $R/src && nice -n 19 python3 $C/r3_parity_freshdev.py --n "${2:-24}" ;;
  panels)
    python3 -c "import json,sys,os; r=json.load(open('$R/parity/parity_report.json')); ok=r['pass'] or (os.path.exists('$R/parity/parity_accept.json') and json.load(open('$R/parity/parity_accept.json'))['accepted'] and r['only_new']==0 and r['only_old']==0); sys.exit(0 if ok else 'parity not passed')"
    cd $C && python3 worker_r3_panels_node2.py --nparts "${2:-8}" ;;
  retrain)
    cd $R/src && nice -n 15 python3 $C/r3_e5_retrain.py \
      --rankers $D/casmi26-audit-v4-analysis --h2e $D/casmi26-h2e-rkfix --h2g $D/casmi26-h2g-regularized-ranker \
      --engine $D/casmi26-fragment-ablation-and-audit/fragment_ablation/experimental_ranker.txt \
      --pop $D/casmi26-own-prior-fast/out/own_pool_popularity.csv --popfull $D/casmi26-own-prior-fast/out/own_pool_popularity.parquet \
      --qnp $D/casmi26-quantized-np-library --train_pq /home/knight2/casmi26/data/train.parquet \
      --freshdev_tar /mnt/pmem1/casmi26/data/panels_FRESHDEV.tar.gz \
      --v6_dir $D/casmi26-v24-fpnet-v6-highres-gpu/out --n128_dir $D/casmi26-v24-fpnet-n128-inst-gpu/out --v7_dir /home/knight2/casmi26/runs/fpnet_v7/out \
      --manifest $R/r3_manifest.parquet --out $R/${OUT:-retrain} ${MODEARG:-} $(for p in $R/panels/p*; do [ -f $p/.done ] && echo --r3-panels $p; done) ;;
  *) echo "usage: run_r3.sh parity [N] | panels [NPARTS] | retrain"; exit 2 ;;
esac
