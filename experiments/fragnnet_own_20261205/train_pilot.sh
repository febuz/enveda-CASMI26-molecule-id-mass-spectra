#!/bin/bash
R=/content/fgn/fragnnet; PY=/content/fv/bin/python; cd $R; export WANDB_MODE=disabled MPLBACKEND=Agg
mkdir -p config/casmi && cp /content/fgn/casmi_pilot.yml config/casmi/pilot.yml
t0=$(date +%s); echo "TRAIN start $(date -u +%T)"; nvidia-smi --query-gpu=name,memory.used,memory.total --format=csv,noheader
$PY /content/fgn/run_fit.py config/casmi/pilot.yml casmi_pilot > /content/fgn/train_pilot.log 2>&1; rc=$?
t1=$(date +%s); echo "TRAIN rc=$rc seconds=$((t1-t0))"
grep -i -E "val_cos|cos_sim|epoch|Error|Traceback" /content/fgn/train_pilot.log | grep -v "it/s" | tail -25
echo "TRAIN_PILOT_DONE $(date -u +%T)"
