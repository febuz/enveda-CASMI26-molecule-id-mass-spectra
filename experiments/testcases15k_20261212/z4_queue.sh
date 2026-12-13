#!/bin/bash
# Z4 features for every finished shard of set U. Usage: z4_queue.sh RUN LAST NPAR. Stop launching: touch Z4_STOP
set -u
RUN=$1; LAST=$2; NPAR=$3
H=/media/knight2/claude-data/knight1/testcases15k_20261212
S=/dev/shm/testcases15k
cd "$H" || exit 1
export OMP_NUM_THREADS=4 RAYON_NUM_THREADS=4
while true; do
  [ -e Z4_STOP ] && { echo "$(date -u +%H:%M:%SZ) stop"; exit 0; }
  todo=0
  for i in $(seq 0 "$LAST"); do
    n=$(printf 'shard_%02d' "$i")
    [ -e "$S/z4/$n.json" ] && continue
    todo=$((todo + 1))
    [ -e "$S/z4/$n.busy" ] && continue
    r="$S/runs/$RUN/$n/work/runner_receipt.json"
    grep -q '"status": "ok"' "$r" 2>/dev/null || continue
    while [ "$(jobs -rp | wc -l)" -ge "$NPAR" ]; do sleep 3; done
    touch "$S/z4/$n.busy"
    (
      if nice -n 10 python3 z4_features.py --shard-in "$S/shardsU/$n" --work "$S/runs/$RUN/$n/work" --labels U/U_labels.parquet --name "$n" --workers 5 > "logs/z4_$n.log" 2>&1; then
        echo "$(date -u +%H:%M:%SZ) klaar $n"
      else
        echo "$(date -u +%H:%M:%SZ) FOUT $n (zie logs/z4_$n.log; .busy blijft staan)"; exit 1
      fi
      rm -f "$S/z4/$n.busy"
    ) &
  done
  [ "$todo" -eq 0 ] && { wait; echo "$(date -u +%H:%M:%SZ) alles klaar"; exit 0; }
  sleep 20
done
