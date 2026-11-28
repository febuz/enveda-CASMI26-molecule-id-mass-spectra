#!/bin/bash
# Claude 28-11: CAS9 scaling pilot. Owner: "Doe nog de submissie van vandaag voordat je aan de 4 dagen trainen begint" ->
# starts only after the flag logs/v27e_submitted.flag exists (or after 00:05 UTC on 29-11), and after Pad57-T has released the GPUs.
# GPU1 (A5000): CAS9-30M then CAS9-100M; GPU0 (A6000): CAS9-300M. The 1B run follows only if the pre-registered scaling gate passes.
S=/mnt/pmem1/casmi26/src; L=/mnt/pmem1/casmi26/logs; I=/home/knight2/casmi26/runs/pad57_a6000/out
until [ -f $L/v27e_submitted.flag ] || [ "$(date -u +%Y%m%d%H%M)" -ge 202611290005 ]; do sleep 60; done
until { [ -f $L/p57t_bienc.done ] || [ -f $L/p57t_bienc.failed ]; } && { [ -f $L/p57t_fwd.done ] || [ -f $L/p57t_fwd.failed ]; }; do sleep 60; done
echo "start $(date -u +%FT%TZ)" > $L/cas9_pilot.started
run() { CUDA_VISIBLE_DEVICES=$2 CAS9_SIZE=$1 P57T_INIT=$I nice -n 5 python3 -u $S/cas9_pilot.py > $L/cas9_$1.log 2>&1 && echo done > $L/cas9_$1.done || echo fail > $L/cas9_$1.failed; }
( run 30M 1; run 100M 1 ) & ( run 300M 0 ) & wait
echo "end $(date -u +%FT%TZ)" > $L/cas9_pilot.finished
