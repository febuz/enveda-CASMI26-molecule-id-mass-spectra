#!/bin/bash
# Smoke for channel A on GPU0 (Claude, 6 December 2026): parity vs the A4 screen's predictions, and a functional run of
# fiora_channel.py on the first 3 top-20 views per set, run twice on the same WORKDIR (second run must resume every chunk
# and write the same parquet bytes). Counts only; no label metric.
D=/media/knight2/claude-data/knight1/fiora_r3fd_20261206; C=/media/knight2/claude-data/knight1/gpu_queue_20261206/cap95.sh
cd $D && mkdir -p smoke
export CUDA_VISIBLE_DEVICES=0 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 POLARS_MAX_THREADS=8 FIORA_PAR=4 FIORA_CHUNK=40
( $C python3 -u fiora_parity_smoke.py $D/smoke/parity 240 > $D/smoke/parity.log 2>&1; echo "rc=$?" >> $D/smoke/parity.log ) &
FIORA_SMOKE=3 $C python3 -u fiora_channel.py $D/smoke/out $D/smoke/work > $D/smoke/run1.log 2>&1; echo "rc=$?" >> $D/smoke/run1.log
FIORA_SMOKE=3 $C python3 -u fiora_channel.py $D/smoke/out2 $D/smoke/work > $D/smoke/run2.log 2>&1; echo "rc=$?" >> $D/smoke/run2.log
wait
date -u +%FT%TZ > $D/smoke/ALL_DONE
