#!/bin/bash
# Claude 3-12 (AUDIT f5bb404): re-measure A2, A4, C0 at their FINAL EMA weights (cas9_ema.pt); cas9.pt of A2/A4 were the start weights.
S=/mnt/pmem1/casmi26/src; L=/mnt/pmem1/casmi26/logs; RUNS=/home/knight2/casmi26/runs
pool() { # $1 gpu  $2 arm
  local ck=$RUNS/cas9_30M_abl_$2/out/cas9_ema.pt; [ -f $ck ] || { echo "[remeasure] missing $ck" >> $L/cas9_remeasure.log; return 1; }
  [ -f $L/cas9_pool_abl_${2}_ema.done ] && return 0
  CUDA_VISIBLE_DEVICES=$1 CAS9_SIZE=30M CAS9_TAG=_pooltest_${2}_ema P57T_INIT=$RUNS/pad57_a6000/out CAS9_EVAL_CKPT=$ck CAS9_POOL_OUT=cas9_pool_abl_${2}_ema.json python3 -u $S/cas9_pool_test.py >> $L/cas9_pool_abl_${2}_ema.log 2>&1
  local rc=$?; echo "[remeasure] $2 ema sha=$(sha256sum $ck | cut -c1-8) gpu=$1 rc=$rc $(date -u +%FT%TZ)" >> $L/cas9_remeasure.log; [ $rc = 0 ] && touch $L/cas9_pool_abl_${2}_ema.done
}
( pool 0 A2; pool 0 C0 ) & ( pool 1 A4 ) & wait
echo "[remeasure] all done $(date -u +%FT%TZ)" >> $L/cas9_remeasure.log
