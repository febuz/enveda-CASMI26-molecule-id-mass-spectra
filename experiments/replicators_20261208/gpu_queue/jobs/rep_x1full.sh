#!/bin/bash
# Replica of ishankarnick/casmi-scorer-x1full (Claude 08-12, PREREG_REPLICAS.md): sanpier kit, all molecules, 210 epochs,
# train seed 1, no holdout stage. Resumes per epoch (tb_train.py patch). About 1.5 h on one GPU.
R=/media/knight2/claude-data/knight1/replicators_20261208; TB=/media/knight2/claude-data/knight1/trackb_20261207; Q=/media/knight2/claude-data/knight1/gpu_queue_20261206
CPUS=$([ "$GPU" = 1 ] && echo "24-47,72-95" || echo "0-23,48-71")
cd $R && REP_OF=ishankarnick/casmi-scorer-x1full TB_WORK=$TB/s1_v80/work TB_TRAIN_SEED=1 TB_REFIT_ONLY_EPOCHS=210 CAP95_NICE=0 \
  $Q/cap95.sh taskset -c $CPUS python3 -u $R/rep_train.py v80 $R/x1full_rep
