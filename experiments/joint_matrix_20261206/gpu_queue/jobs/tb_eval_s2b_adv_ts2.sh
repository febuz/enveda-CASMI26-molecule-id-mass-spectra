#!/bin/bash
# Registered stratified read (PREREG_TRACKB.md) for arm s2b_adv_ts2 (Claude 07-12). Runs after the arm's training in the same lane.
TB=/media/knight2/claude-data/knight1/trackb_20261207; Q=/media/knight2/claude-data/knight1/gpu_queue_20261206
[ -f $TB/s2b_adv_ts2/bundle/best_validation_model.pt ] || { echo "no checkpoint for s2b_adv_ts2"; exit 3; }

CPUS=$([ "$GPU" = 1 ] && echo "24-47,72-95" || echo "0-23,48-71")
mkdir -p $TB/eval && cd $TB && CAP95_NICE=0 $Q/cap95.sh taskset -c $CPUS python3 -u $TB/tb_eval_strata.py $TB/s2b_adv_ts2/bundle $TB/s2_adv/work $TB/s2b_adv_ts2/kit_staged $TB/eval/strata_s2b_adv_ts2.json
