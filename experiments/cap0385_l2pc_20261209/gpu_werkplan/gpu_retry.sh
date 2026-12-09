#!/bin/bash
# WERKLIJST item 14 (thin): run a GPU job; on CUDA OOM retry up to 3x with BATCH halved (jobs read $BATCH and resume
# from their own checkpoints). Usage: BATCH=384 LOG=/path/job.log gpu_retry.sh <command...>
BATCH=${BATCH:-256}; LOG=${LOG:-/dev/stdout}
for try in 1 2 3 4; do
  echo "gpu_retry try=$try BATCH=$BATCH start $(date -u +%FT%TZ)" >> "$LOG"
  BATCH=$BATCH "$@" >> "$LOG" 2>&1; rc=$?
  echo "gpu_retry try=$try rc=$rc end $(date -u +%FT%TZ)" >> "$LOG"
  [ $rc -eq 0 ] && exit 0
  tail -200 "$LOG" | grep -q -E "CUDA out of memory|CUDA error: out of memory|OutOfMemoryError" || exit $rc
  [ $BATCH -le 8 ] && exit $rc
  BATCH=$((BATCH / 2))
done
exit $rc
