#!/bin/bash
# Smoke test of the 2-GPU NVLink data-parallel CAS9 path: 1 epoch, 30 steps, separate WORK tag (_ddpsmoke), warm start from the ep29 backup. Never touches the real _ep80 run dir.
S=/mnt/pmem1/casmi26/src; L=/mnt/pmem1/casmi26/logs; I=/home/knight2/casmi26/runs/pad57_a6000/out
source $S/nvlink_env.sh
CAS9_SIZE=30M CAS9_EPOCHS=30 CAS9_TAG=_ddpsmoke CAS9_MAX_STEPS=30 P57T_INIT=$I CAS9_WARM_FROM=/mnt/pmem1/casmi26/keep_results/cas9_30M_ep80_partial_ep29_20261130 \
  nice -n 5 torchrun --nproc_per_node=2 --master_port 29611 $S/cas9_pilot_ddp.py > $L/cas9_ddp_smoke.log 2>&1; echo "exit=$?" >> $L/cas9_ddp_smoke.log
