#!/bin/bash
# Claude 08-12 (PREREG_TRACKB addendum 14:15Z): the registered L2_s2 fine-tune (tb_l2_s2_tims.sh, unchanged) after tb_l2_s2_ddp_resume2,
# on GPU0 (the A6000, as registered) from lane gpu1; up to 2 tries (the fine-tune resumes from its checkpoints). Replaces
# tb_l2_s2_tims_w2 (rc 3 after the 11:58Z Xid).
Q=/media/knight2/claude-data/knight1/gpu_queue_20261206; source $Q/jobs/gpu_health.sh
until [ -f $Q/done/tb_l2_s2_ddp_resume2.rc ]; do sleep 120; done
[ "$(cat $Q/done/tb_l2_s2_ddp_resume2.rc)" = 0 ] || { echo "tb_l2_s2_ddp_resume2 rc not 0"; exit 3; }
export CUDA_VISIBLE_DEVICES=0 GPU=0
for t in 1 2; do
  wait_gpus 0; echo "l2_s2 fine-tune try $t starts $(date -u +%FT%TZ)"
  timeout 7200 bash $Q/jobs/tb_l2_s2_tims.sh; rc=$?
  [ $rc = 0 ] && exit 0; [ $rc = 3 ] && exit 3
  echo "l2_s2 fine-tune try $t rc=$rc $(date -u +%FT%TZ)"; sleep 60
done
exit $rc
