#!/bin/bash
# Thermal guard for the testcases15k notebook runs (Claude 0440f7, 12-12-2026). Touches ONLY the process groups of
# run_nb_cases.py (each shard runs under setsid, so its spawn workers and the zoo child share its group).
# nvme1/nvme2 already sit at 66-68 C from other load before these runs start, so the threshold sits above that:
# pause when the hotter card is >= 69 C on two samples 30 s apart; resume when both are <= 66 C. Cards fell off the bus at 71-72 C.
N=/media/knight2/claude-data/knight1/testcases15k_20261212; LOG=$N/logs/guard.log
nv() { cat /sys/class/nvme/nvme$1/hwmon*/temp1_input 2>/dev/null | head -1 | awk "{printf \"%d\", \$1/1000}"; }
ts() { date -u +%H:%M:%SZ; }
HOT=0; PAUSED=0; echo "$(ts) guard start" >> $LOG
while [ ! -f $N/GUARD_STOP ]; do
  n1=$(nv 1); n2=$(nv 2); m=$(( n1 > n2 ? n1 : n2 ))
  pg=$(for p in $(pgrep -u knight2 -f "run_nb_cases[.]py"); do ps -o pgid= -p $p; done | tr -d " " | sort -u)
  if [ $m -ge 69 ]; then HOT=$((HOT+1)); else HOT=0; fi
  if [ $PAUSED -eq 0 ] && [ $HOT -ge 2 ] && [ -n "$pg" ]; then for g in $pg; do kill -STOP -- -$g; done; PAUSED=1; echo "$(ts) PAUSE nvme1=$n1 nvme2=$n2 groups=$(echo $pg)" >> $LOG; fi
  if [ $PAUSED -eq 1 ] && [ $n1 -le 66 ] && [ $n2 -le 66 ]; then for g in $pg; do kill -CONT -- -$g; done; PAUSED=0; HOT=0; echo "$(ts) RESUME nvme1=$n1 nvme2=$n2" >> $LOG; fi
  [ $(( $(date +%s) % 600 )) -lt 30 ] && echo "$(ts) sample nvme1=$n1 nvme2=$n2 paused=$PAUSED groups=$(echo $pg)" >> $LOG
  sleep 30
done
for g in $(for p in $(pgrep -u knight2 -f "run_nb_cases[.]py"); do ps -o pgid= -p $p; done | tr -d " " | sort -u); do kill -CONT -- -$g; done
echo "$(ts) guard stop" >> $LOG
