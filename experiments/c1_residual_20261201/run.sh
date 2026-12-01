#!/usr/bin/env bash
# Run from this directory on node2; choose a NEW output directory for each replay.
set -euo pipefail
if [[ $# != 1 ]]; then
  echo 'Usage: bash run.sh /mnt/pmem1/casmi26/runs/c1_replay_NEW' >&2
  exit 2
fi
task_run_dir="$1"
mkdir -p "$task_run_dir"
export CUDA_VISIBLE_DEVICES=''
export OMP_NUM_THREADS=8 OPENBLAS_NUM_THREADS=8 POLARS_MAX_THREADS=8
export PYTHONPATH=/mnt/pmem1/casmi26/runs/r3/src:/mnt/pmem1/casmi26/runs/r3/code
python3 -m unittest discover -v 2>&1 | tee "$task_run_dir/tests.log"
python3 numeric_parity.py --out "$task_run_dir/cpu_parity.json" 2>&1 | tee "$task_run_dir/parity.log"
nice -n 19 python3 -u prepare.py --out "$task_run_dir/prepared" 2>&1 | tee "$task_run_dir/prepare.log"
nice -n 19 python3 -u train.py --prepared "$task_run_dir/prepared" --out "$task_run_dir/model" 2>&1 | tee "$task_run_dir/train.log"
nice -n 19 python3 -u evaluate_increment.py --prepared "$task_run_dir/prepared" --parent "$task_run_dir/model" --out "$task_run_dir/increment_model" 2>&1 | tee "$task_run_dir/increment.log"
