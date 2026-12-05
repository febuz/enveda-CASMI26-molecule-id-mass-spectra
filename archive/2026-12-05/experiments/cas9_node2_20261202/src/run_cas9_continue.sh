#!/bin/bash
# Claude 30-11: continuation / reinforcement round R after the main CAS9 run. Usage: bash run_cas9_continue.sh [R=1] [EPOCHS=20]
# Waits for the main run's .done (round 1) or the previous round's .done, trains on BOTH GPUs when GPU1 is free (else single GPU), resumable per epoch
# (retry loop + single-GPU fallback after 3 quick failures), then runs the out-of-sample pool test for the baseline and the new weights and gate_round.py.
# Nothing here is launched automatically; start it detached:  setsid nohup bash run_cas9_continue.sh 1 20 > /dev/null 2>&1 < /dev/null &
R=${1:-1}; EP=${2:-20}; S=/mnt/pmem1/casmi26/src; L=/mnt/pmem1/casmi26/logs; RUNS=/home/knight2/casmi26/runs; I=$RUNS/pad57_a6000/out
if [ "$R" = 1 ]; then FROM=$RUNS/cas9_30M_ep80; PREV=$L/cas9_30M_ep80.done; else FROM=$RUNS/cas9_30M_cont$((R-1)); PREV=$L/cas9_30M_cont$((R-1)).done; fi
TAG=_cont$R; LOG=$L/cas9_30M_cont$R.log; MAXTRY=${MAXTRY:-20}; quick=0
until [ -f $PREV ]; do [ -f ${PREV%.done}.failed ] && { echo "[cont] previous stage failed; abort" >> $LOG; exit 2; }; sleep 120; done
export CAS9_SIZE=30M CAS9_EPOCHS=$EP CAS9_TAG=$TAG P57T_INIT=$I CAS9_CONT_FROM=$FROM CAS9_CONT_SRC=${CAS9_CONT_SRC:-last} CAS9_CONT_LR=${CAS9_CONT_LR:-0.3}
export CAS9_EMA_DECAY=${CAS9_EMA_DECAY:-0.9995} CAS9_MINE=${CAS9_MINE:-1} CAS9_MINE_EVERY=${CAS9_MINE_EVERY:-2} CAS9_LW_W=${CAS9_LW_W:-0.3} CAS9_LW_K=${CAS9_LW_K:-31}
source $S/nvlink_env.sh
# mandatory smoke (1 epoch, 30 steps, separate tag, GPU0): the full round only starts if mining, listwise loss, EMA and export all run
SLOG=$L/cas9_cont${R}_smoke.log
echo "[cont] smoke start $(date -u +%FT%TZ)" >> $LOG
CAS9_EPOCHS=1 CAS9_MAX_STEPS=30 CAS9_TAG=_contsmoke$R CUDA_VISIBLE_DEVICES=0 nice -n 5 python3 -u $S/cas9_pilot_cont.py > $SLOG 2>&1; src=$?
if [ $src -ne 0 ] || ! grep -q '\[CONT\] done' $SLOG || ! grep -q '\[MINE\]' $SLOG; then
  echo "[cont] SMOKE FAILED rc=$src (see $SLOG); round $R NOT started" >> $LOG; echo smoke-failed > $L/cas9_30M_cont$R.failed; exit 3
fi
echo "[cont] smoke OK $(date -u +%FT%TZ)" >> $LOG
for try in $(seq 1 $MAXTRY); do
  t0=$(date +%s); g1=$(nvidia-smi -i 1 --query-gpu=memory.used --format=csv,noheader,nounits | tr -d ' ')
  if [ "${g1:-99999}" -lt 3000 ] && [ $quick -lt 3 ]; then
    echo "[cont] round $R attempt $try on 2 GPUs $(date -u +%FT%TZ)" >> $LOG
    nice -n 5 torchrun --nproc_per_node=2 --master_port 29613 $S/cas9_pilot_cont.py >> $LOG 2>&1 && ok=1
  else
    echo "[cont] round $R attempt $try on GPU0 only $(date -u +%FT%TZ)" >> $LOG
    CUDA_VISIBLE_DEVICES=0 nice -n 5 python3 -u $S/cas9_pilot_cont.py >> $LOG 2>&1 && ok=1
  fi
  [ "$ok" = 1 ] && break
  dur=$(( $(date +%s) - t0 )); [ $dur -lt 600 ] && quick=$((quick+1)) || quick=0
  echo "[cont] attempt $try failed after ${dur}s; resuming from the per-epoch checkpoint" >> $LOG; sleep 60
done
[ "$ok" = 1 ] || { echo fail > $L/cas9_30M_cont$R.failed; exit 1; }
echo done > $L/cas9_30M_cont$R.done
# out-of-sample evaluation, baseline vs new (both through the same pool test), then the gate
for arm in base new; do
  [ $arm = base ] && CK=$FROM/out/cas9.pt || CK=$RUNS/cas9_30M$TAG/out/cas9.pt
  CUDA_VISIBLE_DEVICES=0 CAS9_EVAL_CKPT=$CK CAS9_POOL_OUT=cas9_pool_cont${R}_$arm.json CAS9_TAG=_pooltest python3 -u $S/cas9_pool_test.py >> $L/cas9_pool_cont${R}_$arm.log 2>&1
done
python3 $S/gate_round.py /mnt/pmem1/casmi26/runs/L350F/cas9_pool_cont${R}_base.json /mnt/pmem1/casmi26/runs/L350F/cas9_pool_cont${R}_new.json > $L/cas9_gate_cont$R.json 2>&1; echo "gate rc=$?" >> $L/cas9_gate_cont$R.json
