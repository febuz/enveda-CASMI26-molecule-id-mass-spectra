#!/bin/bash
# Claude 3-12 (AUDIT f5bb404): arm MT relaunch = exactly run_cas9_mt.sh's recipe (C0 + CAS9_MOL_NOISE=0.05, CAS9_MOL_LR=0.1, 6 ep),
# data-parallel over the NVLink pair. Global batch stays 512 (CAS9_CFG), split 0.6/0.4, CLIP negatives gathered over ranks.
# ONE attempt; retries, health checks and resume are the supervisor's job (cas9_supervisor.sh). Usage: run_cas9_mt_r2.sh NPROC (1|2)
NP=${1:-2}; S=/mnt/pmem1/casmi26/src; L=/mnt/pmem1/casmi26/logs; RUNS=/home/knight2/casmi26/runs; ARM=MT_r2
W=/mnt/pmem1/casmi26/runs/cas9_30M_abl_$ARM            # pmem1, never eds1 and never the root disk
mountpoint -q /mnt/pmem1 || { echo "[arm $ARM] /mnt/pmem1 not mounted" >&2; exit 75; }
case "$(readlink -f $RUNS/cas9_30M_abl_$ARM 2>/dev/null)" in /media/knight2/eds1*) echo "[arm $ARM] refuses an eds1 work dir" >&2; exit 2;; esac
mkdir -p $W; [ -e $RUNS/cas9_30M_abl_$ARM ] || ln -s $W $RUNS/cas9_30M_abl_$ARM
LOG=$L/cas9_abl_$ARM.log
export CAS9_MINE=0 CAS9_LW_W=0 CAS9_ID_POW=1.0 CAS9_FPDROP=0 CAS9_PEAKDROP=0 CAS9_LS=0 CAS9_WD=0.05
unset CAS9_TRAIN_PQ CAS9_ANCHOR CAS9_MOL_NOISE CAS9_MOL_LR P57T_TIMSW CAS9_SPLIT; export PREP_CACHE=/dev/shm/casmi26_prep_v1
export CAS9_MOL_NOISE=0.05 CAS9_MOL_LR=0.1
export CAS9_SIZE=30M CAS9_EPOCHS=6 CAS9_TAG=_abl_$ARM P57T_INIT=$RUNS/pad57_a6000/out CAS9_CONT_FROM=$RUNS/cas9_30M_ep80 CAS9_CONT_SRC=last CAS9_CONT_LR=0.3 CAS9_EMA_DECAY=0.9995 CAS9_MINE_EVERY=2 CAS9_LW_K=31
source $S/nvlink_env.sh
export NCCL_DEBUG=INFO NCCL_DEBUG_SUBSYS=INIT,P2P     # the log then shows the transport ("via P2P/..."), the proof that NVLink is used
if [ "$NP" = 2 ]; then export CUDA_VISIBLE_DEVICES=0,1; else export CUDA_VISIBLE_DEVICES=0; fi
echo "[arm $ARM] nproc=$NP visible=$CUDA_VISIBLE_DEVICES $(env | grep -E '^(CAS9_(MOL|WD|MINE|LW_W|ANCHOR|EPOCHS)|P57T_TIMSW)' | sort | tr '\n' ' ') $(date -u +%FT%TZ)" >> $LOG
nvidia-smi nvlink -gt d >> $L/cas9_nvlink_counters_$ARM.log 2>&1; echo "--- before attempt $(date -u +%FT%TZ)" >> $L/cas9_nvlink_counters_$ARM.log
if [ ! -f $PREP_CACHE/spec.done ] || [ ! -f $PREP_CACHE/mol.done ]; then   # build the /dev/shm cache ONCE in a single process (ranks would race on the same .npy files)
  echo "[arm $ARM] building prep cache single-process $(date -u +%FT%TZ)" >> $LOG
  CUDA_VISIBLE_DEVICES=0 PREP_ONLY=1 nice -n 5 python3 -u $S/cas9_pilot_cont.py >> $LOG 2>&1 || exit 3
fi
if [ "$NP" = 2 ]; then
  exec nice -n 5 python3 -m torch.distributed.run --standalone --nproc_per_node=2 $S/cas9_pilot_cont.py >> $LOG 2>&1
else
  exec nice -n 5 python3 -u $S/cas9_pilot_cont.py >> $LOG 2>&1
fi
