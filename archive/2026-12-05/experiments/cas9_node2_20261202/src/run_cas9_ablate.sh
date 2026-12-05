#!/bin/bash
# Claude 1-12: train ONE ablation arm on ONE GPU, resumable (retry loop). Usage: bash run_cas9_ablate.sh ARM GPU [EPOCHS=6]
# ARM: C0 control (EMA + fresh cosine only) | A1 identity-balanced sampling | A2 mined hard blocks + listwise | A3 input/loss regularisation | F union of winners (needs cas9_ablate_winners.env)
ARM=$1; GPU=$2; EP=${3:-6}; S=/mnt/pmem1/casmi26/src; L=/mnt/pmem1/casmi26/logs; RUNS=/home/knight2/casmi26/runs; I=$RUNS/pad57_a6000/out
LOG=$L/cas9_abl_$ARM.log; export CAS9_MINE=0 CAS9_LW_W=0 CAS9_ID_POW=1.0 CAS9_FPDROP=0 CAS9_PEAKDROP=0 CAS9_LS=0 CAS9_WD=0.05
case $ARM in
  C0) ;;
  A1) export CAS9_ID_POW=0.5 ;;
  A2) export CAS9_MINE=1 CAS9_LW_W=0.3 ;;
  A4) export CAS9_MINE=1 CAS9_LW_W=0.3 CAS9_ANCHOR=1e-5 ;;
  A3) export CAS9_FPDROP=0.1 CAS9_PEAKDROP=0.1 CAS9_LS=0.05 CAS9_WD=0.1 ;;
  F)  set -a; . $L/cas9_ablate_winners.env; set +a ;;
  *)  echo "unknown arm $ARM"; exit 2 ;;
esac
export CAS9_SIZE=30M CAS9_EPOCHS=$EP CAS9_TAG=_abl_$ARM P57T_INIT=$I CAS9_CONT_FROM=$RUNS/cas9_30M_ep80 CAS9_CONT_SRC=last CAS9_CONT_LR=${CAS9_CONT_LR:-0.3} CAS9_EMA_DECAY=0.9995 CAS9_MINE_EVERY=2 CAS9_LW_K=31
echo "[abl $ARM] env: $(env | grep -E '^CAS9_(MINE|LW|ID_POW|FPDROP|PEAKDROP|LS|WD|EPOCHS|ANCHOR)' | tr '\n' ' ') gpu=$GPU $(date -u +%FT%TZ)" >> $LOG
rm -f $L/cas9_abl_$ARM.done $L/cas9_abl_$ARM.failed
for try in 1 2 3 4 5 6; do
  CUDA_VISIBLE_DEVICES=$GPU bash $S/day_exec.sh $LOG nice -n 5 python3 -u $S/cas9_pilot_cont.py && { echo done > $L/cas9_abl_$ARM.done; exit 0; }
  echo "[abl $ARM] attempt $try failed $(date -u +%FT%TZ); resuming from the per-epoch checkpoint" >> $LOG; sleep 60
done
echo fail > $L/cas9_abl_$ARM.failed; exit 1
