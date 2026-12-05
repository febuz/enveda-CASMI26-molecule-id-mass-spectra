#!/bin/bash
# Claude 29-11: CAS9 longer training (scaling at a fixed 3-epoch budget failed: 30M > 100M > 300M -> step-limited).
# A6000: CAS9-30M 8 epochs; A5000: CAS9-100M 6 epochs. Same blind evaluation and gate as the pilot. Runs autonomously.
S=/mnt/pmem1/casmi26/src; L=/mnt/pmem1/casmi26/logs; I=/home/knight2/casmi26/runs/pad57_a6000/out
run() { CUDA_VISIBLE_DEVICES=$3 CAS9_SIZE=$1 CAS9_EPOCHS=$2 CAS9_TAG=_ep$2 P57T_INIT=$I nice -n 5 python3 -u $S/cas9_pilot.py > $L/cas9_$1_ep$2.log 2>&1 && echo done > $L/cas9_$1_ep$2.done || echo fail > $L/cas9_$1_ep$2.failed; }
( run 30M 8 0 ) & ( run 100M 6 1 ) & wait
