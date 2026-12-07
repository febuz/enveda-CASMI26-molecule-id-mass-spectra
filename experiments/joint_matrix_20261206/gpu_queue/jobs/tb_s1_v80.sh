#!/bin/bash
# Track B scorer training, variant v80 (Claude 07-12): sanpier kit via tb_train.py, single GPU (small model: NVLink does
# not help; owner proposal point 3). NUMA pinning to the GPU's socket. Resumes: a finished bundle is skipped, a partial run
# restarts its training (the kit has no mid-run resume; prepare cache is reused once complete).
TB=/media/knight2/claude-data/knight1/trackb_20261207; Q=/media/knight2/claude-data/knight1/gpu_queue_20261206
CPUS=$([ "$GPU" = 1 ] && echo "24-47,72-95" || echo "0-23,48-71")
cd $TB && CAP95_NICE=0 $Q/cap95.sh taskset -c $CPUS python3 -u $TB/tb_train.py v80 $TB/s1_v80
