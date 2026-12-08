#!/bin/bash
# Parity read x1full replica vs original (Claude 08-12, PREREG_REPLICAS.md). Waits up to 10 h for the replica bundle.
R=/media/knight2/claude-data/knight1/replicators_20261208; Q=/media/knight2/claude-data/knight1/gpu_queue_20261206
for i in $(seq 1 120); do [ -f $R/x1full_rep/bundle/replica_manifest.json ] && break; sleep 300; done
[ -f $R/x1full_rep/bundle/replica_manifest.json ] || { echo "replica not finished"; exit 3; }
CPUS=$([ "$GPU" = 1 ] && echo "24-47,72-95" || echo "0-23,48-71")
cd $R && CAP95_NICE=0 $Q/cap95.sh taskset -c $CPUS python3 -u $R/rep_parity.py x1full \
  $R/orig/x1full/final_model.pt $R/orig/x1full/config_used.json $R/x1full_rep/bundle/final_model.pt $R/x1full_rep/bundle/config.json \
  $R/parity_x1full.json $R/orig/x1full/refit_history.json $R/x1full_rep/bundle/refit_history.json
