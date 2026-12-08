#!/bin/bash
# Registered l2_tims read (same model, same script tb_eval_strata.py), started when its HOLDOUT stage has ended instead of
# after the refit (Claude 07-12, owner OK on the speed-up). bundle/config.json is written only at the end of the fine-tune,
# so the read gets the base arm's config as tb_eval_strata.py's 5th argument; a fine-tuned config differs from its base
# only in training keys (lr, epochs, patience, hours, paths), checked on l_tims vs l_ddp_adv. Feeds the 08-12 06:00Z cut-off.
TB=/media/knight2/claude-data/knight1/trackb_20261207; Q=/media/knight2/claude-data/knight1/gpu_queue_20261206
export OMP_NUM_THREADS=8 MKL_NUM_THREADS=8
CPUS=$([ "$GPU" = 1 ] && echo "24-47,72-95" || echo "0-23,48-71")
B=$TB/l2_tims/bundle; E=$TB/eval/arm_l2_tims
until [ -f $B/resume_refit.pt ] || [ -f $B/refit_history.json ] || [ -f $Q/done/tb_l2_tims.rc ]; do sleep 120; done
echo "l2_tims holdout stage ended $(date -u +%FT%TZ)"
mkdir -p $E && ln -sf $B/best_validation_model.pt $E/ && ln -sf $TB/s2_adv/bundle/validation_candidates.npz $E/
cd $TB && CAP95_NICE=0 $Q/cap95.sh taskset -c $CPUS python3 -u $TB/tb_eval_strata.py $E $TB/s2_adv/work $TB/l2_tims/kit_staged $TB/eval/strata_l2_tims.json $TB/l2_ddp_adv/config.json
