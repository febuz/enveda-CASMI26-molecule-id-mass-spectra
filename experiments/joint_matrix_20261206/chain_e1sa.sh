#!/bin/bash
# Arm E1SA (PREREG_P1_P3 addendum "A4 FIORA channel A and arm E1SA") as soon as channel A exists (Claude 06-12). Read once.
J=/media/knight2/claude-data/knight1/joint_matrix_20261206; Q=/media/knight2/claude-data/knight1/gpu_queue_20261206
until [ -f $J/a_r3/scores_long_a.json ] && [ -f $Q/done/fiora_r3fd.rc ]; do sleep 60; done
[ "$(cat $Q/done/fiora_r3fd.rc)" = 0 ] || { echo "fiora_r3fd rc=$(cat $Q/done/fiora_r3fd.rc)"; exit 3; }
cd $J && ARMS=E1SA U_R3=$J/u_r3/scores_long_u_r3.parquet U_FD=$J/u_r3/scores_long_u_FRESHDEV.parquet \
  S_R3=$J/s_r3/scores_long_s_r3.parquet S_FD=$J/s_r3/scores_long_s_FRESHDEV.parquet \
  A_R3=$J/a_r3/scores_long_a_r3.parquet A_FD=$J/a_r3/scores_long_a_FRESHDEV.parquet \
  PYTHONPATH=/mnt/pmem1/casmi26/runs/r3/src POLARS_MAX_THREADS=16 $Q/cap95.sh python3 e_arms.py $J/e_arms
echo "E1SADONE rc=$? $(date -u +%FT%TZ)"
