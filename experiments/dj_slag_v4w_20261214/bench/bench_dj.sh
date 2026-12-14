#!/bin/bash
# One benchmark run of the exact notebook on V shards 00-08 (full Stage 0-11, CPU).
export H=$(cd "$(dirname "$0")" && pwd) N=/media/knight2/claude-data/knight1/testcases15k_20261212 S=/dev/shm/testcases15k_djslagv2
export NUMPY_MADVISE_HUGEPAGE=0 CUDA_VISIBLE_DEVICES=-1
one() {
  i=$1; W=$S/runs_v4w/shard_$i; T=/mnt/pmem1/casmi26/tc15k_inputs/djslagv4w_V/shard_$i; L=$H/logs/shard_$i.log
  mkdir -p $W/work $W/project
  [ -d $T ] || { echo "$(date -u +%H:%M:%SZ) deel $i GEEN BOOM" >> $H/logs/bench.log; return; }
  echo "$(date -u +%H:%M:%SZ) deel $i start" >> $H/logs/bench.log
  (cd $N && setsid -w nice -n 15 python3 -u run_nb_cases.py --nb $H/out/notebook.ipynb --input $T --work $W/work --project $W/project --workers 4) >> $L 2>&1
  echo "$(date -u +%H:%M:%SZ) deel $i code $?" >> $H/logs/bench.log
  mkdir -p $H/results/shard_$i
  cp $W/work/{submission.csv,submission_audit.json,molecule_detail.jsonl,runner_receipt.json,ctx_candidates_stage10.parquet,dj_slag_predictions.parquet} $H/results/shard_$i/ 2>/dev/null
}
export -f one
mkdir -p $H/logs $H/results
got=$(sha256sum $S/shards/shard_00/test.parquet | cut -c1-12)
[ "$got" = "e65a38d8e402" ] || { echo "shard_00 sha $got != e65a38d8e402" >> $H/logs/bench.log; exit 1; }
printf '%s\n' 00 01 02 03 04 05 06 07 08 | xargs -P 9 -I{} bash -c 'one {}'
echo "$(date -u +%H:%M:%SZ) ALLES" >> $H/logs/bench.log
