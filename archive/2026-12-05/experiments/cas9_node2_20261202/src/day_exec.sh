#!/bin/bash
# Claude 2-12 (owner rule: node2 A5000/A6000 only while the sun in NL has been up > 1 h). Usage: [CUDA_VISIBLE_DEVICES=..] day_exec.sh LOGFILE cmd args...
# Loops: wait for window -> run cmd with CAS9_STOP_AT=sunset (epoch-boundary stop, exit 75) under a hard sunset timeout (124) -> repeat until the cmd ends otherwise.
# Stall watchdog: no log write for STALL_MIN minutes (default 90; an epoch is ~36 min) -> TERM (rc 143, counted as a failure by the caller).
LOG=$1; shift; S=/mnt/pmem1/casmi26/src; STALL_MIN=${STALL_MIN:-90}
while true; do
  python3 $S/sun_gate.py wait >> $LOG 2>&1
  STOP=$(python3 $S/sun_gate.py stop_ts); export CAS9_STOP_AT=$STOP
  LEFT=$(( STOP - $(date +%s) + 30 ))
  [ $LEFT -gt 600 ] || { sleep 120; continue; }   # window nearly over: wait for the next one
  timeout --signal=TERM $LEFT "$@" >> $LOG 2>&1 &
  P=$!
  ( while kill -0 $P 2>/dev/null; do sleep 120; [ $(( $(date +%s) - $(stat -c %Y $LOG) )) -gt $(( STALL_MIN * 60 )) ] && { echo "[day_exec] stall: $LOG silent ${STALL_MIN} min, TERM $P $(date -u +%FT%TZ)" >> $LOG; pkill -USR1 -P $P; sleep 5; pkill -TERM -P $P; kill -TERM $P; break; }; done ) &
  W=$!
  wait $P; RC=$?; kill $W 2>/dev/null
  if [ $RC -eq 75 ] || [ $RC -eq 124 ]; then echo "[day_exec] stopped for sunset rc=$RC $(date -u +%FT%TZ); resume next window" >> $LOG; continue; fi
  exit $RC
done
