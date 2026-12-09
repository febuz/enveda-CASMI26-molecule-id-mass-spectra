#!/bin/bash
# Claude 08-12 (PREREG_TRACKB addendum 14:15Z): L2_s3 follow-up on lane gpu1, after the L2_s2 chain (one training job at a time).
# If tb_l2_s3_ddp ended without rc 0 (its worker allows 3 tries; a watchdog kill of try 3 ends it), resume L2_s3 from its checkpoints
# with tb_train_ddp_resume.py (tb_l2_s3_ddp_resume.sh; up to 3 tries after GPU smoke tests), then run its registered fine-tune.
Q=/media/knight2/claude-data/knight1/gpu_queue_20261206; source $Q/jobs/gpu_health.sh
until [ -f $Q/done/tb_l2_s3_ddp.rc ]; do sleep 120; done
[ "$(cat $Q/done/tb_l2_s3_ddp.rc)" = 0 ] && { echo "l2_s3 ended rc 0 in its own job; nothing to do $(date -u +%FT%TZ)"; exit 0; }
for t in 1 2 3; do
  wait_gpus 0 1; echo "l2_s3 resume try $t starts $(date -u +%FT%TZ)"
  timeout 14400 bash $Q/jobs/tb_l2_s3_ddp_resume.sh; rc=$?
  [ $rc = 0 ] && break
  echo "l2_s3 resume try $t rc=$rc $(date -u +%FT%TZ)"; sleep 60
done
[ $rc = 0 ] || exit $rc
export CUDA_VISIBLE_DEVICES=0 GPU=0
for t in 1 2; do
  wait_gpus 0; echo "l2_s3 fine-tune try $t starts $(date -u +%FT%TZ)"
  timeout 7200 bash $Q/jobs/tb_l2_s3_tims.sh; rc=$?
  [ $rc = 0 ] && exit 0; [ $rc = 3 ] && exit 3; sleep 60
done
exit $rc
