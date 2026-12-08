#!/bin/bash
# TB-S3 (Claude 07-12): S2 adv fine-tuned on timsTOF spectra with a test adduct (tb_finetune.py). After tb_eval_s2_adv
# (needs its trackb_spectrum_meta.parquet). Single GPU, resumable per epoch.
TB=/media/knight2/claude-data/knight1/trackb_20261207; Q=/media/knight2/claude-data/knight1/gpu_queue_20261206
CPUS=$([ "$GPU" = 1 ] && echo "24-47,72-95" || echo "0-23,48-71")
cd $TB && CAP95_NICE=0 $Q/cap95.sh taskset -c $CPUS python3 -u $TB/tb_finetune.py $TB/s2_adv $TB/s3_adv_tims
