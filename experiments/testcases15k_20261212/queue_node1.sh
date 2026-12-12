#!/bin/bash
# queue_shards.sh, but every run stays on processors and memory of node 1 (overflow to node 2, never node 0). (Claude 0440f7, 12-12-2026)
# Reason: my runs filled node 0, where rank 0 of the GPU training lives; its epochs went from 3,503 s to 5,682 s.
# Usage: queue_node1.sh RUN SET SHARDS_DIR FROM TO NPAR     stop the queue (not the running shards) with: touch QUEUE_STOP
RUN=$1; SET=$2; S=$3; FROM=$4; TO=$5; NPAR=$6
N=/media/knight2/claude-data/knight1/testcases15k_20261212
K=/media/knight2/claude-data/knight1/zoo_20261211/v39cp/kernels
NB=$K/v39cp-zoo-z3a2/v39cp-zoo-z3a2.ipynb; NQ=$K/v39cq-zoo-z3a2-unlocked/v39cq-zoo-z3a2-unlocked.ipynb
P=/mnt/pmem1/casmi26/tc15k_inputs/$RUN; LOG=$N/logs/queue_$RUN.log; PIDS=()
export NUMPY_MADVISE_HUGEPAGE=0
ts() { date -u +%H:%M:%SZ; }
alive() { local n=0 q=(); for p in "${PIDS[@]}"; do kill -0 $p 2>/dev/null && { n=$((n+1)); q+=($p); }; done; PIDS=("${q[@]}"); echo $n > /tmp/queue_alive.$$; }
echo "$(ts) queue start run=$RUN set=$SET shards=$FROM..$TO npar=$NPAR node 1" >> $LOG
cd $N
for i in $(seq $FROM $TO); do
  k=$(printf %02d $i); R=/dev/shm/testcases15k/runs/$RUN/shard_$k
  [ -e $R/work/runner_receipt.json ] && { echo "$(ts) shard_$k already has a receipt, skipped" >> $LOG; continue; }
  while :; do alive; [ $(cat /tmp/queue_alive.$$) -lt $NPAR ] && break; [ -e $N/QUEUE_STOP ] && break; sleep 5; done
  [ -e $N/QUEUE_STOP ] && { echo "$(ts) QUEUE_STOP before shard_$k" >> $LOG; break; }
  mkdir -p $R $N/runs/$RUN/shard_$k
  [ -d $P/shard_$k ] || python3 $N/prepare_testcases.py --set $SET tree --shard $i --shards-dir $S --dst $P/shard_$k > $N/logs/tree_${RUN}_$k.log 2>&1 || { echo "$(ts) TREE-FAULT shard_$k" >> $LOG; continue; }
  CUDA_VISIBLE_DEVICES=-1 setsid nohup nice -n 10 numactl --membind=1,2 --physcpubind=30-47,78-95 python3 -u run_nb_cases.py --nb $NB --v39cq-nb $NQ --input $P/shard_$k \
      --work $R/work --project $R/project --workers 4 > $N/runs/$RUN/shard_$k/run.log 2>&1 < /dev/null &
  PIDS+=($!); echo "$(ts) launched shard_$k pid=$!" >> $LOG; sleep 6
done
while :; do alive; [ $(cat /tmp/queue_alive.$$) -eq 0 ] && break; sleep 10; done
rm -f /tmp/queue_alive.$$; echo "$(ts) queue end" >> $LOG
