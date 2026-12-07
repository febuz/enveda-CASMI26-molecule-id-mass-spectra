#!/bin/bash
# Registered stratified read (PREREG_TRACKB.md) for arm s1b_v80_ts2 (Claude 07-12). Runs after the arm's training in the same lane.
TB=/media/knight2/claude-data/knight1/trackb_20261207; Q=/media/knight2/claude-data/knight1/gpu_queue_20261206
[ -f $TB/s1b_v80_ts2/bundle/best_validation_model.pt ] || { echo "no checkpoint for s1b_v80_ts2"; exit 3; }

mkdir -p $TB/eval && cd $TB && CAP95_NICE=0 $Q/cap95.sh python3 -u $TB/tb_eval_strata.py $TB/s1b_v80_ts2/bundle $TB/s1_v80/work $TB/s1b_v80_ts2/kit_staged $TB/eval/strata_s1b_v80_ts2.json
