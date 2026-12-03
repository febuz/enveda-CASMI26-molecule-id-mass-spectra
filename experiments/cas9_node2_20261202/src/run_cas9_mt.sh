#!/bin/bash
# Claude 2-12: arm MT = C0 recipe (EMA 0.9995 + fresh cosine, LR x0.3, 6 ep from ep80-cutoff 'last', base train set, no mining/listwise/regularisation) plus ONE change: molecule-tower regularisation (Gaussian feature noise std 0.05 + molecule-tower LR x0.1).
# Usage: bash run_cas9_mt.sh GPU [EPOCHS=6]. Pre-registration: docs/CAS9_MITIGATIONS_345_PREREG_20261202.md. Work dir on eds1 (never the root disk).
GPU=$1; EP=${2:-6}; S=/mnt/pmem1/casmi26/src; L=/mnt/pmem1/casmi26/logs; RUNS=/home/knight2/casmi26/runs; ARM=MT
W=/media/knight2/eds1/casmi26_runs/cas9_30M_abl_$ARM; mkdir -p $W; [ -e $RUNS/cas9_30M_abl_$ARM ] || ln -s $W $RUNS/cas9_30M_abl_$ARM
LOG=$L/cas9_abl_$ARM.log
export CAS9_MINE=0 CAS9_LW_W=0 CAS9_ID_POW=1.0 CAS9_FPDROP=0 CAS9_PEAKDROP=0 CAS9_LS=0 CAS9_WD=0.05
unset CAS9_TRAIN_PQ CAS9_ANCHOR CAS9_MOL_NOISE CAS9_MOL_LR P57T_TIMSW; export PREP_CACHE=/dev/shm/casmi26_prep_v1
export CAS9_MOL_NOISE=0.05 CAS9_MOL_LR=0.1
export CAS9_SIZE=30M CAS9_EPOCHS=$EP CAS9_TAG=_abl_$ARM P57T_INIT=$RUNS/pad57_a6000/out CAS9_CONT_FROM=$RUNS/cas9_30M_ep80 CAS9_CONT_SRC=last CAS9_CONT_LR=0.3 CAS9_EMA_DECAY=0.9995 CAS9_MINE_EVERY=2 CAS9_LW_K=31
echo "[arm $ARM] $(env | grep -E '^(CAS9_(MOL|WD|MINE|LW_W|ANCHOR)|P57T_TIMSW)' | tr '\n' ' ') gpu=$GPU ep=$EP $(date -u +%FT%TZ)" >> $LOG
rm -f $L/cas9_abl_$ARM.done $L/cas9_abl_$ARM.failed
for try in 1 2 3 4; do
  CUDA_VISIBLE_DEVICES=$GPU bash $S/day_exec.sh $LOG nice -n 5 python3 -u $S/cas9_pilot_cont.py && { echo done > $L/cas9_abl_$ARM.done; exit 0; }
  echo "[arm $ARM] attempt $try failed $(date -u +%FT%TZ); resuming from the per-epoch checkpoint" >> $LOG; sleep 60
done
echo fail > $L/cas9_abl_$ARM.failed; exit 1
