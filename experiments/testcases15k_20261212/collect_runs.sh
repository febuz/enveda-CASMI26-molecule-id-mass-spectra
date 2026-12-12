#!/bin/bash
# Copy finished shard work dirs of RUN from /dev/shm to claude-data, verified by checksum, with a bandwidth limit for the NVMe heat
# (Claude 0440f7, 12-12-2026). Never deletes a source. Usage: collect_runs.sh RUN LAST ; stop with: touch COLLECT_STOP
RUN=$1; LAST=$2; N=/media/knight2/claude-data/knight1/testcases15k_20261212; R=/dev/shm/testcases15k/runs/$RUN; D=$N/runs/$RUN; LOG=$N/logs/collect_$RUN.log
ts() { date -u +%H:%M:%SZ; }
echo "$(ts) collector start" >> $LOG
while [ ! -e $N/COLLECT_STOP ]; do
  left=0
  for k in $(seq -w 0 $LAST); do
    k=$(printf %02d $((10#$k))); s=$R/shard_$k/work; d=$D/shard_$k/work
    [ -e $D/shard_$k/.copied ] && continue
    left=$((left+1)); [ -e $s/runner_receipt.json ] || continue
    sleep 5; mkdir -p $d
    if nice -n 15 rsync -a --bwlimit=25000 --exclude __pycache__ $s/ $d/ && [ -z "$(rsync -acn --exclude __pycache__ --out-format='%n' $s/ $d/ | grep -v '/$')" ]; then
      st=$(python3 -c "import json;print(json.load(open('$s/runner_receipt.json'))['status'])")
      echo "$(ts) shard_$k $st" > $D/shard_$k/.copied; echo "$(ts) copied shard_$k status=$st size=$(du -sm $d | cut -f1)MB" >> $LOG
    else echo "$(ts) COPY-FAULT shard_$k" >> $LOG; fi
  done
  [ $left -eq 0 ] && { echo "$(ts) all shards copied" >> $LOG; break; }
  sleep 45
done
echo "$(ts) collector end" >> $LOG
