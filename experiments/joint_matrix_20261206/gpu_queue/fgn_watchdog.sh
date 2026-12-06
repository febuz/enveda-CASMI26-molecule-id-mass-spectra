#!/bin/bash
# FraGNNet stall watchdog (Claude 06-12). The training stalled from 18:03 UTC: main thread at 100% user CPU, GPU 0%,
# no progress line for 50 min, while the normal maximum gap between progress lines is 471 s (epoch end + validation).
# Every 60 s: if the training process runs and fgn_progress.jsonl has not changed for STALL_S (default 1200 s):
#   1. SIGUSR1 -> faulthandler dump of all thread stacks into train.log (run_fit_resumable.py registers it);
#   2. 30 s later SIGTERM the training; the queue worker records done/fgn_train.rc;
#   3. that rc file is renamed *.stall_HHMMSSZ and a new GPU1 worker resumes fgn_train from the newest checkpoint
#      (30-min checkpoints, so <= 30 min of work is lost; owner rule: never more than an hour).
# At most MAX_RESTARTS (default 3). Exits when done/fgn_train.rc = 0. Kills only the FraGNNet training process.
Q=/media/knight2/claude-data/knight1/gpu_queue_20261206; W=/media/knight2/claude-data/knight1/casmi26_fgn
P=$W/fgn_progress.jsonl; STALL_S=${STALL_S:-1200}; MAX=${MAX_RESTARTS:-3}; n=0
echo "watchdog start $(date -u +%FT%TZ) stall_s=$STALL_S max_restarts=$MAX"
while true; do
  sleep 60
  pid=$(pgrep -u "$(id -u)" -f "^$W/fv/bin/python $W/run_fit_resumable.py" | head -1)
  if [ -z "$pid" ]; then
    if [ -f $Q/done/fgn_train.rc ] && [ "$(cat $Q/done/fgn_train.rc)" = 0 ]; then echo "train done $(date -u +%FT%TZ)"; exit 0; fi
    continue
  fi
  age=$(( $(date +%s) - $(stat -c %Y $P) ))
  [ "$age" -lt "$STALL_S" ] && continue
  n=$((n + 1))
  echo "STALL $n: no progress for ${age}s, pid $pid $(date -u +%FT%TZ)"
  kill -USR1 "$pid"; sleep 30; kill -TERM "$pid"
  for i in $(seq 1 90); do [ -f $Q/done/fgn_train.rc ] && break; sleep 10; done
  [ "$n" -gt "$MAX" ] && { echo "max restarts reached, not restarting $(date -u +%FT%TZ)"; exit 2; }
  mv $Q/done/fgn_train.rc $Q/done/fgn_train.rc.stall_$(date -u +%H%M%SZ)
  CAP95_NICE=0 setsid nohup $Q/cap95.sh taskset -c 24-47,72-95 bash $Q/worker.sh 1 fgn_train >> $Q/logs/worker1_fgn_wd.log 2>&1 < /dev/null &
  echo "restarted worker for fgn_train $(date -u +%FT%TZ)"
  sleep 600
done
