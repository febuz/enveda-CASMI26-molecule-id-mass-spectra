#!/bin/bash
# Registered read (PREREG_TRACKB.md, L-family addendum) for l_ddp_adv_s2 (Claude 07-12).
TB=/media/knight2/claude-data/knight1/trackb_20261207; Q=/media/knight2/claude-data/knight1/gpu_queue_20261206
[ -f $TB/l_ddp_adv_s2/best_validation_model.pt ] || { echo "no checkpoint for l_ddp_adv_s2"; exit 3; }
[ -f $TB/l_ddp_adv_s2/validation_candidates.npz ] || cp $TB/s2_adv/bundle/validation_candidates.npz $TB/l_ddp_adv_s2/
cd $TB && CAP95_NICE=0 $Q/cap95.sh python3 -u $TB/tb_eval_strata.py $TB/l_ddp_adv_s2 $TB/s2_adv/work $TB/s2_adv/kit_staged $TB/eval/strata_l_ddp_adv_s2.json
