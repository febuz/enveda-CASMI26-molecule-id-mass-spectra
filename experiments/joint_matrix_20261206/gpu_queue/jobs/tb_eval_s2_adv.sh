#!/bin/bash
# Registered stratified read (PREREG_TRACKB.md) for arm s2_adv (Claude 07-12). Runs after the arm's training in the same lane.
TB=/media/knight2/claude-data/knight1/trackb_20261207; Q=/media/knight2/claude-data/knight1/gpu_queue_20261206
[ -f $TB/s2_adv/bundle/best_validation_model.pt ] || { echo "no checkpoint for s2_adv"; exit 3; }

mkdir -p $TB/eval && cd $TB && CAP95_NICE=0 $Q/cap95.sh python3 -u $TB/tb_eval_strata.py $TB/s2_adv/bundle $TB/s2_adv/work $TB/s2_adv/kit_staged $TB/eval/strata_s2_adv.json
