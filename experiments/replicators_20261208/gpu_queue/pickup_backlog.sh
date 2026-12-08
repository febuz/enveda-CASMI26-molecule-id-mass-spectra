#!/bin/bash
# GPU backlog pickup (Claude, 8 December 2026). Owner 08-12: "Zorg dat er genoeg werk klaar staat en dat er via cron jobs
# iedere 4 uur gekeken wordt of er werk opgepakt kan worden van de gpu backlog".
# Run by the knight2 crontab every 4 hours (tag casmi26-gpu-backlog-pickup); also safe by hand. It never kills a process
# and never edits a job.
#
# GPU G is free when all three hold:
# (a) No queue file has a pending job for G.
#     * pending = listed, jobs/JOB.sh exists, no done/JOB.rc;
#     * a job whose name contains "ddp" counts for both GPUs.
# (b) G has no compute process except the owner's llama-server.
# (c) No Xid for G's PCI address in the last 4 h.
#
# For a free GPU:
# * backlog_gpu.txt lines (JOB GPU HOURS) are appended in order to queue_gpu${G}e.txt until about 4 h of work is queued;
# * worker2.sh G e is started under cap95.sh if it is not running. It is also restarted on every run while lane e has a
#   pending job.
# A lane worker runs its jobs one after another, so G gets at most one job at a time (the rule since the Xid 109).
#
# Outputs:
# * backlog_status.json: per GPU the state and the jobs moved; backlog hours left, LOW below 8 h;
# * pickup.log.
#
# If a lane worker with pending jobs is missing (crash), resume_all2.sh (idempotent) is run. It restarts only what is
# missing.
Q=/media/knight2/claude-data/knight1/gpu_queue_20261206; BL=$Q/backlog_gpu.txt; ST=$Q/backlog_status.json
ts() { date -u +%FT%TZ; }
exec 9>$Q/pickup.lock; flock -n 9 || { echo "$(ts) another pickup runs"; exit 0; }
pending() {   # prints "G JOB" for every pending queued job (G = 0, 1 or B for both)
  for f in $Q/queue_gpu*.txt; do
    b=$(basename $f .txt); g=${b#queue_gpu}; g=${g:0:1}
    grep -v -E '^\s*(#|$)' $f | awk '{print $1}' | while read -r J; do
      [ -f $Q/done/$J.rc ] && continue; [ -f $Q/jobs/$J.sh ] || continue
      case $J in *ddp*) echo "B $J";; *) echo "$g $J";; esac
    done
  done
}
queued_anywhere() { grep -h -v -E '^\s*(#|$)' $Q/queue_gpu*.txt 2>/dev/null | awk '{print $1}' | grep -q -x "$1"; }
start_e() {   # lane-e worker under cap95 (every job is then capped, also those that do not call cap95.sh themselves)
  pgrep -f "^bash $Q/worker2.sh $1 e\$" >/dev/null && return 0
  CAP95_NICE=0 setsid nohup $Q/cap95.sh bash $Q/worker2.sh $1 e >> $Q/worker2_gpu${1}e.log 2>&1 < /dev/null &
  echo "$(ts) gpu$1 lane e worker started (cap95)"
}
P=$(pending)
declare -A UUID; while IFS=', ' read -r i u; do UUID[$u]=$i; done < <(nvidia-smi --query-gpu=index,uuid --format=csv,noheader)
APPS=$(nvidia-smi --query-compute-apps=gpu_uuid,pid,process_name --format=csv,noheader 2>/dev/null | grep -v llama-server)
echo "$(ts) pickup start; pending jobs: $(echo "$P" | grep -c .)"
# Lane e (ours): restart its worker whenever it has a pending job, before the free check (else a reboot deadlocks it).
for G in 0 1; do echo "$P" | grep -q -x -E "($G|B) ($(grep -v -E '^\s*(#|$)' $Q/queue_gpu${G}e.txt 2>/dev/null | awk '{print $1}' | paste -sd'|' -))" && start_e $G; done
# Restart missing lane workers only when their lane has pending work.
for f in $Q/queue_gpu*.txt; do
  b=$(basename $f .txt); g=${b#queue_gpu}; G=${g:0:1}; L=${g:1}
  [ "$L" = e ] && continue
  if grep -v -E '^\s*(#|$)' $f | awk '{print $1}' | while read -r J; do [ -f $Q/done/$J.rc ] || [ ! -f $Q/jobs/$J.sh ] || { echo y; break; }; done | grep -q y; then
    pgrep -f "^bash $Q/worker2.sh $G${L:+ $L}\$" >/dev/null || { echo "$(ts) worker $G$L missing with pending jobs: resume_all2.sh"; bash $Q/resume_all2.sh >> $Q/resume2.log 2>&1; }
  fi
done
TOTAL=0; MOVED=(); STATE=()
for G in 0 1; do
  PCI=$([ "$G" = 1 ] && echo "af:00" || echo "3b:00"); why=""
  echo "$P" | grep -q -E "^($G|B) " && why="queue has pending jobs ($(echo "$P" | grep -E "^($G|B) " | awk '{print $2}' | head -3 | tr '\n' ' '))"
  if [ -z "$why" ]; then
    while read -r u pid name; do [ "${UUID[$u]}" = "$G" ] && { why="compute process $pid $name"; break; }; done < <(echo "$APPS" | tr -d ',' )
  fi
  [ -z "$why" ] && journalctl -k --since "4 hours ago" 2>/dev/null | grep -i xid | grep -q -i "$PCI" && why="Xid in the last 4 h"
  if [ -n "$why" ]; then STATE+=("\"gpu$G\": \"busy: $why\""); echo "$(ts) gpu$G not free: $why"; continue; fi
  hours=0
  while read -r J JG JH _; do
    [ -z "$J" ] && continue; [ "$JG" = any ] || [ "$JG" = "$G" ] || continue
    [ -f $Q/done/$J.rc ] && continue; queued_anywhere $J && continue
    [ -f $Q/jobs/$J.sh ] || { echo "$(ts) backlog $J has no jobs/$J.sh, skipped"; continue; }
    awk -v h="$hours" 'BEGIN{exit !(h>=4)}' && break
    echo "$J   # from backlog_gpu.txt by pickup_backlog.sh $(ts)" >> $Q/queue_gpu${G}e.txt
    hours=$(awk -v a="$hours" -v b="${JH:-1}" 'BEGIN{print a+b}'); MOVED+=("\"$J->gpu$G\""); echo "$(ts) gpu$G <- $J (${JH}h)"
  done < <(grep -v -E '^\s*(#|$)' $BL)
  STATE+=("\"gpu$G\": \"free: queued ${hours} h\"")
  [ ${#MOVED[@]} -gt 0 ] && start_e $G
done
LEFT=$(grep -v -E '^\s*(#|$)' $BL | while read -r J JG JH _; do [ -f $Q/done/$J.rc ] || queued_anywhere $J || echo "${JH:-1}"; done | awk '{s+=$1} END{print s+0}')
LOW=$(awk -v l="$LEFT" 'BEGIN{print (l<8)?"true":"false"}')
printf '{"time": "%s", %s, "moved": [%s], "backlog_hours_left": %s, "low": %s, "pending_queue_jobs": %s}\n' "$(ts)" \
  "$(IFS=,; echo "${STATE[*]}")" "$(IFS=,; echo "${MOVED[*]}")" "$LEFT" "$LOW" "$(echo "$P" | grep -c .)" > $ST
cat $ST
