#!/bin/bash
# Claude 28-11 (Antigravity takeover): FRESHDEV screen v7ext vs v7, per variant, after that variant's training + paired eval.
L=/mnt/pmem1/casmi26/logs; S=/mnt/pmem1/casmi26/src
screen() { v=$1; g=$2
  while [ ! -f $L/v7ext_${v}.done ]; do [ -f $L/v7ext_${v}.failed ] && { echo "skip: v7ext_${v} failed" > $L/s1v7ext_${v}.failed; return; }; sleep 60; done
  V7EXT_VARIANT=$v S1_GPU=$g python3 -u $S/worker_s1v7ext_node2.py > $L/s1v7ext_${v}.log 2>&1 && echo done > $L/s1v7ext_${v}.done || echo fail > $L/s1v7ext_${v}.failed; }
screen all 0 & screen mb 1 & wait
