#!/bin/bash
# Z4 features for every finished shard of a set, on memory node 1. Usage: z4_queue_set.sh RUN SET LAST NPAR. Stop launching: touch Z4_STOP
# Output: /dev/shm/testcases15k/z4_SET (set U keeps its own folder z4, see z4_queue.sh). No score is printed or read.
set -u
RUN=$1; SET=$2; LAST=$3; NPAR=$4
H=/media/knight2/claude-data/knight1/testcases15k_20261212
S=/dev/shm/testcases15k; O=$S/z4_$SET
cd "$H" || exit 1
mkdir -p "$O"
export OMP_NUM_THREADS=4 RAYON_NUM_THREADS=4 NUMPY_MADVISE_HUGEPAGE=0
while true; do
  [ -e Z4_STOP ] && { echo "$(date -u +%H:%M:%SZ) stop"; exit 0; }
  todo=0
  for i in $(seq 0 "$LAST"); do
    n=$(printf 'shard_%02d' "$i")
    [ -e "$O/$n.json" ] && continue
    todo=$((todo + 1))
    [ -e "$O/$n.busy" ] && continue
    grep -q '"status": "ok"' "$S/runs/$RUN/$n/work/runner_receipt.json" 2>/dev/null || continue
    while [ "$(jobs -rp | wc -l)" -ge "$NPAR" ]; do sleep 3; done
    touch "$O/$n.busy"
    (
      if nice -n 10 numactl --membind=1,2 --physcpubind=30-47,78-95 python3 z4_features.py --shard-in "$S/shards$SET/$n" --work "$S/runs/$RUN/$n/work" --labels "$SET/${SET}_labels.parquet" --name "$n" --out "$O" --workers 5 > "logs/z4_${SET}_$n.log" 2>&1; then
        echo "$(date -u +%H:%M:%SZ) klaar $n"
      else
        echo "$(date -u +%H:%M:%SZ) FOUT $n (zie logs/z4_${SET}_$n.log; .busy blijft staan)"; exit 1
      fi
      rm -f "$O/$n.busy"
    ) &
  done
  [ "$todo" -eq 0 ] && { wait; echo "$(date -u +%H:%M:%SZ) alles klaar"; exit 0; }
  sleep 20
done
