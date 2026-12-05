#!/bin/bash
# Claude 29-11 / 30-11: CAS9-30M multi-day run (80 epochs, cosine over all epochs, best-dev_sel checkpoint kept).
# 30-11: RESUMABLE. cas9_pilot_long.py writes a full-state checkpoint (model+optimizer+scheduler+scaler+RNG+best) after every
# epoch to $WORK/resume_{bienc,fwd}.pt (atomic, .prev fallback). On interruption or crash this wrapper just restarts and the
# script continues at the next epoch (max MAXTRY restarts). Epoch sampling is seeded per epoch, so a resume is faithful.
S=/mnt/pmem1/casmi26/src; L=/mnt/pmem1/casmi26/logs; I=/home/knight2/casmi26/runs/pad57_a6000/out
MAXTRY=${MAXTRY:-20}
for try in $(seq 1 $MAXTRY); do
  CUDA_VISIBLE_DEVICES=${GPU:-0} CAS9_WARM_FROM=/mnt/pmem1/casmi26/keep_results/cas9_30M_ep80_partial_ep29_20261130 CAS9_SIZE=30M CAS9_EPOCHS=80 CAS9_TAG=_ep80 P57T_INIT=$I nice -n 5 python3 -u $S/cas9_pilot_long.py >> $L/cas9_30M_ep80.log 2>&1 \
    && { echo done > $L/cas9_30M_ep80.done; exit 0; }
  echo "[wrapper] attempt $try failed rc=$? $(date -u +%FT%TZ); restarting from resume checkpoint" >> $L/cas9_30M_ep80.log
  sleep 30
done
echo fail > $L/cas9_30M_ep80.failed
