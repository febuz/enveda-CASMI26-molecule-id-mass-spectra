#!/bin/bash
# Registered L3 read (tb_eval_strata.py on best_validation_model.pt, same as tb_eval_l3_ddp_adv.sh), started when L3's
# holdout stage has ended, in parallel with its refit (Claude 07-12, owner OK). Config = gen_ddp_config.py rebuild (5th arg).
TB=/media/knight2/claude-data/knight1/trackb_20261207; Q=/media/knight2/claude-data/knight1/gpu_queue_20261206
export OMP_NUM_THREADS=8 MKL_NUM_THREADS=8
CPUS=$([ "$GPU" = 1 ] && echo "24-47,72-95" || echo "0-23,48-71")
L3=$TB/l3_ddp_adv; E=$TB/eval/arm_l3_ddp_adv
until [ -f $L3/final_model.pt ]; do sleep 120; done
echo "L3 holdout stage ended $(date -u +%FT%TZ)"
mkdir -p $E && ln -sf $L3/best_validation_model.pt $E/ && ln -sf $TB/s2_adv/bundle/validation_candidates.npz $E/
cd $TB && CAP95_NICE=0 $Q/cap95.sh taskset -c $CPUS python3 -u $TB/tb_eval_strata.py $E $TB/s2_adv/work $TB/s2_adv/kit_staged $TB/eval/strata_l3_ddp_adv.json $TB/view_l3_cfg/config.json
