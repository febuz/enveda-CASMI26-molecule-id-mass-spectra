#!/bin/bash
# TB-L (Claude 07-12): larger kit scorer, data-parallel on BOTH GPUs over NVLink (owner: "elke tweekaartsrun starten via
# source nvlink_env.sh && torchrun"). Queued in lane c of GPU0, uses GPU0+GPU1; ranks NUMA-pinned inside the script.
# Resumes from its per-epoch checkpoint.
TB=/media/knight2/claude-data/knight1/trackb_20261207; Q=/media/knight2/claude-data/knight1/gpu_queue_20261206; S=/mnt/pmem1/casmi26/src
source $S/nvlink_env.sh
export CUDA_VISIBLE_DEVICES=0,1
cd $TB && CAP95_NICE=0 $Q/cap95.sh python3 -m torch.distributed.run --nproc_per_node=2 --master_port 29652 $TB/tb_train_ddp.py $TB/l_ddp_adv
