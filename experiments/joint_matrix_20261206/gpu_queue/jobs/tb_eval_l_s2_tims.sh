#!/bin/bash
# Registered read for l_s2_tims on S2's candidate sets / spectra table (Claude 07-12).
TB=/media/knight2/claude-data/knight1/trackb_20261207; Q=/media/knight2/claude-data/knight1/gpu_queue_20261206; E=$TB/eval/arm_l_s2_tims
mkdir -p $E && ln -sf $TB/l_s2_tims/bundle/best_validation_model.pt $E/ && ln -sf $TB/l_s2_tims/bundle/config.json $E/ && ln -sf $TB/s2_adv/bundle/validation_candidates.npz $E/
export OMP_NUM_THREADS=8 MKL_NUM_THREADS=8   # 07-12 09:05Z: unbounded torch threads (240+) starved the DDP ranks on the same NUMA node
CPUS=$([ "$GPU" = 1 ] && echo "24-47,72-95" || echo "0-23,48-71")
cd $TB && CAP95_NICE=0 $Q/cap95.sh taskset -c $CPUS python3 -u $TB/tb_eval_strata.py $E $TB/s2_adv/work $TB/l_s2_tims/kit_staged $TB/eval/strata_l_s2_tims.json
