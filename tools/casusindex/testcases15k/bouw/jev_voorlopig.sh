#!/bin/bash
# node2: JEV records for the shards that are finished, until the official run over all shards exists. Runs an own copy of
# run_jev_cases.py and writes only below /dev/shm/index15k_20261212. Skipped when no shard finished since the last time.
N=/media/knight2/claude-data/knight1/testcases15k_20261212; R=/dev/shm/index15k_20261212
read -r D SET _ < <(python3 $R/export_node2.py --welke-run); RUN=$(basename "$D"); O=$R/jev_$RUN
done_=$(grep -l '"status": "ok"' $D/shard_*/work/runner_receipt.json 2>/dev/null | sed -E 's/.*shard_0?([0-9]+).*/\1/' | sort -n | paste -sd,)
[ "$SET" = U ] && done_=$(echo "$done_" | tr , '\n' | awk '$1 != "" && $1 < 35' | paste -sd, -)      # 35-44 = U-vast (PREREG Z4, A1.1)
[ -z "$done_" ] && { echo "JEV: nog geen afgeronde shard"; exit 0; }
key="$done_ $(ls $D/shard_00/work/molecule_detail*.jsonl | xargs -n1 basename | paste -sd,)"      # finished shards + notebook versions
[ "$key" = "$(cat $O/done 2>/dev/null)" ] && { echo "JEV: geen nieuwe shards ($done_)"; exit 0; }
rm -rf $R/code $R/jev_new $R/open_shards; python3 $R/export_node2.py --open-shards $R/open_shards; mkdir -p $R/code; cp -r $N/run_jev_cases.py $N/jev $N/receipts $R/code/
if OMP_NUM_THREADS=1 nice -n 15 python3 $R/code/run_jev_cases.py --shards-dir $R/open_shards --runs $D --shards "$done_" --labels $N/$SET/${SET}_labels.parquet --test-set "$SET, run $RUN" \
     --out $R/jev_new --bins-root $R/jev_new/bins --log records --procs 8 > $R/jev.log 2>&1; then
  rm -rf $O; mv $R/jev_new $O; echo "$key" > $O/done; echo "JEV: records van $RUN voor shards $done_"
else echo "JEV mislukt (zie $R/jev.log); de vorige records blijven staan"; tail -n 3 $R/jev.log; fi
