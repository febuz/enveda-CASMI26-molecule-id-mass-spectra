#!/bin/bash
# Claude 06-12 (owner: "never lose more than an hour of work on the gpus"): (re)start all node2 CASMI26 work after a reboot
# or crash. Idempotent: starts only what is not running and not done. Every job resumes from its own checkpoint.
# Started by the knight2 @reboot crontab line and usable by hand: bash resume_all.sh
K=/media/knight2/claude-data/knight1; Q=$K/gpu_queue_20261206; W=$K/joint_matrix_20261206
ts() { date -u +%FT%TZ; }
for i in $(seq 1 60); do [ -d $K ] && [ -d /mnt/pmem1/casmi26 ] && break; sleep 30; done
[ -d /mnt/pmem1/casmi26 ] || { echo "$(ts) /mnt/pmem1 missing, stop"; exit 1; }
cd $Q
pgrep -f "nvidia-smi --query-gpu=timestamp,index,utilization.gpu" >/dev/null || {
  setsid nohup nvidia-smi --query-gpu=timestamp,index,utilization.gpu,memory.used --format=csv,noheader -l 600 >> $Q/gpu_util.csv 2>&1 < /dev/null &
  echo "$(ts) util logger started"; }
pgrep -f "casmi26_xid_watch" >/dev/null || {
  setsid nohup bash -c 'exec -a casmi26_xid_watch journalctl -k -f -n 0' 2>/dev/null < /dev/null | grep --line-buffered -i xid >> $Q/xid.log &
  echo "$(ts) xid watcher started"; }
pgrep -f "worker.sh 0 " >/dev/null || { setsid nohup bash worker.sh 0 v2_train v2_embed v2_pool u2_scores search_B search_A fgn_train >> worker_gpu0.log 2>&1 < /dev/null & echo "$(ts) gpu0 worker started"; }
pgrep -f "worker.sh 1 " >/dev/null || { setsid nohup bash worker.sh 1 fiora_a4 search_A search_B fgn_train >> worker_gpu1.log 2>&1 < /dev/null & echo "$(ts) gpu1 worker started"; }
pgrep -f "chain_e1_p3.sh" >/dev/null || [ -f $W/p3/p3_gate_report.json ] || { cd $W && setsid nohup bash chain_e1_p3.sh >> chain.log 2>&1 < /dev/null & echo "$(ts) cpu chain started"; }
