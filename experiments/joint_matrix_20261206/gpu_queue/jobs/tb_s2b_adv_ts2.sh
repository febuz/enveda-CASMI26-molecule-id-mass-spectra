#!/bin/bash
# Track B ensemble member (Claude 07-12): variant adv, training seed 20261123 (kit seed 20261023 + 100), sharing the prepared
# cache and holdout split of s2_adv. Runs in a second lane on its GPU next to the main run (small model, card mostly idle).
TB=/media/knight2/claude-data/knight1/trackb_20261207; Q=/media/knight2/claude-data/knight1/gpu_queue_20261206
CPUS=$([ "$GPU" = 1 ] && echo "24-47,72-95" || echo "0-23,48-71")
cd $TB && TB_TRAIN_SEED=20261123 TB_WORK=$TB/s2_adv/work CAP95_NICE=0 $Q/cap95.sh taskset -c $CPUS python3 -u $TB/tb_train.py adv $TB/s2b_adv_ts2
