#!/bin/bash
# GROKKING arm (Claude 2-12): C0 recipe, weight decay 1.0, 20 epochs, base train set. Usage: bash run_cas9_grok.sh 0 GPU [EPOCHS=20]
# (derived from) LONG variant (Claude 2-12): ARM=L<dose>, default 20 epochs; dose 0 = base train (matched long control for L100).
# Claude 2-12: CAS9 extra-data dose arm = C0 recipe (EMA + fresh cosine, 6 ep from ep80-cutoff 'last') on train + new public identities.
# Usage: bash run_cas9_dose.sh DOSE GPU [EPOCHS=6]   (DOSE in 25|50|100; file from build_cas9_extra.py). Checkpoints on eds1 (owner rule).
D=$1; GPU=$2; EP=${3:-20}; S=/mnt/pmem1/casmi26/src; L=/mnt/pmem1/casmi26/logs; RUNS=/home/knight2/casmi26/runs; ARM=GROK
W=/media/knight2/eds1/casmi26_runs/cas9_30M_abl_$ARM; mkdir -p $W; [ -e $RUNS/cas9_30M_abl_$ARM ] || ln -s $W $RUNS/cas9_30M_abl_$ARM
LOG=$L/cas9_abl_$ARM.log
export CAS9_MINE=0 CAS9_LW_W=0 CAS9_ID_POW=1.0 CAS9_FPDROP=0 CAS9_PEAKDROP=0 CAS9_LS=0 CAS9_WD=0.05
if [ "$D" = 0 ]; then unset CAS9_TRAIN_PQ; export PREP_CACHE=/dev/shm/casmi26_prep_v1; else export CAS9_TRAIN_PQ=/mnt/pmem1/casmi26/research_ext/cas9_extra/train_plus_d$D.parquet PREP_CACHE=/dev/shm/casmi26_prep_d$D; fi
export CAS9_WD=1.0 CAS9_SAVE_EPOCHS=1   # grokking arm: strong decoupled weight decay (AdamW), long run, EMA weights saved per epoch
export CAS9_SIZE=30M CAS9_EPOCHS=$EP CAS9_TAG=_abl_$ARM P57T_INIT=$RUNS/pad57_a6000/out CAS9_CONT_FROM=$RUNS/cas9_30M_ep80 CAS9_CONT_SRC=last CAS9_CONT_LR=0.3 CAS9_EMA_DECAY=0.9995 CAS9_MINE_EVERY=2 CAS9_LW_K=31
[ "$D" = 0 ] || [ -s $CAS9_TRAIN_PQ ] || { echo "missing $CAS9_TRAIN_PQ" >> $LOG; exit 2; }
echo "[dose $ARM] train=$CAS9_TRAIN_PQ gpu=$GPU ep=$EP $(date -u +%FT%TZ)" >> $LOG
rm -f $L/cas9_abl_$ARM.done $L/cas9_abl_$ARM.failed
for try in 1 2 3 4; do
  CUDA_VISIBLE_DEVICES=$GPU bash $S/day_exec.sh $LOG nice -n 5 python3 -u $S/cas9_pilot_cont.py && { echo done > $L/cas9_abl_$ARM.done; exit 0; }
  echo "[dose $ARM] attempt $try failed $(date -u +%FT%TZ)" >> $LOG; sleep 60
done
echo fail > $L/cas9_abl_$ARM.failed; exit 1
