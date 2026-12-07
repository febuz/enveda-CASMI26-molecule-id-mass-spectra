#!/bin/bash
# FraGNNet stall watchdog, GPU0 variant (Claude 06-12 20:05 UTC): restarts on the A6000 (GPU0, NUMA node0 CPUs) with
# 15-min checkpoints. Reason: two stalls on the A5000 at a GPU sync (cmf_null.any(), GPU 0%, no Xid), and the 30-min time
# checkpoint was not written after a resume, so both resumes restarted from step 10504. Original header follows.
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
  # age = time since the last progress line, but never more than the process has been running (fix 19:00 UTC: the first
  # version counted the stale line of the previous run and stopped a resume 90 s after it started)
  age=$(( $(date +%s) - $(stat -c %Y $P) )); up=$(ps -o etimes= -p "$pid" | tr -d " ")
  [ -n "$up" ] && [ "$up" -lt "$age" ] && age=$up
  [ "$age" -lt "$STALL_S" ] && continue
  n=$((n + 1))
  echo "STALL $n: no progress for ${age}s, pid $pid $(date -u +%FT%TZ)"
  kill -USR1 "$pid"; sleep 30; kill -TERM "$pid"; sleep 60
  kill -0 "$pid" 2>/dev/null && { echo "TERM ignored, KILL pid $pid"; kill -KILL "$pid"; }   # 18:57 UTC: the spinning thread ignored TERM
  for i in $(seq 1 90); do [ -f $Q/done/fgn_train.rc ] && break; sleep 10; done
  [ "$n" -gt "$MAX" ] && { echo "max restarts reached, not restarting $(date -u +%FT%TZ)"; exit 2; }
  [ -f $Q/done/fgn_train.rc ] || { echo "no rc recorded, not restarting $(date -u +%FT%TZ)"; exit 3; }
  mv $Q/done/fgn_train.rc $Q/done/fgn_train.rc.stall_$(date -u +%H%M%SZ)
  FGN_CKPT_MINUTES=15 CAP95_NICE=0 setsid nohup $Q/cap95.sh taskset -c 2-23,49-71 bash $Q/worker.sh 0 fgn_train >> $Q/logs/worker0_fgn_wd.log 2>&1 < /dev/null &
  echo "restarted worker for fgn_train $(date -u +%FT%TZ)"
  sleep 600
done
