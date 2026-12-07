#!/bin/bash
# Waits for both embedding shards, then trains the U-head on GPU0 (A6000) and runs the pool proof with the selected epoch.
W=/media/knight2/claude-data/knight1/casmi26_ultrams; cd $W
until [ -f emb/DONE_0_1480000.json ] && [ -f emb/DONE_1480000_2539608.json ]; do sleep 30; done
mkdir -p runs/uhead_v1 runs/pool_v1; echo "train start $(date -u +%FT%TZ)" > runs/uhead_v1/status.txt
CUDA_VISIBLE_DEVICES=0 venv/bin/python src/ums_head_train.py runs/uhead_v1 > runs/uhead_v1/log.txt 2>&1 || { echo "train exit $?" >> runs/uhead_v1/status.txt; exit 1; }
EP=$(python3 -c "import json;print(\"%02d\" % json.load(open(\"runs/uhead_v1/selected.json\"))[\"epoch\"])")
echo "pool start $(date -u +%FT%TZ) ep=$EP" >> runs/uhead_v1/status.txt
CUDA_VISIBLE_DEVICES=0 venv/bin/python src/ums_pool_test.py runs/pool_v1 runs/uhead_v1/uhead_ep$EP.pt > runs/pool_v1/log.txt 2>&1
echo "pool exit $? $(date -u +%FT%TZ)" >> runs/uhead_v1/status.txt
