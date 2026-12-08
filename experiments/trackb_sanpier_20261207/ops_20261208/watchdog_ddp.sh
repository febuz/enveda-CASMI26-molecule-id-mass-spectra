#!/bin/bash
# Claude 08-12 (PREREG_TRACKB addendum 14:15Z): hang watchdog for Claude's Track B DDP jobs on node2. A torchrun on port 29656/29657/29658
# running trackb_20261207/tb_train* whose job log has not grown for STALE seconds, counted from the later of the log mtime and the
# torchrun start, gets SIGTERM; its ranks and itself get SIGKILL after 90 s if still alive. Only these anchored own processes are
# touched. Ends when the last CV5 fold DDP has an rc.
Q=/media/knight2/claude-data/knight1/gpu_queue_20261206; TB=/media/knight2/claude-data/knight1/trackb_20261207; STALE=${STALE:-1800}
ts() { date -u +%FT%TZ; }
logfor() { case $1 in
  29656) ls -t $Q/logs/tb_l2_s2_ddp_resume2.log 2>/dev/null | head -1;;
  29657) ls -t $Q/logs/tb_l2_s3_ddp.log $Q/logs/tb_l2_s3_ddp_r.log 2>/dev/null | head -1;;
  29658) ls -t $Q/logs/tb_cv5_f*_ddp.log 2>/dev/null | head -1;;
esac; }
echo "watchdog start $(ts) stale=${STALE}s pid=$$"
while [ ! -f $Q/done/tb_cv5_f4_ddp.rc ]; do
  now=$(date +%s)
  for pid in $(pgrep -f "^python3 -m torch\.distributed\.run --nproc_per_node=2 --master_port 2965[678] $TB/tb_train"); do
    args=$(tr '\0' ' ' < /proc/$pid/cmdline 2>/dev/null) || continue
    port=$(echo "$args" | sed -n 's/.*--master_port \([0-9]*\).*/\1/p'); log=$(logfor $port)
    et=$(ps -o etimes= -p $pid | tr -d ' '); [ -n "$et" ] || continue
    st=$(( now - et )); lm=0; [ -n "$log" ] && lm=$(stat -c %Y "$log")
    ref=$(( st > lm ? st : lm )); age=$(( now - ref ))
    if [ $age -gt $STALE ]; then
      ranks=$(pgrep -P $pid | tr '\n' ' ')
      echo "$(ts) STALE port=$port pid=$pid log=$log age=${age}s ranks=$ranks -> SIGTERM"
      kill -TERM $pid; sleep 90
      for r in $ranks $pid; do kill -0 $r 2>/dev/null && { echo "$(ts) SIGKILL $r"; kill -KILL $r; }; done
    fi
  done
  sleep 120
done
echo "watchdog end $(ts)"
