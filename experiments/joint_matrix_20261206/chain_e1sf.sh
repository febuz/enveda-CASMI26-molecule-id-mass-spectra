#!/bin/bash
# Arm E1SF (PREREG_P1_P3 addendum "arm E1SF", 16:09 UTC 06-12; checkpoint/GPU addendum 07-12) as soon as channel f exists
# (Claude 07-12). Read once. Writes to e_arms_v3; e_arms and e_arms_v2 are only read. The E1S gated per-view frames come
# from e_arms_v2 (copied), which is valid only if v3's views_universe.parquet has the same content as v2's (checked).
J=/media/knight2/claude-data/knight1/joint_matrix_20261206; Q=/media/knight2/claude-data/knight1/gpu_queue_20261206; V3=$J/e_arms_v3
until [ -f $J/f_r3/scores_long_f_r3.json ] && [ -f $J/f_r3/scores_long_f_FRESHDEV.json ]; do
  [ -f $Q/done/fgn_infer.rc ] && [ "$(cat $Q/done/fgn_infer.rc)" != 0 ] && { echo "fgn_infer rc=$(cat $Q/done/fgn_infer.rc)"; exit 3; }
  sleep 60
done
mkdir -p $V3
cd $J && ARMS=E1SF U_R3=$J/u_r3/scores_long_u_r3.parquet U_FD=$J/u_r3/scores_long_u_FRESHDEV.parquet \
  S_R3=$J/s_r3/scores_long_s_r3.parquet S_FD=$J/s_r3/scores_long_s_FRESHDEV.parquet \
  F_R3=$J/f_r3/scores_long_f_r3.parquet F_FD=$J/f_r3/scores_long_f_FRESHDEV.parquet \
  PYTHONPATH=/mnt/pmem1/casmi26/runs/r3/src POLARS_MAX_THREADS=16 $Q/cap95.sh python3 e_arms.py $V3
echo "E1SFDONE rc=$? $(date -u +%FT%TZ)"
# content check, order-independent (e_arms builds the universe with an unordered unique())
python3 -c "
import polars as pl, sys
a, b = (pl.read_parquet(f).sort(pl.all()) for f in ('$V3/views_universe.parquet', '$J/e_arms_v2/views_universe.parquet'))
sys.exit(0 if a.columns == b.columns and a.equals(b) else 1)" || { echo "views_universe differs from e_arms_v2: no add-over read"; exit 4; }
for nm in r3dev freshdev; do cp -p $J/e_arms_v2/${nm}_gated_views_E1S.parquet $V3/; done
python3 $J/addover.py $V3 E1SF E1S > $J/addover_E1SF.log 2>&1; echo "addover E1SF rc=$? $(date -u +%FT%TZ)"
tail -4 $J/addover_E1SF.log
