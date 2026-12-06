#!/bin/bash
# Arms E1SA (+ E1S, E1SD rerun for gated per-view frames) (PREREG_P1_P3 addendum "A4 FIORA channel A and arm E1SA") as soon as channel A exists (Claude 06-12). Read once.
J=/media/knight2/claude-data/knight1/joint_matrix_20261206; Q=/media/knight2/claude-data/knight1/gpu_queue_20261206
until [ -f $J/a_r3/scores_long_a.json ] && [ -f $Q/done/fiora_r3fd.rc ]; do sleep 60; done
[ "$(cat $Q/done/fiora_r3fd.rc)" = 0 ] || { echo "fiora_r3fd rc=$(cat $Q/done/fiora_r3fd.rc)"; exit 3; }
cd $J && ARMS=E1S,E1SA,E1SD U_R3=$J/u_r3/scores_long_u_r3.parquet U_FD=$J/u_r3/scores_long_u_FRESHDEV.parquet \
  S_R3=$J/s_r3/scores_long_s_r3.parquet S_FD=$J/s_r3/scores_long_s_FRESHDEV.parquet \
  A_R3=$J/a_r3/scores_long_a_r3.parquet A_FD=$J/a_r3/scores_long_a_FRESHDEV.parquet D_R3=$J/d_r3/scores_long_d_r3.parquet D_FD=$J/d_r3/scores_long_d_FRESHDEV.parquet \
  PYTHONPATH=/mnt/pmem1/casmi26/runs/r3/src POLARS_MAX_THREADS=16 $Q/cap95.sh python3 e_arms.py $J/e_arms_v2   # separate dir: E1S originals (V39aa decision object) stay untouched
echo "E1SADONE rc=$? $(date -u +%FT%TZ)"
# E1S and E1SD are rerun here only to write their gated per-view frames (same data, seeds and code path; their reports must
# reproduce the earlier E1S / E1SD reads). Then the add-over rule for E1SA and E1SD vs E1S.
for X in E1SA E1SD; do python3 $J/addover.py $J/e_arms_v2 $X E1S > $J/addover_${X}.log 2>&1; echo "addover $X rc=$?"; done
