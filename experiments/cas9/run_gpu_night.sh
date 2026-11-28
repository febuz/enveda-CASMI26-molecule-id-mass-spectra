#!/bin/bash
# Claude 28-11 (owner: GPUs to work now, no need to wait for the submission result; use the RAM): one RAM prep cache in /dev/shm,
# then 4 concurrent runs: A6000 = CAS9-300M + Pad57-T BiEnc; A5000 = CAS9-30M -> CAS9-100M + Pad57-T ForwardMS2.
S=/mnt/pmem1/casmi26/src; L=/mnt/pmem1/casmi26/logs; I=/home/knight2/casmi26/runs/pad57_a6000/out
PREP_ONLY=1 CAS9_SIZE=30M P57T_INIT=$I CUDA_VISIBLE_DEVICES=1 nice -n 5 python3 -u $S/cas9_pilot.py > $L/prep_cache.log 2>&1 || { echo fail > $L/prep_cache.failed; exit 1; }
echo "prep $(date -u +%FT%TZ)" > $L/prep_cache.done
run_c() { CUDA_VISIBLE_DEVICES=$2 CAS9_SIZE=$1 P57T_INIT=$I nice -n 5 python3 -u $S/cas9_pilot.py > $L/cas9_$1.log 2>&1 && echo done > $L/cas9_$1.done || echo fail > $L/cas9_$1.failed; }
run_p() { CUDA_VISIBLE_DEVICES=$2 P57T_MODE=$1 P57T_INIT=$I nice -n 5 python3 -u $S/worker_pad57_t.py > $L/p57t_$1.log 2>&1 && echo done > $L/p57t_$1.done || echo fail > $L/p57t_$1.failed; }
( run_c 300M 0 ) & ( run_p bienc 0 ) & ( run_c 30M 1; run_c 100M 1 ) & ( run_p fwd 1 ) & wait
echo "end $(date -u +%FT%TZ)" > $L/gpu_night.finished
