#!/bin/bash
# l3_ddp_adv RESUME (Claude 07-12 14:20Z). Same arm/recipe as tb_l3_ddp_adv.sh (resumes from l3_ddp_adv/resume_holdout.pt,
# epoch 20). Owner 07-12: node2-Claude reports NVLink working (4 links x 14 GB/s both GPUs, no Xid since 13:00Z).
# Added vs the original job: OMP/MKL thread caps, and a watchdog: if no resume_*.pt checkpoint is written for 45 min
# (normal epoch <= 10 min) it stops only this launcher, so a DDP hang costs 45 min instead of the 3 h NCCL timeout.
TB=/media/knight2/claude-data/knight1/trackb_20261207; Q=/media/knight2/claude-data/knight1/gpu_queue_20261206; S=/mnt/pmem1/casmi26/src
OUT=$TB/l3_ddp_adv; START=$(date +%s)
source $S/nvlink_env.sh
export CUDA_VISIBLE_DEVICES=0,1 TB_L_OVR='{"width":768,"layers":12,"heads":12,"embedding":384,"lr":2e-4}'
export OMP_NUM_THREADS=8 MKL_NUM_THREADS=8
( while sleep 300; do
    last=$(stat -c %Y $OUT/resume_*.pt 2>/dev/null | sort -n | tail -1); now=$(date +%s)
    if [ -n "$last" ] && [ $((now-last)) -gt 2700 ] && [ $((now-START)) -gt 2700 ]; then
      echo "WATCHDOG $(date -u +%FT%TZ): no checkpoint for $((now-last)) s, stopping l3 launcher"
      pkill -TERM -f "^python3 -m torch.distributed.run --nproc_per_node=2 --master_port 29655 $TB/tb_train_ddp.py $OUT\$"; break
    fi
  done ) &
WD=$!
cd $TB && CAP95_NICE=0 $Q/cap95.sh python3 -m torch.distributed.run --nproc_per_node=2 --master_port 29655 $TB/tb_train_ddp.py $OUT
rc=$?; kill $WD 2>/dev/null; exit $rc
