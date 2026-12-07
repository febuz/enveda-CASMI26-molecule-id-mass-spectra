#!/bin/bash
# Claude 06-12: run one queue job on CPU (CUDA hidden) under the same lock/done protocol as worker.sh, so GPU workers skip it.
# For short jobs whose GPU slot comes later than their inputs (e.g. s_knn: Search done ~14:00, GPU0 free ~16:00). Usage: bash cpu_job.sh JOB
Q=/media/knight2/claude-data/knight1/gpu_queue_20261206; J=$1; BOOT=$(cat /proc/sys/kernel/random/boot_id)
[ -f $Q/done/$J.rc ] && { echo "$J already done (rc $(cat $Q/done/$J.rc))"; exit 0; }
mkdir $Q/locks/$J 2>/dev/null || { echo "$J claimed by another worker"; exit 0; }
echo "$BOOT $$" > $Q/locks/$J/owner; echo "cpu start $J $(date -u +%FT%TZ)"
CUDA_VISIBLE_DEVICES="" GPU=cpu bash $Q/jobs/$J.sh >> $Q/logs/$J.log 2>&1 < /dev/null
rc=$?; echo $rc > $Q/done/$J.rc; echo "cpu end $J rc=$rc $(date -u +%FT%TZ)"
