#!/bin/bash
# Registered stratified read (PREREG_TRACKB.md) for arm l_ddp_adv (Claude 07-12). Runs after the arm's training in the same lane.
TB=/media/knight2/claude-data/knight1/trackb_20261207; Q=/media/knight2/claude-data/knight1/gpu_queue_20261206
[ -f $TB/l_ddp_adv/best_validation_model.pt ] || { echo "no checkpoint for l_ddp_adv"; exit 3; }
[ -f $TB/l_ddp_adv/validation_candidates.npz ] || cp $TB/s2_adv/bundle/validation_candidates.npz $TB/l_ddp_adv/   # same mol table + hard-pool rule as S2
mkdir -p $TB/eval && cd $TB && CAP95_NICE=0 $Q/cap95.sh python3 -u $TB/tb_eval_strata.py $TB/l_ddp_adv $TB/s2_adv/work $TB/s2_adv/kit_staged $TB/eval/strata_l_ddp_adv.json
