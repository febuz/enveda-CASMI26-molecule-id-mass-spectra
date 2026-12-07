#!/bin/bash
# l3_ddp_adv RESUME 2 (Claude 07-12). Same arm/recipe as tb_l3_ddp_adv.sh, resumes from l3_ddp_adv/resume_holdout.pt.
# Replaces tb_l3_ddp_adv_r, whose watchdog counted its 45-min grace from the job start and stopped L3 at 15:02:25Z while
# epoch 21 was running (data loading took 37 min under CPU load). This watchdog only counts after BOTH ranks have logged
# RESUME (or a first new checkpoint), from the later of that moment and the newest resume_*.pt; a hang during data
# loading is still caught by the NCCL timeout (3 h).
TB=/media/knight2/claude-data/knight1/trackb_20261207; Q=/media/knight2/claude-data/knight1/gpu_queue_20261206; S=/mnt/pmem1/casmi26/src
OUT=$TB/l3_ddp_adv; LOG=$Q/logs/tb_l3_ddp_adv_r2.log; START=$(date +%s)
source $S/nvlink_env.sh
export CUDA_VISIBLE_DEVICES=0,1 TB_L_OVR='{"width":768,"layers":12,"heads":12,"embedding":384,"lr":2e-4}'
export OMP_NUM_THREADS=8 MKL_NUM_THREADS=8
( armed=0
  while sleep 300; do
    now=$(date +%s); last=$(stat -c %Y $OUT/resume_*.pt 2>/dev/null | sort -n | tail -1)
    if [ $armed = 0 ]; then
      if [ $(grep -ac "RESUME" $LOG 2>/dev/null) -ge 2 ] || [ "${last:-0}" -gt $START ]; then armed=$now; echo "WATCHDOG armed $(date -u +%FT%TZ)"; fi
      continue
    fi
    ref=$(( last > armed ? last : armed ))
    if [ $((now-ref)) -gt 2700 ]; then
      echo "WATCHDOG $(date -u +%FT%TZ): no checkpoint for $((now-ref)) s after arming, stopping l3 launcher"
      pkill -TERM -f "^python3 -m torch.distributed.run --nproc_per_node=2 --master_port 29655 $TB/tb_train_ddp.py $OUT\$"; break
    fi
  done ) &
WD=$!
cd $TB && CAP95_NICE=0 $Q/cap95.sh python3 -m torch.distributed.run --nproc_per_node=2 --master_port 29655 $TB/tb_train_ddp.py $OUT
rc=$?; kill $WD 2>/dev/null; exit $rc
