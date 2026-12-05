#!/bin/bash
# Claude 28-11: after the A2b fine-tune, rerun the A2 harness with the fine-tuned BiEnc (original ForwardMS2) into a separate dir.
L=/mnt/pmem1/casmi26/logs; cd /mnt/pmem1/casmi26/src
while [ ! -f $L/a2b_ft.done ]; do [ -f $L/a2b_ft.failed ] && { echo ftfail > $L/a2b_eval.failed; exit 1; }; sleep 60; done
A2_OUT=/mnt/pmem1/casmi26/runs/L350F/a2b_eval CUDA_VISIBLE_DEVICES= nice -n 5 python3 -u a2_pad57_window.py --groups groups_eval0.parquet groups_eval1.parquet --workers 32 --pad57 /mnt/pmem1/casmi26/runs/pad57_a2b/eval_asset > $L/a2b_eval.log 2>&1 && echo done > $L/a2b_eval.done || echo fail > $L/a2b_eval.failed
