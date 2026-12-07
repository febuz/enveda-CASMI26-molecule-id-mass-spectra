#!/bin/bash
# CAS9-100M from scratch on both GPUs (Claude, 06-12; PREREGISTRATION.md). Resumable: cas9_pilot_ddp.py writes resume_bienc.pt after every
# epoch; this wrapper restarts on a crash (max MAXTRY) and stops after 3 quick (<10 min) failures. Usage on node2: nohup bash run_cas9_100m.sh &
S=/mnt/pmem1/casmi26/src; W=/media/knight2/claude-data/knight1/casmi26_cas9; TAG=_s1_20261206; RUN=cas9_100M$TAG
LOG=$W/$RUN.log; I=/home/knight2/casmi26/runs/pad57_a6000/out; MAXTRY=${MAXTRY:-20}; quick=0
chk() { [ "$(sha256sum $1 | cut -c1-8)" = "$2" ] || { echo "[cas9-100m] sha mismatch $1" | tee -a $LOG; exit 1; }; }
chk $S/cas9_pilot_ddp.py f3a7ed4a; chk $S/ckpt_resume.py 8f0b0a42; chk $S/nvlink_env.sh 58c44bad
mkdir -p $W/$RUN; [ -e /home/knight2/casmi26/runs/$RUN ] || ln -s $W/$RUN /home/knight2/casmi26/runs/$RUN   # WORK is ROOT_N2/runs/<run>
source $S/nvlink_env.sh
for try in $(seq 1 $MAXTRY); do
  t0=$(date +%s); echo "[cas9-100m] attempt $try start $(date -u +%FT%TZ)" >> $LOG
  CAS9_SIZE=100M CAS9_EPOCHS=${EPOCHS:-24} CAS9_TAG=$TAG P57T_INIT=$I nice -n 5 torchrun --nproc_per_node=2 --master_port 29613 $S/cas9_pilot_ddp.py >> $LOG 2>&1 \
    && { echo done > $W/$RUN.done; echo "[cas9-100m] done $(date -u +%FT%TZ)" >> $LOG; exit 0; }
  rc=$?; dur=$(( $(date +%s) - t0 )); echo "[cas9-100m] attempt $try rc=$rc after ${dur}s $(date -u +%FT%TZ)" >> $LOG
  if [ $dur -lt 600 ]; then quick=$((quick+1)); else quick=0; fi
  [ $quick -ge 3 ] && { echo "[cas9-100m] 3 quick failures, stopping" >> $LOG; echo fail > $W/$RUN.failed; exit 1; }
  sleep 60
done
echo fail > $W/$RUN.failed
