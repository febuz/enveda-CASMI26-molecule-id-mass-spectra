#!/bin/bash
# GPU work queue (Claude, 6 December 2026). Owner: "blijf de hardware volop benutten", "a5000 ... utilize it too",
# "never lose more than an hour of work on the gpus".
# Usage: worker.sh GPU JOB [JOB ...]
# * Waits until the GPU passes a health check: no "requires reset"/ERR in nvidia-smi, and a CUDA smoke test.
# * Claims each job atomically (mkdir locks/JOB). The lock records boot id + worker pid.
# * Runs jobs/JOB.sh with CUDA_VISIBLE_DEVICES=GPU, then writes done/JOB.rc.
# * Lock recovery: a lock without done/JOB.rc whose owner is gone (other boot id, or dead pid) is stale and is reclaimed,
#   so a job interrupted by a crash/reboot is resumed. Every job script resumes from its own checkpoints (<= 1 h of work).
# * A job with done/JOB.rc = 0 is never rerun. A failed job (rc != 0) is not retried automatically.
# * New Xid in the kernel log for this GPU's PCI id since the worker started: the worker stops before claiming more.
Q=/media/knight2/claude-data/knight1/gpu_queue_20261206; G=$1; shift; mkdir -p $Q/locks $Q/done $Q/logs
BOOT=$(cat /proc/sys/kernel/random/boot_id); PCI=$([ "$G" = 1 ] && echo "af:00" || echo "3b:00"); T_START=$(date '+%Y-%m-%d %H:%M:%S')
ready() {
  nvidia-smi -i $G --query-gpu=pstate --format=csv,noheader 2>&1 | grep -q -i -E "reset|err|n/a" && return 1
  CUDA_VISIBLE_DEVICES=$G timeout 120 python3 -c "import torch; x=torch.ones(256,256,device='cuda'); assert float((x@x).sum())==256**3" >/dev/null 2>&1
}
new_xid() { journalctl -k --since "$T_START" 2>/dev/null | grep -i "xid" | grep -q -i "$PCI"; }
claim() {   # $1 = job; returns 0 if this worker now owns it
  local L=$Q/locks/$1
  if mkdir $L 2>/dev/null; then echo "$BOOT $$" > $L/owner; return 0; fi
  [ -f $Q/done/$1.rc ] && return 1
  read ob op < $L/owner 2>/dev/null
  if [ "$ob" != "$BOOT" ] || ! kill -0 "$op" 2>/dev/null; then
    echo "reclaim stale lock $1 (owner '$ob $op') $(date -u +%FT%TZ)"; echo "$BOOT $$" > $L/owner; return 0
  fi
  return 1
}
until ready; do sleep 120; done
echo "gpu$G ready $(date -u +%FT%TZ) boot=$BOOT"
for J in "$@"; do
  if new_xid; then echo "gpu$G STOP: new Xid for $PCI since $T_START $(date -u +%FT%TZ)"; exit 9; fi
  [ -f $Q/done/$J.rc ] && [ "$(cat $Q/done/$J.rc)" = 0 ] && { echo "skip $J (done)"; continue; }
  claim $J || { echo "skip $J (claimed or failed) $(date -u +%FT%TZ)"; continue; }
  echo "gpu$G start $J $(date -u +%FT%TZ)"
  CUDA_VISIBLE_DEVICES=$G GPU=$G bash $Q/jobs/$J.sh >> $Q/logs/$J.log 2>&1 < /dev/null
  rc=$?; echo $rc > $Q/done/$J.rc; echo "gpu$G end $J rc=$rc $(date -u +%FT%TZ)"
done
echo "gpu$G queue empty $(date -u +%FT%TZ)"
