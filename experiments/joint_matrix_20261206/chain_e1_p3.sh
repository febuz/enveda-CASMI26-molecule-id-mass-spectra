#!/bin/bash
# Claude 06-12: prepare_e5_full.py (resumable per part) -> E1 -> P3 gate (PREREG_P1_P3.md). CPU only. Idempotent: finished
# steps (report present) are skipped, so resume_all.sh can restart this after a reboot.
W=/media/knight2/claude-data/knight1/joint_matrix_20261206
export PYTHONPATH=/mnt/pmem1/casmi26/runs/r3/src POLARS_MAX_THREADS=12   # sitecustomize: pandas unfindable
cd $W
if [ ! -f $W/e5full/preparation.json ]; then
  nice -n 5 python3 -u prepare_e5_full.py --out $W/e5full >> $W/e5full.log 2>&1; echo "e5full rc=$? $(date -u +%FT%TZ)"
  [ -f $W/e5full/preparation.json ] || exit 1
fi
if [ ! -f $W/e1/e1_r3_report.json ]; then
  nice -n 5 python3 -u e1_r3.py $W/e1 $W/u_r3/scores_long_u_r3.parquet $W/e5full $W/u_r3/scores_long_u_FRESHDEV.parquet >> $W/e1.log 2>&1
  echo "e1 rc=$? $(date -u +%FT%TZ)"; [ -f $W/e1/e1_r3_report.json ] || exit 2
fi
if [ ! -f $W/p3/p3_gate_report.json ]; then
  nice -n 5 python3 -u p3_gate.py $W/e1 $W/p3 $W/u_r3/scores_long_u_r3.parquet $W/u_r3/scores_long_u_FRESHDEV.parquet $W/e5full >> $W/p3.log 2>&1
  echo "p3 rc=$? $(date -u +%FT%TZ)"
fi
