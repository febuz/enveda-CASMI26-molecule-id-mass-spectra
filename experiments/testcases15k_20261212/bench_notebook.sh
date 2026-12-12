#!/bin/bash
# Benchmark run of one exact notebook on shards of set U (MANUSCRIPT 10.5). Lists only, no labels.
# Stage 5 is reused from run V39cp_v2_U: same cell, same masked inputs; the sha256 of the dump goes into every receipt (resumed_stage5_from).
#   bench_notebook.sh RUN NOTEBOOK ZOO_SLUG ZOO_DIR PARALLEL SHARD...
N=/media/knight2/claude-data/knight1/testcases15k_20261212; export S=/dev/shm/testcases15k N
export RUN=$1 NB=$2 SLUG=$3 ZD=$4; P=$5; shift 5
export NUMPY_MADVISE_HUGEPAGE=0 CUDA_VISIBLE_DEVICES=-1
one() {
  i=$1; W=$S/runs/$RUN/shard_$i; T=/mnt/pmem1/casmi26/tc15k_inputs/$RUN/shard_$i; L=$N/logs/bench_${RUN}_$i.log
  [ -f $N/BENCH_STOP ] && return
  [ -f $W/work/runner_receipt.json ] && return
  mkdir -p $W/work $W/project; cp $S/runs/V39cp_v2_U/shard_$i/work/e5_dump.parquet $S/runs/V39cp_v2_U/shard_$i/work/.stage5_done $W/work/
  cd $N && python3 prepare_testcases.py --set U tree --shard $((10#$i)) --dst $T --shards-dir $S/shardsU --zoo-slug $SLUG --zoo-dir $ZD > $L 2>&1 || { echo "$(date -u +%H:%M:%SZ) deel $i TREE FOUT" >> $N/logs/bench_$RUN.log; return; }
  echo "$(date -u +%H:%M:%SZ) deel $i start" >> $N/logs/bench_$RUN.log
  setsid -w nice -n 15 numactl --membind=1,2 --physcpubind=30-47,78-95 python3 -u run_nb_cases.py --nb $NB --input $T --work $W/work --project $W/project --workers 4 --resume >> $L 2>&1
  echo "$(date -u +%H:%M:%SZ) deel $i code $?" >> $N/logs/bench_$RUN.log
}
export -f one
printf '%s\n' "$@" | xargs -P $P -I{} bash -c 'one {}'
echo "$(date -u +%H:%M:%SZ) ALLES" >> $N/logs/bench_$RUN.log
