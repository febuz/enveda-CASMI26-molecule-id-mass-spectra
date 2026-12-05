#!/bin/bash
# Claude 2-12: trajectory averages of the GROK per-epoch EMA weights, then pool tests on GPU0. Rule: docs/CAS9_MITIGATIONS_345_PREREG_20261202.md (measure 3).
S=/mnt/pmem1/casmi26/src; L=/mnt/pmem1/casmi26/logs; R=/home/knight2/casmi26/runs; SO=/media/knight2/eds1/casmi26_runs/soups; LOG=$L/cas9_traj.log
echo "[traj] waiting for GROK $(date -u +%FT%TZ)" >> $LOG
until grep -q '\[grok\] all done' $L/cas9_grok.log 2>/dev/null; do
  grep -q '\[grok\] training failed' $L/cas9_grok.log 2>/dev/null && { echo "[traj] GROK training failed; nothing to average $(date -u +%FT%TZ)" >> $LOG; exit 1; }
  sleep 120
done
pool() { CUDA_VISIBLE_DEVICES=0 CAS9_SIZE=30M CAS9_TAG=_pooltest_$1 P57T_INIT=$R/pad57_a6000/out CAS9_EVAL_CKPT=$SO/$1.pt CAS9_POOL_OUT=cas9_pool_abl_$1.json python3 -u $S/cas9_pool_test.py >> $L/cas9_pool_abl_$1.log 2>&1; echo "[traj] pool $1 rc=$? $(date -u +%FT%TZ)" >> $LOG; }
for r in "10 20" "15 20"; do set -- $r
  python3 $S/trajectory_average.py $1 $2 >> $LOG 2>&1 || { echo "[traj] average $1-$2 failed $(date -u +%FT%TZ)" >> $LOG; continue; }
  pool TRAJ_$1_$2
done
echo "[traj] all done $(date -u +%FT%TZ)" >> $LOG
