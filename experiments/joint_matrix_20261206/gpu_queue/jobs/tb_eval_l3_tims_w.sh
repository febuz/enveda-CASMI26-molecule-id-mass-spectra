#!/bin/bash
# Registered l3_tims read (same as tb_eval_l3_tims.sh), started when the l3_tims HOLDOUT stage has ended (Claude 07-12,
# owner OK). Config = L3 rebuild (fine-tuned config differs only in training keys). Feeds TB-ours2.
TB=/media/knight2/claude-data/knight1/trackb_20261207; Q=/media/knight2/claude-data/knight1/gpu_queue_20261206
export OMP_NUM_THREADS=8 MKL_NUM_THREADS=8
CPUS=$([ "$GPU" = 1 ] && echo "24-47,72-95" || echo "0-23,48-71")
B=$TB/l3_tims/bundle; E=$TB/eval/arm_l3_tims
until [ -f $B/resume_refit.pt ] || [ -f $B/refit_history.json ] || [ -f $Q/done/tb_l3_tims_p.rc ]; do sleep 120; done
echo "l3_tims holdout stage ended $(date -u +%FT%TZ)"
mkdir -p $E && ln -sf $B/best_validation_model.pt $E/ && ln -sf $TB/s2_adv/bundle/validation_candidates.npz $E/
cd $TB && CAP95_NICE=0 $Q/cap95.sh taskset -c $CPUS python3 -u $TB/tb_eval_strata.py $E $TB/s2_adv/work $TB/l3_tims/kit_staged $TB/eval/strata_l3_tims.json $TB/view_l3_cfg/config.json
