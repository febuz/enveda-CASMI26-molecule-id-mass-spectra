#!/bin/bash
# Claude 28-11: v7ext chains. GPU0 (A6000) = variant all (MassBank + GNPS-MULTIPLEX), GPU1 (A5000) = variant mb (MassBank only).
# Each chain: train (v7 recipe + clean public spectra), then the paired evaluation against v7 (eval_v8_vs_v7_node2.py, env-configured).
S=/mnt/pmem1/casmi26/src; L=/mnt/pmem1/casmi26/logs; R=/home/knight2/casmi26/runs
chain() { v=$1; g=$2
  CUDA_VISIBLE_DEVICES=$g V7EXT_VARIANT=$v python3 -u $S/worker_node2_fpnet_v7ext.py > $L/v7ext_${v}_train.log 2>&1 || { echo train > $L/v7ext_${v}.failed; return; }
  CUDA_VISIBLE_DEVICES=$g NEW_DIR=$R/fpnet_v7ext_${v}/out EVAL_WORK=$R/fpnet_v7ext_${v}_vs_v7 python3 -u $S/eval_v8_vs_v7_node2.py > $L/v7ext_${v}_eval.log 2>&1 || { echo eval > $L/v7ext_${v}.failed; return; }
  echo done > $L/v7ext_${v}.done; }
chain all 0 & chain mb 1 & wait
