#!/bin/bash
# Parity read: our v80 arm (trackb s1_v80, kit config + 80 epochs, trained 07-12) vs bgunshui/casmi26-scorer-v2-model
# (same kit, same config per its config_used.json). Claude 08-12, PREREG_REPLICAS.md. A few minutes.
R=/media/knight2/claude-data/knight1/replicators_20261208; TB=/media/knight2/claude-data/knight1/trackb_20261207; Q=/media/knight2/claude-data/knight1/gpu_queue_20261206
CPUS=$([ "$GPU" = 1 ] && echo "24-47,72-95" || echo "0-23,48-71")
cd $R && CAP95_NICE=0 $Q/cap95.sh taskset -c $CPUS python3 -u $R/rep_parity.py v80_vs_bgunshui_v2 \
  $R/orig/bv2/final_model.pt $R/orig/bv2/config_used.json $TB/s1_v80/bundle/final_model.pt $TB/s1_v80/bundle/config.json \
  $R/parity_v80_bv2.json   # the original ships no refit_history.json: MRR criterion only (PREREG_REPLICAS.md)
