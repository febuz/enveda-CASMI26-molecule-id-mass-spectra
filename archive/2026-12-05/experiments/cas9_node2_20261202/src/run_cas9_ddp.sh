#!/bin/bash
# Claude 30-11: CAS9-30M continuation on BOTH GPUs (A6000 + A5000, NV4 NVLink), data-parallel, same global batch 512 and the same epoch/cosine schedule as the single-GPU run.
# Resumable: cas9_pilot_ddp.py writes resume_bienc.pt after every epoch (rank-count independent); this wrapper restarts on crash (max MAXTRY).
# Safety net: 3 consecutive start failures (<10 min each) -> fall back to the single-GPU script, which resumes from the same checkpoint.
S=/mnt/pmem1/casmi26/src; L=/mnt/pmem1/casmi26/logs; I=/home/knight2/casmi26/runs/pad57_a6000/out; LOG=$L/cas9_30M_ep80.log
WARM=/mnt/pmem1/casmi26/keep_results/cas9_30M_ep80_partial_ep29_20261130; MAXTRY=${MAXTRY:-20}; quick=0
source $S/nvlink_env.sh
for try in $(seq 1 $MAXTRY); do
  t0=$(date +%s)
  echo "[wrapper-ddp] attempt $try start $(date -u +%FT%TZ)" >> $LOG
  CAS9_SIZE=30M CAS9_EPOCHS=80 CAS9_TAG=_ep80 P57T_INIT=$I CAS9_WARM_FROM=$WARM nice -n 5 torchrun --nproc_per_node=2 --master_port 29612 $S/cas9_pilot_ddp.py >> $LOG 2>&1 \
    && { echo done > $L/cas9_30M_ep80.done; exit 0; }
  rc=$?; dur=$(( $(date +%s) - t0 )); echo "[wrapper-ddp] attempt $try failed rc=$rc after ${dur}s $(date -u +%FT%TZ); resuming from checkpoint" >> $LOG
  if [ $dur -lt 600 ]; then quick=$((quick+1)); else quick=0; fi
  if [ $quick -ge 3 ]; then
    echo "[wrapper-ddp] 3 quick failures: falling back to single GPU (A6000)" >> $LOG
    CUDA_VISIBLE_DEVICES=0 CAS9_SIZE=30M CAS9_EPOCHS=80 CAS9_TAG=_ep80 P57T_INIT=$I CAS9_WARM_FROM=$WARM nice -n 5 python3 -u $S/cas9_pilot_long.py >> $LOG 2>&1 && { echo done > $L/cas9_30M_ep80.done; exit 0; }
    quick=0
  fi
  sleep 60
done
echo fail > $L/cas9_30M_ep80.failed
