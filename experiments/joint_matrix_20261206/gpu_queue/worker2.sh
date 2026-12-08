#!/bin/bash
# GPU work queue v2 (Claude, 7 December 2026). Owner: "self-healing voor de gpu's is ingesteld via root proces. zorg nu dat
# de kaarten de komende dagen door kunnen werken". Differences with worker.sh (v1):
# * Jobs come from queue_gpu$G.txt (one job name per line, '#' = comment), re-read after every job and every 5 min when
#   idle, so jobs can be appended without restarting the worker. The worker runs until killed.
# * A GPU reset by the owner's root self-healing process does not stop the worker. A new Xid for this GPU means: wait until
#   the GPU is healthy again (health check below), then continue.
# * A job that fails while the GPU had an Xid or is unhealthy is retried after recovery, at most MAXTRY attempts in total.
#   A job that fails on a healthy GPU without Xid is a real failure: done/JOB.rc = rc, no retry.
# * Same lock and done/ conventions as v1 (locks/JOB with "boot pid", done/JOB.rc), so v1 history stays valid.
# * Lanes (added 07-12 02:30 UTC): worker2.sh GPU LANE reads queue_gpu$G$LANE.txt, so several jobs share one GPU (small
#   models leave most of the card idle). Without LANE: queue_gpu$G.txt, as before.
# Usage: worker2.sh GPU [LANE]   (started by resume_all2.sh)
Q=/media/knight2/claude-data/knight1/gpu_queue_20261206; G=$1; LANE=${2:-}; QF=$Q/queue_gpu$G$LANE.txt; MAXTRY=${MAXTRY:-3}; mkdir -p $Q/locks $Q/done $Q/logs
BOOT=$(cat /proc/sys/kernel/random/boot_id); PCI=$([ "$G" = 1 ] && echo "af:00" || echo "3b:00")
ts() { date -u +%FT%TZ; }
ready() {
  nvidia-smi -i $G --query-gpu=pstate --format=csv,noheader 2>&1 | grep -q -i -E "reset|err|n/a" && return 1
  nvidia-smi -q -i $G 2>/dev/null | grep -i "GPU Recovery Action" | grep -q -v -i "none" && return 1
  CUDA_VISIBLE_DEVICES=$G timeout 120 python3 -c "import torch; x=torch.ones(256,256,device='cuda'); assert float((x@x).sum())==256**3" >/dev/null 2>&1
}
xid_since() { journalctl -k --since "$1" 2>/dev/null | grep -i "xid" | grep -q -i "$PCI"; }
wait_ready() { local n=0; until ready; do n=$((n+1)); [ $n = 1 ] && echo "gpu$G waiting for healthy GPU $(ts)"; sleep 60; done; [ $n -gt 0 ] && echo "gpu$G healthy again $(ts)"; return 0; }
claim() {
  local L=$Q/locks/$1
  if mkdir $L 2>/dev/null; then echo "$BOOT $$" > $L/owner; return 0; fi
  [ -f $Q/done/$1.rc ] && return 1
  read ob op < $L/owner 2>/dev/null
  if [ "$ob" != "$BOOT" ] || ! kill -0 "$op" 2>/dev/null; then
    echo "reclaim stale lock $1 (owner '$ob $op') $(ts)"; echo "$BOOT $$" > $L/owner; return 0
  fi
  return 1
}
next_job() {
  grep -v -E '^\s*(#|$)' $QF 2>/dev/null | while read -r J _; do
    [ -f $Q/done/$J.rc ] && continue
    [ -f $Q/jobs/$J.sh ] || continue
    if [ -d $Q/locks/$J ]; then read ob op < $Q/locks/$J/owner 2>/dev/null
      [ "$ob" = "$BOOT" ] && kill -0 "$op" 2>/dev/null && continue; fi
    echo $J; break
  done
}
echo "gpu$G$LANE worker2 start $(ts) boot=$BOOT pid=$$ queue=$QF"
while true; do
  wait_ready
  J=$(next_job)
  if [ -z "$J" ]; then sleep 300; continue; fi
  claim $J || { sleep 5; continue; }
  for try in $(seq 1 $MAXTRY); do
    T0=$(date '+%Y-%m-%d %H:%M:%S'); echo "gpu$G start $J try $try $(ts)"
    CUDA_VISIBLE_DEVICES=$G GPU=$G TRY=$try bash $Q/jobs/$J.sh >> $Q/logs/$J.log 2>&1 < /dev/null; rc=$?
    echo "gpu$G end $J try $try rc=$rc $(ts)"
    [ $rc = 0 ] && break
    if xid_since "$T0" || ! ready; then
      echo "gpu$G $J failed during a GPU fault (Xid or unhealthy): retry after recovery $(ts)"; wait_ready; continue
    fi
    break
  done
  echo $rc > $Q/done/$J.rc
done
