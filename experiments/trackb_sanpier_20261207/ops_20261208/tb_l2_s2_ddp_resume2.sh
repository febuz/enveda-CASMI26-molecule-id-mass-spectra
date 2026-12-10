#!/bin/bash
# Claude 08-12 (PREREG_TRACKB addendum 14:15Z): L2_s2 refit resume, attempt 2. Attempt 1 (tb_l2_s2_ddp_resume) ended rc 1 at 11:58Z on
# Xid 109 (CTX SWITCH TIMEOUT) on GPU0 3b:00 while two DDP jobs and the council server shared GPU0; the lane-gpu1 worker watches only
# af:00, so it wrote rc 1 without a retry. Now: one training job at a time (starts after the L2_s3 fine-tune waiter has ended), up to
# 3 tries, each after a GPU0+GPU1 smoke test, each resuming from resume_refit.pt (tb_l2_s2_ddp_resume.sh unchanged).
Q=/media/knight2/claude-data/knight1/gpu_queue_20261206; source $Q/jobs/gpu_health.sh
until [ -f $Q/done/tb_l2_s3_tims_w.rc ]; do sleep 120; done
for t in 1 2 3; do
  wait_gpus 0 1; echo "l2_s2 refit resume try $t starts $(date -u +%FT%TZ)"
  timeout 10800 bash $Q/jobs/tb_l2_s2_ddp_resume.sh; rc=$?
  [ $rc = 0 ] && exit 0
  echo "l2_s2 refit resume try $t rc=$rc $(date -u +%FT%TZ)"; sleep 60
done
exit $rc
