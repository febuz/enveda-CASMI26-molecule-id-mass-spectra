#!/bin/bash
# Claude 07-12 (owner: "zorg nu dat de kaarten de komende dagen door kunnen werken, reset 8:00 is niet meer nodig"):
# (re)start the node2 CASMI26 GPU queue after a reboot or crash. Idempotent: starts only what is not running.
# Started by the knight2 @reboot crontab line (tag casmi26-gpu-queue-resume) and usable by hand: bash resume_all2.sh
K=/media/knight2/claude-data/knight1; Q=$K/gpu_queue_20261206
ts() { date -u +%FT%TZ; }
for i in $(seq 1 60); do [ -d $Q ] && [ -d /mnt/pmem1/casmi26 ] && [ -f /home/knight2/casmi26/data/train.parquet ] && break; sleep 30; done
[ -d /mnt/pmem1/casmi26 ] || { echo "$(ts) /mnt/pmem1 missing, stop"; exit 1; }
cd $Q
pgrep -f "^nvidia-smi --query-gpu=timestamp,index,utilization.gpu" >/dev/null || {
  setsid nohup nvidia-smi --query-gpu=timestamp,index,utilization.gpu,memory.used --format=csv,noheader -l 300 >> $Q/gpu_util.csv 2>&1 < /dev/null &
  echo "$(ts) util logger started"; }
pgrep -f "^casmi26_xid_watch" >/dev/null || {
  setsid nohup bash -c 'exec -a casmi26_xid_watch journalctl -k -f -n 0' 2>/dev/null < /dev/null | grep --line-buffered -i xid >> $Q/xid.log &
  echo "$(ts) xid watcher started"; }
for G in 0 1; do
  pgrep -f "^bash $Q/worker2.sh $G\$" >/dev/null || { setsid nohup bash $Q/worker2.sh $G >> $Q/worker2_gpu$G.log 2>&1 < /dev/null & echo "$(ts) gpu$G worker2 started"; }
  for L in b c d; do   # extra lanes, only if their queue file exists
    [ -f $Q/queue_gpu$G$L.txt ] || continue
    pgrep -f "^bash $Q/worker2.sh $G $L\$" >/dev/null || { setsid nohup bash $Q/worker2.sh $G $L >> $Q/worker2_gpu$G$L.log 2>&1 < /dev/null & echo "$(ts) gpu$G$L worker2 started"; }
  done
done
