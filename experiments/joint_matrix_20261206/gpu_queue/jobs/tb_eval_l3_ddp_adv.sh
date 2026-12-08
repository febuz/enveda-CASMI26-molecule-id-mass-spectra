#!/bin/bash
# Registered read (PREREG_TRACKB.md, L-family addendum L3) for l3_ddp_adv (Claude 07-12).
TB=/media/knight2/claude-data/knight1/trackb_20261207; Q=/media/knight2/claude-data/knight1/gpu_queue_20261206
[ -f $TB/l3_ddp_adv/best_validation_model.pt ] || { echo "no checkpoint for l3_ddp_adv"; exit 3; }
[ -f $TB/l3_ddp_adv/validation_candidates.npz ] || cp $TB/s2_adv/bundle/validation_candidates.npz $TB/l3_ddp_adv/
export OMP_NUM_THREADS=8 MKL_NUM_THREADS=8   # 07-12 09:05Z: unbounded torch threads (240+) starved the DDP ranks on the same NUMA node
CPUS=$([ "$GPU" = 1 ] && echo "24-47,72-95" || echo "0-23,48-71")
cd $TB && CAP95_NICE=0 $Q/cap95.sh taskset -c $CPUS python3 -u $TB/tb_eval_strata.py $TB/l3_ddp_adv $TB/s2_adv/work $TB/s2_adv/kit_staged $TB/eval/strata_l3_ddp_adv.json
