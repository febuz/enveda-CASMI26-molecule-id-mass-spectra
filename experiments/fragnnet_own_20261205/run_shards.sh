#!/bin/bash
# Stage 03 (DAG generation) for the full set, one shard at a time (Claude, 05-12). Usage: run_shards.sh "0 1 2" [NUM_SHARDS]
# Each shard writes its own frag dir data/frag/full_s<i>; merge = copy dags/ + union of meta_info.json (merge_shards.py).
R=/content/fgn/fragnnet; PY=/content/fv/bin/python; N=${2:-5}; cd $R; export WANDB_MODE=disabled MPLBACKEND=Agg
$PY /content/fgn/shard_patch.py preproc_scripts/03_prepare_dag_feats.py || { echo "SFAIL patch"; exit 1; }
for i in $1; do
  t0=$(date +%s); echo "SHARD $i start $(date -u +%T)"
  $PY preproc_scripts/03_prepare_dag_feats.py --proc_dp data/proc/casmi_full --frag_dp data/frag/full_s$i --dsets spectraverse \
      --max_depth 3 --max_h_transfer 4 --max_time 30 --disable_tqdm True --skip_stats True --num_shards $N --shard_index $i \
      > /content/fgn/s03_$i.log 2>&1 || { echo "SFAIL shard $i"; grep -v "it/s" /content/fgn/s03_$i.log | tail -12; exit 1; }
  echo "SHARD $i done s=$(( $(date +%s)-t0 )) dags=$(ls data/frag/full_s$i/dags | wc -l) $(grep -E '^>> [0-9]+ spectra' /content/fgn/s03_$i.log)"
  (bash /content/fgn/upload_shard.sh $i >> /content/fgn/uploads.out 2>&1 &)   # persist while the next shard runs
done
echo "SHARDS_DONE $1 $(date -u +%T)"
